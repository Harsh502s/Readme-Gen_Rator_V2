"""FastAPI backend: authenticated README generation."""
import logging

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator

import auth
import config
import services
from llm import LLM, LLMError, LLMQuotaError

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


@app.post("/generate-readme")
def generate_readme(body: GenerateRequest, uid: str = Depends(auth.current_user), llm: LLM = Depends(get_llm)):
    """Generate a README for a public GitHub repo."""
    if body.model and body.model not in llm.providers:
        raise HTTPException(400, f"Model '{body.model}' is not available.")
    auth.check_rate_limit(uid)
    try:
        files = services.get_repo_contents(services.parse_repo_url(body.repo_url))
    except services.RepoError as error:
        raise HTTPException(400, str(error)) from error
    try:
        text = llm.complete(services.build_prompt(body.repo_url, files), model=body.model)
    except LLMQuotaError as error:
        raise HTTPException(503, str(error)) from error
    except LLMError as error:
        logger.error("LLM failed: %s", error)
        raise HTTPException(502, "The language model could not answer. Try again later.") from error
    return {"readme": text, "files_processed": len(files)}
