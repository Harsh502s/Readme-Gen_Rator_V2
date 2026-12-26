# README Generator

Generates a README for a public GitHub repository with free-tier LLMs. It tries three Groq models, then five Gemini models (`backend/llm.py`), and fails only if none can answer.

- `backend/`: FastAPI API. Requests need a Firebase ID token and are limited per user per day.
- `frontend/`: React app with Firebase sign-in (Google, GitHub), deployed on Vercel.

## How it works

1. **Ingest** (`backend/ingest.py`): downloads the public tarball, skips ignored directories, lockfiles, binaries and secret files (`.env`, keys, certificates), redacts private keys, token-shaped strings and hardcoded passwords, and refuses repos over the size caps. Private repos return 404 without a token and are refused.
2. **Index** (`backend/index.py`): tree-sitter splits Python, JavaScript, TypeScript, Go and Java into function and class chunks (other files into line windows). Retrieval is BM25 over the code plus BM25 over path and symbol names. `python evals/retrieval.py` measures recall@k; see `evals/retrieval_results.md`.
3. **Agent** (`backend/agent.py`, LangGraph): plan the sections, write each from retrieved code, verify, revise once, then remove any line that still carries an unsupported claim.
4. **Verify** (`backend/verify.py`): checks that every file, command (`python x.py`, `npm run x`, `make x`, `pip install -r x`), environment variable and route named in the text exists in the repo. It does not judge prose; a sentence can still be wrong about what the code does.

Repository text is treated as data: the system prompt says so, files are delimited, and HTML is stripped from the output (the UI also renders markdown without HTML).

Limits: public repos only, up to 1500 files or 4 MB of text; the free-tier LLMs make a run take one to two minutes.

## Evaluation

20 pinned public repos (`evals/repos.txt`), old single prompt vs the agent, same model chain (`python evals/compare.py`, full table in `evals/results.md`). A claim is a file path, command, env var, route or clone URL in the README, checked against the repo.

| metric | old single prompt | agent |
|---|---|---|
| faithfulness (supported / checked claims) | 91.2% | 97.4% |
| unsupported claims per README | 1.6 | 0.3 |
| missing-section rate | 17.7% | 0.0% |
| tokens per README | 9,756 | 31,635 |
| LLM calls per README | 1.0 | 8.6 |
| latency, seconds | 9 | 98 |

The agent's revision pass fixed 7 of 14 flagged claims and the final scrub removed 7 lines. Caveats:

- The verifier checks files, commands, env vars and routes only. It does not judge prose, and it matches leniently (a bare file name matches at any depth).
- The agent adds sections the repo's facts call for (config if env vars are read, testing if tests exist, license if a LICENSE exists). The eval's missing-section rate uses the same facts, so the 0.0% is partly by construction.
- The agent checks fewer claims per README (13.4 vs 18.8), so faithfulness is not a like-for-like count.
- 20 repos, one run each. Retrieval alone is measured separately in `evals/retrieval_results.md`.

## API

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health` | no | Liveness probe |
| GET | `/models` | no | Allowlisted models that have a key configured |
| POST | `/generate-readme` | Bearer Firebase ID token | Body: `repo_url`, optional `model`, optional `mode` (`agent` default, or `baseline` for the old single prompt). Returns `readme`, `files_processed`, and for the agent `claims_checked`, `claims_fixed`, `claims_removed` |
| POST | `/generate-readme/stream` | Bearer Firebase ID token | Same body; server-sent events `progress`, then `done` (the JSON above) or `error` |

Errors (`{"detail": ...}`): 401 missing or invalid token, 422 bad URL, 400 private or empty repo or unknown model, 429 daily limit, 503 provider quota exhausted.

## Integrations

**MCP server.** `python mcp_server.py` (from `backend/`) serves two tools over stdio: `generate_readme(repo_url)` and `verify_readme(repo_url, markdown)`, which lists the claims in any README that the repo's code does not support. It uses `GROQ_API_KEY` / `GEMINI_API_KEY` from the environment. Client config:

```json
{"mcpServers": {"readme-generator": {"command": "python", "args": ["mcp_server.py"], "cwd": "backend"}}}
```

**GitHub App.** `python github_app.py owner/name` (from `backend/`) generates a README and opens it as a pull request from the App. `POST /open-readme-pr` does the same for a signed-in user. Both work only where the App is installed, and the endpoint only for repos listed in `PR_ALLOWED_REPOS`. Set `GITHUB_APP_ID` and `GITHUB_APP_PRIVATE_KEY` (see `backend/.env.example`). The App needs Contents and Pull requests read/write; no webhook is used.

## Docker, CI and tracing

- `docker build -t readme-generator backend` builds the API image; run it with `docker run -p 8000:8000 --env-file backend/.env readme-generator`.
- `render.yaml` deploys the image to Render's free plan; enter the two LLM keys in the dashboard, then point `REACT_APP_API_URL` in Vercel at the Render URL. A free service sleeps when idle, so the first request after a pause is slow.
- CI (`.github/workflows/ci.yml`) runs ruff, pytest, the frontend build, a Docker build with a `/health` check under a 512 MB limit, and a gitleaks scan of the history.
- Tracing is off unless `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set. With them, each run and LLM call, including prompts built from public repo code, is sent to Langfuse.

## Run locally

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt
cp backend/.env.example backend/.env   # fill in
cd backend && ../.venv/Scripts/python.exe -m uvicorn app:app --port 5000
cd frontend && npm install && npm start
```

Frontend variables: `REACT_APP_API_URL` and the `REACT_APP_FIREBASE_*` values from the Firebase console.

## Test

```bash
.venv/Scripts/python.exe -m pytest backend -q
```
