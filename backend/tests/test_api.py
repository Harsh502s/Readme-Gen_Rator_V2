import app as app_module
import auth
import config
import ingest
import pytest
import services
from fastapi.testclient import TestClient
from llm import LLM, LLMError, LLMQuotaError

HEADERS = {"Authorization": "Bearer good"}
URL = "https://github.com/octo/cat"


from ingest import SourceFile  # noqa: E402


class FakeLLM(LLM):
    def __init__(self):
        super().__init__({"m1": lambda p, s: ("# Readme", 5)}, cache_dir="unused")

    def complete(self, prompt, system="", model=None):
        return "# Readme"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(config, "FIREBASE_PROJECT_ID", "proj")
    monkeypatch.setattr(config, "RATE_LIMIT_PER_DAY", 2)
    monkeypatch.setattr(auth, "_hits", auth.defaultdict(auth.deque))
    monkeypatch.setattr(auth, "verify_token", lambda t: "u1" if t == "good" else (_ for _ in ()).throw(ValueError()))
    monkeypatch.setattr(ingest, "fetch_repo", lambda parts: [SourceFile("a.py", "print(1)")])
    app_module.app.dependency_overrides[app_module.get_llm] = FakeLLM
    yield TestClient(app_module.app)
    app_module.app.dependency_overrides.clear()


def post(client, url=URL, headers=HEADERS, **extra):
    return client.post("/generate-readme", json={"repo_url": url, **extra}, headers=headers)


def test_health_and_models_are_public(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/models").json() == {"available_models": ["m1"]}


def test_missing_token_is_401(client):
    assert post(client, headers={}).status_code == 401


def test_bad_token_is_401(client):
    assert post(client, headers={"Authorization": "Bearer forged"}).status_code == 401


def test_auth_not_configured_fails_closed(client, monkeypatch):
    monkeypatch.setattr(config, "FIREBASE_PROJECT_ID", "")
    assert post(client).status_code == 503


@pytest.mark.parametrize("url", ["", "https://evil.com/a/b", "https://github.com/a", "https://github.com/a/b/c", "http://github.com/a/b"])
def test_bad_url_is_422(client, url):
    assert post(client, url=url).status_code == 422


def test_generate_ok(client):
    body = post(client, model="m1", mode="baseline").json()
    assert body == {"readme": "# Readme", "files_processed": 1}


def test_agent_mode_reports_verification(client):
    body = post(client).json()
    assert body["readme"].startswith("# cat") and body["claims_removed"] == 0 and body["files_processed"] == 1


def test_stream_sends_progress_then_done(client):
    reply = client.post("/generate-readme/stream", json={"repo_url": URL}, headers=HEADERS)
    assert reply.status_code == 200
    assert "event: progress" in reply.text and reply.text.rstrip().split("\n")[-2] == "event: done"


def test_stream_requires_auth(client):
    assert client.post("/generate-readme/stream", json={"repo_url": URL}).status_code == 401


def test_unknown_model_is_400(client):
    assert post(client, model="gpt-9").status_code == 400


def test_rate_limit_is_429_with_retry_after(client):
    assert post(client).status_code == 200
    assert post(client).status_code == 200
    third = post(client)
    assert third.status_code == 429 and int(third.headers["retry-after"]) > 0


def test_private_repo_is_400(client, monkeypatch):
    def private(parts):
        raise ingest.RepoError("Repository not found, or it is private.")

    monkeypatch.setattr(ingest, "fetch_repo", private)
    assert post(client).status_code == 400


def test_quota_is_503_and_failure_is_502(client):
    for error, status in ((LLMQuotaError("q"), 503), (LLMError("x"), 502)):
        class Failing(FakeLLM):
            def complete(self, *a, **k):
                raise error

        app_module.app.dependency_overrides[app_module.get_llm] = Failing
        assert post(client, headers=HEADERS).status_code == status
        auth._hits.clear()


def test_removed_endpoints_are_gone(client):
    assert client.post("/refresh-models").status_code == 404
    assert client.post("/save-entry", json={}).status_code == 404


def test_cors_only_for_allowed_origin(client):
    ok = client.options("/models", headers={"Origin": config.ALLOWED_ORIGINS[0], "Access-Control-Request-Method": "GET"})
    bad = client.options("/models", headers={"Origin": "https://evil.com", "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == config.ALLOWED_ORIGINS[0]
    assert "access-control-allow-origin" not in bad.headers


def test_llm_falls_back_and_caches(tmp_path):
    calls = []

    def bad(p, s):
        calls.append("bad")
        raise RuntimeError

    llm = LLM({"a": bad, "b": lambda p, s: ("ok", 7)}, cache_dir=tmp_path)
    assert llm.complete("q") == "ok" and llm.complete("q") == "ok"
    assert calls == ["bad"]  # second call served from disk cache
    assert (llm.calls, llm.tokens) == (2, 14)


def test_parse_repo_url():
    assert services.parse_repo_url("https://github.com/a-b/c.d.git") == ("a-b", "c.d")
