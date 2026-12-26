"""Open a README pull request as a GitHub App.

The App is installed on the target repo, signs a short-lived JWT, trades it for an installation token, and
pushes the README on a new branch. Usage: `python github_app.py owner/name` (from backend/).
"""
import base64
import sys
import time
from pathlib import Path

import config
import jwt
import requests

API = "https://api.github.com"
TIMEOUT_S = 20


class AppError(RuntimeError):
    """The pull request could not be opened; the message is safe to show the user."""


def _private_key() -> str:
    key = config.GITHUB_APP_PRIVATE_KEY
    if key and "BEGIN" not in key and Path(key).is_file():
        return Path(key).read_text("utf-8")
    return key.replace("\\n", "\n")


def app_jwt(now: float | None = None) -> str:
    """JWT that identifies the App itself (valid 9 minutes)."""
    if not config.GITHUB_APP_ID or not _private_key():
        raise AppError("The GitHub App is not configured.")
    now = int(now or time.time())
    return jwt.encode({"iat": now - 60, "exp": now + 540, "iss": config.GITHUB_APP_ID}, _private_key(), "RS256")


def _call(method: str, path: str, token: str, ok=(200, 201), **kwargs) -> dict:
    reply = requests.request(method, f"{API}{path}", timeout=TIMEOUT_S, headers={
        "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}, **kwargs)
    if reply.status_code not in ok:
        raise AppError(f"GitHub returned {reply.status_code} for {method} {path.split('?')[0]}")
    return reply.json()


def installation_token(owner: str, name: str) -> str:
    """Token scoped to the repo the App is installed on; 404 means the App is not installed there."""
    app = app_jwt()
    reply = requests.get(f"{API}/repos/{owner}/{name}/installation", timeout=TIMEOUT_S,
                         headers={"Authorization": f"Bearer {app}", "Accept": "application/vnd.github+json"})
    if reply.status_code == 404:
        raise AppError("The GitHub App is not installed on this repository.")
    if reply.status_code != 200:
        raise AppError(f"GitHub returned {reply.status_code} looking up the installation.")
    return _call("POST", f"/app/installations/{reply.json()['id']}/access_tokens", app)["token"]


def pr_body(claims_checked: int, claims_fixed: int, claims_removed: int) -> str:
    """Plain description of what the PR contains."""
    return (f"Adds a generated README. {claims_checked} claims about files, commands, environment variables and "
            f"routes were checked against the code: {claims_fixed} fixed, {claims_removed} removed. "
            "Read it before merging; the checks do not cover prose.")


def open_readme_pr(owner: str, name: str, readme: str, body: str) -> str:
    """Create a branch with README.md and open a PR to the default branch; returns the PR URL."""
    token = installation_token(owner, name)
    repo = f"/repos/{owner}/{name}"
    base = _call("GET", repo, token)["default_branch"]
    sha = _call("GET", f"{repo}/git/ref/heads/{base}", token)["object"]["sha"]
    branch = f"docs/readme-{int(time.time())}"
    _call("POST", f"{repo}/git/refs", token, json={"ref": f"refs/heads/{branch}", "sha": sha})
    existing = requests.get(f"{API}{repo}/contents/README.md?ref={branch}", timeout=TIMEOUT_S, headers={
        "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
    put = {"message": "docs: add generated README", "branch": branch,
           "content": base64.b64encode(readme.encode("utf-8")).decode()}
    if existing.status_code == 200:
        put["sha"] = existing.json()["sha"]
        put["message"] = "docs: update README"
    _call("PUT", f"{repo}/contents/README.md", token, json=put)
    pr = _call("POST", f"{repo}/pulls", token, json={
        "title": put["message"], "head": branch, "base": base, "body": body})
    return pr["html_url"]


def main(argv: list[str]) -> int:
    """CLI: generate a README for owner/name and open the PR."""
    import mcp_server  # reuses generate(); imported here so the web app does not need the mcp package

    if len(argv) != 2 or argv[1].count("/") != 1:
        print("usage: python github_app.py owner/name", file=sys.stderr)
        return 2
    owner, name = argv[1].split("/")
    result = mcp_server.generate(f"https://github.com/{owner}/{name}")
    print(open_readme_pr(owner, name, result["readme"],
                         pr_body(result["claims_checked"], result["claims_fixed"], result["claims_removed"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
