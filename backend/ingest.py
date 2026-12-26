"""Download a public GitHub repo as a tarball and return its readable text files."""
import io
import re
import tarfile
from dataclasses import dataclass

import requests
from utils import convert_notebook_to_python

MAX_DOWNLOAD = 40 * 1024 * 1024
MAX_FILES = 1500
MAX_FILE_BYTES = 200_000
MAX_TOTAL_CHARS = 4_000_000

IGNORE_DIRS = {".git", "node_modules", "vendor", "dist", "build", "target", "__pycache__", ".venv", "venv",
               ".idea", ".vscode", "coverage", ".next", ".tox", "site-packages", "bower_components"}
IGNORE_FILES = re.compile(r"(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|Pipfile\.lock|uv\.lock|"
                          r"Cargo\.lock|go\.sum|composer\.lock|.*\.min\.(js|css)|.*\.map|\.DS_Store)$")
BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".pdf", ".zip", ".gz", ".tar", ".whl", ".jar",
              ".exe", ".dll", ".so", ".dylib", ".woff", ".woff2", ".ttf", ".eot", ".mp3", ".mp4", ".mov",
              ".pyc", ".class", ".bin", ".onnx", ".pt", ".pkl", ".parquet", ".csv", ".sqlite", ".db"}
# Never read, never sent to an LLM.
SECRET_FILES = re.compile(r"(^|/)(\.env(\..*)?|.*\.(pem|key|p12|pfx|jks|keystore|crt|cer)|id_(rsa|dsa|ecdsa|ed25519)|"
                          r"\.npmrc|\.pypirc|\.netrc|credentials(\..*)?|secrets?(\..*)?|.*service[-_]?account.*\.json)$",
                          re.IGNORECASE)
# .env.example style templates hold no secrets and document configuration.
SECRET_ALLOW = re.compile(r"\.(example|sample|template|dist)$", re.IGNORECASE)
SECRET_TEXT = re.compile(r"(AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{40,}|sk-[A-Za-z0-9_-]{20,}|"
                         r"gsk_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|xox[abprs]-[A-Za-z0-9-]{10,})")
# The whole key block. Without an END line, the key-like characters that follow BEGIN.
PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----"
                         r"(?:[\s\S]{0,10000}?-----END [A-Z ]*PRIVATE KEY(?: BLOCK)?-----"
                         r"""|(?:(?:\r?\n|\\n)[ \t]*[A-Za-z0-9+/=]{4,}(?=[ \t]*(?:\r?\n|\\n|["']|$)))*)""")
_CREDENTIAL = r"(?:password|passwd|pwd|secret|token|api_?key|access_?key|secret_?key|private_?key)"
# Hardcoded values only: the name is kept, the value is masked.
CREDENTIAL_VALUES = (
    # password = "value", "apiKey": "value", client_secret: str = "value"
    re.compile(rf"""(?i)({_CREDENTIAL}["']?(?:[ \t]*:[ \t]*str)?[ \t]*(?::=|=>|=|:)[ \t]*(["']))"""
               r"""(?:(?!\2)[^\n]){4,}(?=\2)"""),
    # PASSWORD=value or PASSWORD: value, as in env and YAML files
    re.compile(rf"(?m)(\b[A-Z0-9_]*{_CREDENTIAL.upper()}[ \t]*[:=][ \t]*)"
               r"""[^\s"'$<{}()\[\]]{4,}(?=[ \t]*(?:#.*)?\r?$)"""),
    # scheme://user:value@host
    re.compile(r"""(://[^/\s:@'"]+:)[^/\s@'"$<{]+(?=@)"""),
)


def redact(text: str) -> str:
    """Mask secrets before any text reaches an LLM, keeping the line count for line references."""
    text = PRIVATE_KEY.sub(lambda m: "[REDACTED]" + "\n" * m[0].count("\n"), text)
    text = SECRET_TEXT.sub("[REDACTED]", text)
    for pattern in CREDENTIAL_VALUES:
        text = pattern.sub(r"\1[REDACTED]", text)
    return text


class RepoError(ValueError):
    """The repository cannot be documented (missing, private, too large, empty)."""


@dataclass(frozen=True)
class SourceFile:
    """One text file of the repo, path relative to the repo root."""

    path: str
    text: str


def _download(owner: str, name: str, ref: str) -> bytes:
    url = f"https://codeload.github.com/{owner}/{name}/tar.gz/{ref}"
    try:
        with requests.get(url, stream=True, timeout=30) as reply:
            if reply.status_code == 404:  # private repos answer 404 without a token, so they are refused
                raise RepoError("Repository not found, or it is private. Only public repositories are supported.")
            reply.raise_for_status()
            data = io.BytesIO()
            for block in reply.iter_content(1 << 16):
                if data.tell() + len(block) > MAX_DOWNLOAD:
                    raise RepoError("Repository is too large (over 40 MB compressed).")
                data.write(block)
            return data.getvalue()
    except requests.RequestException as error:
        raise RepoError("Could not download the repository from GitHub.") from error


def skip_path(path: str) -> bool:
    """True for paths that are never read: ignored dirs, lockfiles, binaries, secrets."""
    parts = path.split("/")
    name = parts[-1]
    if any(p in IGNORE_DIRS for p in parts[:-1]) or IGNORE_FILES.match(name):
        return True
    if "." in name and "." + name.rsplit(".", 1)[1].lower() in BINARY_EXT:
        return True
    return bool(SECRET_FILES.search(path)) and not SECRET_ALLOW.search(path)


def fetch_repo(url_parts: tuple[str, str], ref: str = "HEAD") -> list[SourceFile]:
    """Return the repo's text files, sorted by path. `url_parts` is (owner, name)."""
    data = _download(*url_parts, ref)
    files, total = [], 0
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
            for member in archive:
                if not member.isfile() or member.size > MAX_FILE_BYTES:
                    continue
                path = member.name.split("/", 1)[1] if "/" in member.name else ""
                if not path or skip_path(path):
                    continue
                raw = archive.extractfile(member).read()
                if b"\0" in raw:
                    continue
                text = raw.decode("utf-8", errors="ignore")
                if path.endswith(".ipynb"):
                    text = convert_notebook_to_python(text)
                text = redact(text)
                files.append(SourceFile(path, text))
                total += len(text)
                if len(files) > MAX_FILES or total > MAX_TOTAL_CHARS:
                    raise RepoError(f"Repository is too large to document (over {MAX_FILES} files or "
                                    f"{MAX_TOTAL_CHARS // 1_000_000} MB of text).")
    except tarfile.TarError as error:
        raise RepoError("The repository archive could not be read.") from error
    if not files:
        raise RepoError("The repository has no readable text files.")
    return sorted(files, key=lambda f: f.path)
