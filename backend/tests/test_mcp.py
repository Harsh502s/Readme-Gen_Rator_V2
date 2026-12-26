import asyncio

import agent
import ingest
import mcp_server
import pytest
from ingest import SourceFile

FILES = [SourceFile("app.py", "print(1)"), SourceFile("README.md", "x")]
URL = "https://github.com/octo/cat"


def test_mcp_verify_flags_unsupported_claims(monkeypatch):
    monkeypatch.setattr(ingest, "fetch_repo", lambda parts: FILES)
    out = mcp_server.verify_markdown(URL, "Run `python app.py` or `python ghost.py`.")
    assert out["claims_checked"] == 2
    assert [i["claim"] for i in out["unsupported"]] == ["ghost.py"]


def test_mcp_generate_returns_readme_and_counts(monkeypatch):
    monkeypatch.setattr(ingest, "fetch_repo", lambda parts: FILES)
    monkeypatch.setattr(agent, "run", lambda *a, **k: agent.Result("# R", claims=4, issues_first_pass=2, issues_final=1))
    assert mcp_server.generate(URL, llm=object()) == {"readme": "# R", "claims_checked": 4, "claims_fixed": 1, "claims_removed": 1}


def test_mcp_bad_url_is_a_clear_error():
    with pytest.raises(ValueError, match="github.com/owner/repo"):
        mcp_server.generate("https://evil.com/a/b")


def test_mcp_server_exposes_both_tools():
    tools = asyncio.run(mcp_server.server.list_tools())
    assert {t.name for t in tools} == {"generate_readme", "verify_readme"}
