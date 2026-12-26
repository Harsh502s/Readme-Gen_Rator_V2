"""One LLM interface over free tiers: a chain of Groq models, then Gemini models, disk cache."""
import hashlib
import json
import re
import time
from collections.abc import Callable
from pathlib import Path

import config
import tracing

# Pinned allowlist, tried in this order. Listed for our keys on 2026-12-26.
GROQ_MODELS = ("openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b")
GEMINI_MODELS = ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash")
# README generation is long output; short timeouts would cut it off.
TIMEOUT_S = 60
# No further model is started after this long.
BUDGET_S = 150


class LLMError(RuntimeError):
    """No model could answer."""


class LLMQuotaError(LLMError):
    """Every configured provider rejected the call for quota or rate limits."""


def _groq(model: str, key: str) -> Callable[[str, str], tuple[str, int]]:
    def call(prompt: str, system: str) -> tuple[str, int]:
        from groq import Groq

        messages = [{"role": "system", "content": system}] if system else []
        messages.append({"role": "user", "content": prompt})
        reply = Groq(api_key=key, timeout=TIMEOUT_S, max_retries=0).chat.completions.create(
            model=model, messages=messages, temperature=0
        )
        return reply.choices[0].message.content, reply.usage.total_tokens

    return call


def _gemini(model: str, key: str) -> Callable[[str, str], tuple[str, int]]:
    def call(prompt: str, system: str) -> tuple[str, int]:
        from google import genai
        from google.genai import types

        cfg = types.GenerateContentConfig(system_instruction=system or None, temperature=0)
        client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=TIMEOUT_S * 1000))
        reply = client.models.generate_content(model=model, contents=prompt, config=cfg)
        return reply.text, reply.usage_metadata.total_token_count or 0

    return call


def _cooldown(error: Exception) -> int:
    """Seconds to try other models first after this failure."""
    code = getattr(error, "code", None) or getattr(error, "status_code", None)
    if isinstance(error, ValueError) or code in (400, 413, 422):
        return 0  # about this request, not the model
    return 3600 if code in (401, 403, 404) else 60


def _strip_thinking(text: str) -> str:
    """Some reasoning models put their thoughts in the reply."""
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.DOTALL).strip()


def env_providers() -> dict[str, Callable[[str, str], tuple[str, int]]]:
    """Allowlisted models that have an API key, in fallback order."""
    providers = {}
    if config.GROQ_API_KEY:
        providers.update({m: _groq(m, config.GROQ_API_KEY) for m in GROQ_MODELS})
    if config.GEMINI_API_KEY:
        providers.update({m: _gemini(m, config.GEMINI_API_KEY) for m in GEMINI_MODELS})
    return providers


def _traced(name: str, call: Callable[[str, str], tuple[str, int]], prompt: str, system: str) -> tuple[str, int]:
    """Run one provider call as a trace generation."""
    failure = None
    with tracing.observe("llm", "generation", model=name, input={"system": system, "prompt": prompt}) as generation:
        try:
            text, tokens = call(prompt, system)
        except Exception as error:
            failure = error  # re-raised outside, so SDK error text is never sent to the trace
            if generation:
                generation.update(level="ERROR", status_message=type(error).__name__)
        else:
            if generation:
                generation.update(output=text, usage_details={"total": tokens})
    if failure:
        raise failure
    return text, tokens


class LLM:
    """Call models in order and cache successful replies on disk."""

    def __init__(self, providers: dict[str, Callable[[str, str], tuple[str, int]]] | None = None, cache_dir=None):
        """`providers` maps model name to fn(prompt, system) -> (text, tokens); default from the environment."""
        self.providers = env_providers() if providers is None else providers
        self.cache_dir = Path(cache_dir or config.LLM_CACHE_DIR)
        self.calls = 0  # replies returned, cached or not
        self.tokens = 0  # provider-reported tokens, replayed from the cache so runs compare
        self.cooling: dict[str, float] = {}  # model name -> time it is preferred again

    def complete(self, prompt: str, system: str = "", model: str | None = None) -> str:
        """Return the reply of `model`, or of the first model that works if it is None."""
        chosen = {model: self.providers[model]} if model else self.providers
        if not chosen:
            raise LLMError("No LLM configured: set GROQ_API_KEY or GEMINI_API_KEY.")
        key = json.dumps([list(chosen), system, prompt])
        path = self.cache_dir / f"{hashlib.sha256(key.encode()).hexdigest()}.json"
        if path.exists():
            cached = json.loads(path.read_text("utf-8"))
            self.calls += 1
            self.tokens += cached.get("tokens", 0)
            return cached["text"]
        failures, quota = [], []
        start = time.monotonic()
        # Models that failed recently go last, so they are still tried before giving up.
        for name, call in sorted(chosen.items(), key=lambda p: self.cooling.get(p[0], 0) > start):
            if failures and time.monotonic() - start > BUDGET_S:
                break
            try:
                text, tokens = _traced(name, call, prompt, system)
                text = _strip_thinking(text)
                if not text:
                    raise ValueError("empty reply")
            except Exception as error:  # SDKs raise unrelated types; any failure falls back
                code = getattr(error, "code", None) or getattr(error, "status_code", None)
                # Only type and status: SDK messages can echo request details.
                failures.append(f"{name}: {type(error).__name__} {code or ''}".strip())
                quota.append(code == 429)
                self.cooling[name] = time.monotonic() + _cooldown(error)
                continue
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"provider": name, "text": text, "tokens": tokens}), "utf-8")
            self.calls += 1
            self.tokens += tokens
            return text
        if all(quota):
            raise LLMQuotaError("Free-tier quota exhausted, retry later. " + "; ".join(failures))
        raise LLMError("All LLM models failed. " + "; ".join(failures))
