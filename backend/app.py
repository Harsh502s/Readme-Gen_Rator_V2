"""FastAPI backend: authenticated README generation."""
import json
import logging
import queue
import threading
from typing import Literal

import agent
import auth
import config
import github_app
import ingest
import services
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from llm import LLM, LLMError, LLMQuotaError
from pydantic import BaseModel, field_validator

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="README Generator")
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)

_llm = LLM()


def get_llm() -> LLM:
    """Dependency so tests can swap the LLM."""
    return _llm


class GenerateRequest(BaseModel):
    """Body of POST /generate-readme."""

    repo_url: str
    model: str | None = None
    mode: Literal["agent", "baseline"] = "agent"

    @field_validator("repo_url")
    @classmethod
    def _github_url(cls, value: str) -> str:
        services.parse_repo_url(value)
        return value.strip()


@app.get("/health")
def health():
    """Liveness probe."""
    return {"status": "ok"}


@app.get("/models")
def models(llm: LLM = Depends(get_llm)):
    """Allowlisted models that have a key configured."""
    return {"available_models": list(llm.providers)}


def _generate(body: GenerateRequest, llm: LLM, on_event) -> dict:
    """Fetch the repo and write its README; raises HTTPException with a user-safe message."""
    try:
        files = ingest.fetch_repo(services.parse_repo_url(body.repo_url))
    except ingest.RepoError as error:
        raise HTTPException(400, str(error)) from error
    try:
        if body.mode == "baseline":
            readme = llm.complete(services.baseline_prompt(body.repo_url, files), model=body.model)
            return {"readme": readme, "files_processed": len(files)}
        result = agent.run(files, body.repo_url, llm, on_event, body.model)
    except LLMQuotaError as error:
        raise HTTPException(503, str(error)) from error
    except LLMError as error:
        logger.error("LLM failed: %s", error)
        raise HTTPException(502, "The language model could not answer. Try again later.") from error
    return {"readme": result.readme, "files_processed": len(files), "claims_checked": result.claims,
            "claims_fixed": result.issues_first_pass - result.issues_final, "claims_removed": result.issues_final}


def _admit(body: GenerateRequest, uid: str, llm: LLM) -> None:
    if body.model and body.model not in llm.providers:
        raise HTTPException(400, f"Model '{body.model}' is not available.")
    auth.check_rate_limit(uid)


@app.post("/generate-readme")
def generate_readme(body: GenerateRequest, uid: str = Depends(auth.current_user), llm: LLM = Depends(get_llm)):
    """Generate a README for a public GitHub repo and return it."""
    _admit(body, uid, llm)
    return _generate(body, llm, lambda stage, detail: None)


@app.post("/generate-readme/stream")
def generate_readme_stream(body: GenerateRequest, uid: str = Depends(auth.current_user), llm: LLM = Depends(get_llm)):
    """Same as /generate-readme, as server-sent events: `progress` events, then `done` or `error`."""
    _admit(body, uid, llm)
    events: queue.Queue = queue.Queue()

    def work() -> None:
        try:
            events.put(("done", _generate(body, llm, lambda stage, detail: events.put(("progress", {"stage": stage, "detail": detail})))))
        except HTTPException as error:
            events.put(("error", {"detail": error.detail}))
        except Exception:
            logger.exception("Generation failed")
            events.put(("error", {"detail": "Generation failed."}))
        events.put(None)

    threading.Thread(target=work, daemon=True).start()

    def stream():
        while (item := events.get()) is not None:
            yield f"event: {item[0]}\ndata: {json.dumps(item[1])}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@app.post("/open-readme-pr")
def open_readme_pr(body: GenerateRequest, uid: str = Depends(auth.current_user), llm: LLM = Depends(get_llm)):
    """Generate a README with the agent and open it as a pull request through the GitHub App."""
    owner, name = services.parse_repo_url(body.repo_url)
    if f"{owner}/{name}".lower() not in config.PR_ALLOWED_REPOS:
        raise HTTPException(403, "Pull requests are not enabled for this repository.")
    _admit(body, uid, llm)
    result = _generate(body.model_copy(update={"mode": "agent"}), llm, lambda stage, detail: None)
    try:
        url = github_app.open_readme_pr(owner, name, result["readme"], github_app.pr_body(
            result["claims_checked"], result["claims_fixed"], result["claims_removed"]))
    except github_app.AppError as error:
        raise HTTPException(502, str(error)) from error
    return {"pull_request": url, **{k: result[k] for k in ("claims_checked", "claims_fixed", "claims_removed")}}
