# README Generator

Generates a README for a public GitHub repository with a free-tier LLM (Groq `openai/gpt-oss-120b`, falling back to Gemini `gemini-3.5-flash-lite`).

- `backend/`: FastAPI API. Requests need a Firebase ID token and are limited per user per day.
- `frontend/`: React app with Firebase sign-in (Google, GitHub), deployed on Vercel.

The generator currently reads only the files at the repository root.

## API

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health` | no | Liveness probe |
| GET | `/models` | no | Allowlisted models that have a key configured |
| POST | `/generate-readme` | Bearer Firebase ID token | Body: `repo_url`, optional `model`. Returns `readme`, `files_processed` |

Errors: 401 missing or invalid token, 422 bad URL, 400 private or empty repo or unknown model, 429 daily limit, 503 provider quota exhausted.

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
