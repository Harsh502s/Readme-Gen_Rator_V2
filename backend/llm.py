"""One LLM interface over free-tier providers: Groq first, Gemini as fallback, disk cache."""
import hashlib
import json
from collections.abc import Callable
from pathlib import Path

import config

# Pinned allowlist, checked against the providers' model pages on 2026-12-25.
GROQ_MODEL = "openai/gpt-oss-120b"
GEMINI_MODEL = "gemini-3.5-flash-lite"
# README generation is long output; short timeouts would cut it off.
TIMEOUT_S = 60


class LLMError(RuntimeError):
    """No provider could answer."""


class LLMQuotaError(LLMError):
    """Every configured provider rejected the call for quota or rate limits."""


def _groq(key: str) -> Callable[[str, str], str]:
    def call(prompt: str, system: str) -> str:
        from groq import Groq

        messages = [{"role": "system", "content": system}] if system else []
        messages.append({"role": "user", "content": prompt})
        reply = Groq(api_key=key, timeout=TIMEOUT_S, max_retries=1).chat.completions.create(
            model=GROQ_MODEL, messages=messages, temperature=0
        )
        return reply.choices[0].message.content

    return call


def _gemini(key: str) -> Callable[[str, str], str]:
    def call(prompt: str, system: str) -> str:
        from google import genai
        from google.genai import types

        cfg = types.GenerateContentConfig(system_instruction=system or None, temperature=0)
        client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=TIMEOUT_S * 1000))
        return client.models.generate_content(model=GEMINI_MODEL, contents=prompt, config=cfg).text

    return call


def env_providers() -> dict[str, Callable[[str, str], str]]:
    """Allowlisted models that have an API key, in fallback order."""
    providers = {}
    if config.GROQ_API_KEY:
        providers[GROQ_MODEL] = _groq(config.GROQ_API_KEY)
    if config.GEMINI_API_KEY:
        providers[GEMINI_MODEL] = _gemini(config.GEMINI_API_KEY)
    return providers


class LLM:
    """Call providers in order and cache successful replies on disk."""

    def __init__(self, providers: dict[str, Callable[[str, str], str]] | None = None, cache_dir=None):
        """`providers` maps model name to fn(prompt, system); default from the environment."""
        self.providers = env_providers() if providers is None else providers
        self.cache_dir = Path(cache_dir or config.LLM_CACHE_DIR)

    def complete(self, prompt: str, system: str = "", model: str | None = None) -> str:
        """Return the reply of `model`, or of the first provider that works if it is None."""
        chosen = {model: self.providers[model]} if model else self.providers
        if not chosen:
            raise LLMError("No LLM configured: set GROQ_API_KEY or GEMINI_API_KEY.")
        key = json.dumps([list(chosen), system, prompt])
        path = self.cache_dir / f"{hashlib.sha256(key.encode()).hexdigest()}.json"
        if path.exists():
            return json.loads(path.read_text("utf-8"))["text"]
        failures, quota = [], []
        for name, call in chosen.items():
            try:
                text = call(prompt, system)
                if not text:
                    raise ValueError("empty reply")
            except Exception as error:  # SDKs raise unrelated types; any failure falls back
                code = getattr(error, "code", None) or getattr(error, "status_code", None)
                # Only type and status: SDK messages can echo request details.
                failures.append(f"{name}: {type(error).__name__} {code or ''}".strip())
                quota.append(code == 429)
                continue
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"provider": name, "text": text}), "utf-8")
            return text
        if all(quota):
            raise LLMQuotaError("Free-tier quota exhausted, retry later. " + "; ".join(failures))
        raise LLMError("All LLM providers failed. " + "; ".join(failures))
