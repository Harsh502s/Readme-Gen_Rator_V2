import pytest
from llm import LLM, LLMQuotaError


class Quota(Exception):
    code = 429


def _chain(tried, replies):
    def model(name, reply):
        def call(prompt, system):
            tried.append(name)
            if reply is None:
                raise Quota()
            return reply, 1

        return call

    return {name: model(name, reply) for name, reply in replies}


def test_every_model_is_tried_and_failed_ones_go_last(tmp_path):
    tried = []
    llm = LLM(_chain(tried, [("a", None), ("b", None), ("c", "<think>x</think>hi")]), cache_dir=tmp_path)
    assert llm.complete("q1") == "hi" and tried == ["a", "b", "c"]
    tried.clear()
    assert llm.complete("q2") == "hi" and tried == ["c"]


def test_fails_only_when_all_models_fail(tmp_path):
    tried = []
    with pytest.raises(LLMQuotaError):
        LLM(_chain(tried, [("a", None), ("b", None)]), cache_dir=tmp_path).complete("q")
    assert tried == ["a", "b"]


def test_stops_starting_models_after_the_budget(tmp_path, monkeypatch):
    monkeypatch.setattr("llm.BUDGET_S", -1)
    with pytest.raises(LLMQuotaError):
        LLM(_chain([], [("a", None), ("b", "hi")]), cache_dir=tmp_path).complete("q")
