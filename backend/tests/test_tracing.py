import contextlib

import pytest
import tracing
from llm import LLM, LLMError


class Recorder:
    def __init__(self):
        self.started, self.updates = [], []

    @contextlib.contextmanager
    def start_as_current_observation(self, **fields):
        self.started.append(fields)
        yield self

    def update(self, **fields):
        self.updates.append(fields)


def test_off_without_keys(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    with tracing.observe("x") as observation:
        assert observation is None


def test_records_generation_with_tokens(monkeypatch, tmp_path):
    recorder = Recorder()
    monkeypatch.setattr(tracing, "_client", lambda: recorder)
    assert LLM({"m1": lambda p, s: ("hi", 7)}, cache_dir=tmp_path).complete("q") == "hi"
    assert recorder.started[0]["model"] == "m1" and recorder.started[0]["as_type"] == "generation"
    assert recorder.updates == [{"output": "hi", "usage_details": {"total": 7}}]


def test_error_trace_has_type_only_and_fallback_still_works(monkeypatch, tmp_path):
    recorder = Recorder()
    monkeypatch.setattr(tracing, "_client", lambda: recorder)

    def boom(prompt, system):
        raise RuntimeError("request had key abc")

    assert LLM({"m1": boom, "m2": lambda p, s: ("ok", 1)}, cache_dir=tmp_path).complete("q") == "ok"
    assert recorder.updates[0] == {"level": "ERROR", "status_message": "RuntimeError"}
    with pytest.raises(LLMError):
        LLM({"m1": boom}, cache_dir=tmp_path).complete("other")
    assert "abc" not in str(recorder.updates)
