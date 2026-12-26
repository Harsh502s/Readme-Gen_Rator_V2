"""One LLM interface over free-tier providers: Groq first, Gemini as fallback, disk cache."""
import hashlib
import json
from collections.abc import Callable
from pathlib import Path

import config
import tracing

# Pinned allowlist, checked against the providers' model pages on 2026-12-25.
GROQ_MODEL = "openai/gpt-oss-120b"
GEMINI_MODEL = "gemini-3.5-flash-lite"
# README generation is long output; short timeouts would cut it off.
TIMEOUT_S = 60


class LLMError(RuntimeError):
    """No provider could answer."""


class LLMQuotaError(LLMError):
    """Every configured provider rejected the call for quota or rate limits."""


def _groq(key: str) -> Callable[[str, str], tuple[str, int]]:
    def call(prompt: str, system: str) -> tuple[str, int]:
        from groq import Groq

        messages = [{"role": "system", "content": system}] if system else []
        messages.append({"role": "user", "content": prompt})
        reply = Groq(api_key=key, timeout=TIMEOUT_S, max_retries=1).chat.completions.create(
            model=GROQ_MODEL, messages=messages, temperature=0
        )
        return reply.choices[0].message.content, reply.usage.total_tokens

    return call


def _gemini(key: str) -> Callable[[str, str], tuple[str, int]]:
    def call(prompt: str, system: str) -> tuple[str, int]:
        from google import genai
        from google.genai import types

        cfg = types.GenerateContentConfig(system_instruction=system or None, temperature=0)
        client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=TIMEOUT_S * 1000))
        reply = client.models.generate_content(model=GEMINI_MODEL, contents=prompt, config=cfg)
        return reply.text, reply.usage_metadata.total_token_count or 0

    return call


def env_providers() -> dict[str, Callable[[str, str], tuple[str, int]]]:
    """Allowlisted models that have an API key, in fallback order."""
    providers = {}
    if config.GROQ_API_KEY:
        providers[GROQ_MODEL] = _groq(config.GROQ_API_KEY)
    if config.GEMINI_API_KEY:
        providers[GEMINI_MODEL] = _gemini(config.GEMINI_API_KEY)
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
    """Call providers in order and cache successful replies on disk."""

    def __init__(self, providers: dict[str, Callable[[str, str], tuple[str, int]]] | None = None, cache_dir=None):
        """`providers` maps model name to fn(prompt, system) -> (text, tokens); default from the environment."""
        self.providers = env_providers() if providers is None else providers
        self.cache_dir = Path(cache_dir or config.LLM_CACHE_DIR)
        self.calls = 0  # replies returned, cached or not
        self.tokens = 0  # provider-reported tokens, replayed from the cache so runs compare

    def complete(self, prompt: str, system: str = "", model: str | None = None) -> str:
        """Return the reply of `model`, or of the first provider that works if it is None."""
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
        for name, call in chosen.items():
            try:
                text, tokens = _traced(name, call, prompt, system)
                if not text:
                    raise ValueError("empty reply")
            except Exception as error:  # SDKs raise unrelated types; any failure falls back
                code = getattr(error, "code", None) or getattr(error, "status_code", None)
                # Only type and status: SDK messages can echo request details.
                failures.append(f"{name}: {type(error).__name__} {code or ''}".strip())
                quota.append(code == 429)
                continue
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"provider": name, "text": text, "tokens": tokens}), "utf-8")
            self.calls += 1
            self.tokens += tokens
            return text
        if all(quota):
            raise LLMQuotaError("Free-tier quota exhausted, retry later. " + "; ".join(failures))
        raise LLMError("All LLM providers failed. " + "; ".join(failures))
