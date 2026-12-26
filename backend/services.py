"""Repo URL parsing and the single-prompt baseline the agent is compared against."""
import re
from pathlib import Path

import config
from ingest import SourceFile

URL_RE = re.compile(r"^https://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")
TEMPLATE = (Path(__file__).parent / "template.txt").read_text("utf-8")


def parse_repo_url(url: str) -> tuple[str, str]:
    """Return (owner, name) for a github.com repo URL, else raise ValueError."""
    match = URL_RE.match(url.strip())
    if not match:
        raise ValueError("Enter a URL like https://github.com/owner/repo")
    return match[1], match[2]


def baseline_prompt(repo_url: str, files: list[SourceFile]) -> str:
    """The original behaviour: one prompt over the root-level files only, within the old size caps."""
    body, total, count = "", 0, 0
    for f in files:
        if "/" in f.path or count >= config.MAX_FILES or total >= config.MAX_TOTAL_CHARS:
            continue
        text = f.text[: config.MAX_FILE_CHARS][: config.MAX_TOTAL_CHARS - total]
        body += f"File: {f.path}:\n{text}\n\n"
        total += len(text)
        count += 1
    return TEMPLATE.format(repo_url=repo_url, file_contents=body)
