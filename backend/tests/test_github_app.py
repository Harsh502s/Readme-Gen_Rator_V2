import base64

import agent
import app as app_module
import auth
import config
import github_app
import ingest
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from ingest import SourceFile
from llm import LLM

FILES = [SourceFile("app.py", "print(1)"), SourceFile("README.md", "x")]
URL = "https://github.com/octo/cat"


@pytest.fixture(scope="module")
def keys():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                serialization.NoEncryption()).decode()
    public = key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    return private, public


class Reply:
    def __init__(self, status, data=None):
        self.status_code, self._data = status, data or {}

    def json(self):
        return self._data


@pytest.fixture
def gh(monkeypatch, keys):
    """Fake GitHub: records (method, path, json) and answers by route."""
    monkeypatch.setattr(config, "GITHUB_APP_ID", "123")
    monkeypatch.setattr(config, "GITHUB_APP_PRIVATE_KEY", keys[0])
    state = {"calls": [], "installed": True, "readme_sha": None}

    def route(method, path, json=None):
        state["calls"].append((method, path, json))
        if path.endswith("/installation"):
            return Reply(200, {"id": 7}) if state["installed"] else Reply(404)
        if path.endswith("/access_tokens"):
            return Reply(201, {"token": "inst"})
        if path == "/repos/octo/cat":
            return Reply(200, {"default_branch": "main"})
        if "/git/ref/heads/main" in path:
            return Reply(200, {"object": {"sha": "abc"}})
        if path.endswith("/git/refs"):
            return Reply(201, {})
        if "/contents/README.md?ref=" in path:
            return Reply(200, {"sha": state["readme_sha"]}) if state["readme_sha"] else Reply(404)
        if path.endswith("/contents/README.md"):
            return Reply(201, {})
        if path.endswith("/pulls"):
            return Reply(201, {"html_url": "https://github.com/octo/cat/pull/1"})
        return Reply(500)

    monkeypatch.setattr(github_app.requests, "request", lambda m, url, json=None, **kw: route(m, url.removeprefix(github_app.API), json))
    monkeypatch.setattr(github_app.requests, "get", lambda url, **kw: route("GET", url.removeprefix(github_app.API)))
    return state


def test_app_jwt_is_rs256_with_app_id_and_short_expiry(gh, keys):
    claims = jwt.decode(github_app.app_jwt(now=1000), keys[1], algorithms=["RS256"], options={"verify_exp": False})
    assert claims["iss"] == "123" and claims["exp"] - claims["iat"] == 600


def test_unconfigured_app_fails(monkeypatch):
    monkeypatch.setattr(config, "GITHUB_APP_ID", "")
    with pytest.raises(github_app.AppError):
        github_app.app_jwt()


def test_private_key_can_be_a_file_path(monkeypatch, tmp_path):
    pem = tmp_path / "k.pem"
    pem.write_text("-----BEGIN X-----\nabc\n", "utf-8")
    monkeypatch.setattr(config, "GITHUB_APP_PRIVATE_KEY", str(pem))
    assert "BEGIN X" in github_app._private_key()


def test_open_pr_creates_branch_commits_readme_and_returns_url(gh):
    url = github_app.open_readme_pr("octo", "cat", "# Hi", "body")
    assert url.endswith("/pull/1")
    put = next(c for c in gh["calls"] if c[0] == "PUT")
    assert base64.b64decode(put[2]["content"]) == b"# Hi" and "sha" not in put[2]
    pr = next(c for c in gh["calls"] if c[1].endswith("/pulls"))
    assert pr[2]["base"] == "main" and pr[2]["head"].startswith("docs/readme-") and pr[2]["body"] == "body"


def test_open_pr_updates_existing_readme_with_its_sha(gh):
    gh["readme_sha"] = "oldsha"
    github_app.open_readme_pr("octo", "cat", "# Hi", "body")
    put = next(c for c in gh["calls"] if c[0] == "PUT")
    assert put[2]["sha"] == "oldsha"


def test_not_installed_is_an_app_error(gh):
    gh["installed"] = False
    with pytest.raises(github_app.AppError, match="not installed"):
        github_app.open_readme_pr("octo", "cat", "# Hi", "body")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(config, "FIREBASE_PROJECT_ID", "proj")
    monkeypatch.setattr(config, "PR_ALLOWED_REPOS", {"octo/cat"})
    monkeypatch.setattr(auth, "_hits", auth.defaultdict(auth.deque))
    monkeypatch.setattr(auth, "verify_token", lambda t: "u1" if t == "good" else (_ for _ in ()).throw(ValueError()))
    monkeypatch.setattr(ingest, "fetch_repo", lambda parts: FILES)
    monkeypatch.setattr(agent, "run", lambda *a, **k: agent.Result("# R", claims=4, issues_first_pass=2, issues_final=1))
    app_module.app.dependency_overrides[app_module.get_llm] = lambda: LLM({"m": lambda p, s: ("x", 1)}, cache_dir="unused")
    yield TestClient(app_module.app)
    app_module.app.dependency_overrides.clear()


def open_pr(client, url=URL, headers=None):
    return client.post("/open-readme-pr", json={"repo_url": url}, headers={"Authorization": "Bearer good"} if headers is None else headers)


def test_open_pr_endpoint_returns_pr_url(client, monkeypatch):
    seen = {}
    monkeypatch.setattr(github_app, "open_readme_pr", lambda o, n, readme, body: seen.update(o=o, n=n, readme=readme, body=body) or "https://x/pull/9")
    reply = open_pr(client)
    assert reply.json() == {"pull_request": "https://x/pull/9", "claims_checked": 4, "claims_fixed": 1, "claims_removed": 1}
    assert seen["readme"] == "# R" and "4 claims" in seen["body"]


def test_open_pr_requires_auth(client):
    assert open_pr(client, headers={}).status_code == 401


def test_open_pr_repo_not_allowlisted_is_403_before_any_llm_call(client, monkeypatch):
    monkeypatch.setattr(agent, "run", lambda *a, **k: pytest.fail("generation must not start"))
    assert open_pr(client, url="https://github.com/other/repo").status_code == 403


def test_open_pr_empty_allowlist_denies_everything(client, monkeypatch):
    monkeypatch.setattr(config, "PR_ALLOWED_REPOS", set())
    assert open_pr(client).status_code == 403


def test_open_pr_app_error_is_502(client, monkeypatch):
    def fail(*a):
        raise github_app.AppError("The GitHub App is not installed on this repository.")
    monkeypatch.setattr(github_app, "open_readme_pr", fail)
    reply = open_pr(client)
    assert reply.status_code == 502 and "not installed" in reply.json()["detail"]
