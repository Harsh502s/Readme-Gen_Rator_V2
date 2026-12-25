"""Fetch a public repo's files and build the README prompt."""
import logging
import re
from pathlib import Path

from github import Github, GithubException

import config
from utils import convert_notebook_to_python

logger = logging.getLogger(__name__)

TEXT_EXT = (".py", ".js", ".jsx", ".ts", ".tsx", ".json", ".txt", ".md", ".yaml", ".yml",
            ".html", ".css", ".go", ".java", ".cpp", ".c", ".toml")
URL_RE = re.compile(r"^https://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")
TEMPLATE = (Path(__file__).parent / "template.txt").read_text("utf-8")


class RepoError(ValueError):
    """The repository cannot be documented (missing, private, empty)."""


def parse_repo_url(url: str) -> str:
    """Return 'owner/name' for a github.com repo URL, else raise ValueError."""
    match = URL_RE.match(url.strip())
    if not match:
        raise ValueError("Enter a URL like https://github.com/owner/repo")
    return f"{match[1]}/{match[2]}"


def get_repo_contents(repo_name: str) -> dict[str, str]:
    """Root-level text files of a public repo, within the configured size caps."""
    try:
        repo = Github(config.GITHUB_TOKEN).get_repo(repo_name)
        if repo.private:  # free-tier LLM providers may keep prompts
            raise RepoError("Private repositories are not supported.")
        entries = repo.get_contents("")
    except GithubException as error:
        raise RepoError("Repository not found or not accessible.") from error
    files, total = {}, 0
    for entry in entries:
        if len(files) >= config.MAX_FILES or total >= config.MAX_TOTAL_CHARS:
            break
        if entry.type != "file" or not entry.name.lower().endswith(TEXT_EXT + (".ipynb",)):
            continue
        text = entry.decoded_content.decode("utf-8", errors="ignore")
        if entry.name.endswith(".ipynb"):
            text = convert_notebook_to_python(text)
        text = text[: config.MAX_FILE_CHARS][: config.MAX_TOTAL_CHARS - total]
        files[entry.path] = text
        total += len(text)
    if not files:
        raise RepoError("No readable text files found at the repository root.")
    return files


def build_prompt(repo_url: str, files: dict[str, str]) -> str:
    """Fill the README template with the repo's files."""
    body = "".join(f"File: {name}:\n{text}\n\n" for name, text in files.items())
    return TEMPLATE.format(repo_url=repo_url, file_contents=body)
