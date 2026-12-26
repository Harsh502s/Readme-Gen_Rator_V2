"""Check the checkable claims in generated markdown against the repo: files, commands, env vars, routes."""
import json
import re
from dataclasses import dataclass

from ingest import SourceFile

FILE_EXT = {"py", "js", "jsx", "ts", "tsx", "mjs", "cjs", "json", "md", "txt", "yml", "yaml", "toml", "cfg", "ini",
            "go", "java", "html", "css", "sh", "ipynb", "rs", "rb", "php", "c", "cpp", "h", "sql", "lock"}
SPECIAL_FILES = {"Dockerfile", "Makefile", "LICENSE", "Procfile", "Jenkinsfile"}
GENERIC_ENV = {"PATH", "HOME", "PYTHONPATH", "NODE_ENV", "VIRTUAL_ENV", "USER", "TRUE", "FALSE", "NONE", "NULL"}
SHELL_LANGS = {"", "bash", "sh", "shell", "console", "zsh", "powershell", "cmd", "text"}
_FENCE = re.compile(r"^\s*```(\w*)")
_INLINE = re.compile(r"`([^`\n]+)`")


@dataclass(frozen=True)
class Issue:
    """A claim that the repo does not support. `line` is the full markdown line it came from."""

    kind: str  # file | command | env | route | clone
    claim: str
    line: str


class Facts:
    """What is true of a repo, precomputed once."""

    def __init__(self, files: list[SourceFile], repo_url: str = ""):
        self.paths = {f.path for f in files}
        self.dirs = {p.rsplit("/", 1)[0] for p in self.paths if "/" in p}
        self.dirs |= {d.rsplit("/", 1)[0] for d in set(self.dirs) if "/" in d}
        self.basenames = {p.rsplit("/", 1)[-1] for p in self.paths}
        self.text = "\n".join(f.text for f in files)
        self.env_names = set(re.findall(r"[A-Z][A-Z0-9_]{3,}", self.text))
        self.npm_scripts, self.make_targets = set(), set()
        for f in files:
            name = f.path.rsplit("/", 1)[-1]
            if name == "package.json":
                try:
                    self.npm_scripts |= set((json.loads(f.text).get("scripts") or {}))
                except (ValueError, AttributeError):
                    pass
            elif name in {"Makefile", "makefile", "GNUmakefile"}:
                self.make_targets |= set(re.findall(r"^([A-Za-z0-9_.-]+)\s*:(?!=)", f.text, re.M))
        self.repo = "/".join(repo_url.rstrip("/").split("/")[-2:]).lower() if repo_url else ""

    def has_path(self, token: str) -> bool:
        """A file or directory named in the repo; a bare name matches at any depth."""
        token = token.strip().lstrip("./").rstrip("/")
        if not token or token.startswith(".env"):  # .env is never ingested but is the usual config file
            return True
        if "*" in token:
            prefix = token.split("*", 1)[0]
            return any(p.startswith(prefix) for p in self.paths)
        return (token in self.paths or token in self.dirs or token in self.basenames
                or any(p.endswith("/" + token) or p.startswith(token + "/") for p in self.paths))


def _looks_like_file(token: str) -> bool:
    if " " in token or "://" in token or token.startswith(("/", "~", "-", "$", "<", "@")) or "{" in token:
        return False
    name = token.rstrip("/").rsplit("/", 1)[-1]
    return name in SPECIAL_FILES or (("." in name) and name.rsplit(".", 1)[-1].lower() in FILE_EXT and name[0] != ".") \
        or (token.endswith("/") and len(token) > 1)


def _check_command(cmd: str, facts: Facts) -> list[tuple[str, str]]:
    """(kind, claim) pairs that fail for one shell line."""
    cmd = re.sub(r"^\s*(\$|>|PS [^>]*>)\s*", "", cmd).strip()
    bad = []
    words = cmd.split()
    if not words:
        return bad
    tool, rest = words[0], words[1:]
    args = [w for w in rest if not w.startswith("-")]
    if tool == "git" and rest[:1] == ["clone"] and args[1:]:
        url = args[1].lower().removesuffix(".git").rstrip("/")
        if "github.com/" in url and facts.repo and "/".join(url.split("/")[-2:]) != facts.repo:
            bad.append(("clone", args[1]))
    elif tool in {"python", "python3", "py"} and args and rest[0] != "-m":
        if args[0].endswith(".py") and not facts.has_path(args[0]):
            bad.append(("command", args[0]))
    elif tool in {"python", "python3", "py"} and rest[:1] == ["-m"] and len(rest) > 1:
        mod = rest[1].replace(".", "/")
        if rest[1] not in {"pip", "venv", "pytest", "uvicorn", "http.server", "flask", "streamlit", "build", "ruff"} \
                and not (facts.has_path(mod) or facts.has_path(mod + ".py")):
            bad.append(("command", rest[1]))
    elif tool == "pip" and "-r" in rest and rest.index("-r") + 1 < len(rest):
        if not facts.has_path(rest[rest.index("-r") + 1]):
            bad.append(("file", rest[rest.index("-r") + 1]))
    elif tool in {"npm", "yarn", "pnpm"} and args:
        script = args[1] if args[0] == "run" and len(args) > 1 else args[0]
        builtin = {"install", "i", "ci", "init", "add", "update", "audit", "publish", "link", "run", "exec", "create"}
        if (args[0] == "run" or args[0] in {"start", "test"} or (tool != "npm" and args[0] not in builtin)) \
                and script not in builtin and script not in facts.npm_scripts:
            bad.append(("command", f"{tool} {args[0] if args[0] != 'run' else 'run ' + script}"))
    elif tool == "make" and args and args[0] not in facts.make_targets:
        bad.append(("command", f"make {args[0]}"))
    elif tool in {"node", "bash", "sh", "go"} and args:
        target = args[1] if tool == "go" and args[0] == "run" and len(args) > 1 else args[0]
        if target not in {"build", "test", "run", "get", "mod", "install", "."} and _looks_like_file(target) \
                and not facts.has_path(target):
            bad.append(("command", target))
    elif tool.startswith("./") and not facts.has_path(tool):
        bad.append(("command", tool))
    elif tool == "pytest" and args and _looks_like_file(args[0]) and not facts.has_path(args[0]):
        bad.append(("command", args[0]))
    return bad


def check(markdown: str, facts: Facts) -> tuple[list[Issue], int]:
    """Return (issues, number of claims checked) for a markdown string."""
    issues, total = [], 0
    lang = None  # None outside a fence
    for line in markdown.split("\n"):
        fence = _FENCE.match(line)
        if fence:
            lang = None if lang is not None else fence.group(1).lower()
            continue
        found: list[tuple[str, str]] = []
        if lang is not None:
            if lang in SHELL_LANGS:
                tree = re.match(r"^[\s│|]*[├└]──\s*([^\s#]+)", line)
                if tree:
                    total += 1
                    if not facts.has_path(tree[1]):
                        found.append(("file", tree[1]))
                elif line.strip() and not line.strip().startswith("#"):
                    total += 1
                    found += _check_command(line, facts)
                env = re.match(r"^\s*(?:export\s+)?([A-Z][A-Z0-9_]{3,})\s*=", line)
                if env and env[1] not in GENERIC_ENV:
                    total += 1
                    if env[1] not in facts.env_names:
                        found.append(("env", env[1]))
        else:
            for token in _INLINE.findall(line):
                token = token.strip()
                route = re.match(r"^(?:(?:GET|POST|PUT|PATCH|DELETE)\s+)?(/[\w/{}:<>.-]+)$", token)
                if route and not _looks_like_file(token):
                    total += 1
                    static = re.split(r"[{:<]", route[1])[0].rstrip("/")
                    if len(static) > 1 and static not in facts.text and not facts.has_path(static.lstrip("/")):
                        found.append(("route", token))
                elif re.fullmatch(r"[A-Z][A-Z0-9_]{3,}", token) and "_" in token and token not in GENERIC_ENV:
                    total += 1
                    if token not in facts.env_names:
                        found.append(("env", token))
                elif _looks_like_file(token):
                    total += 1
                    if not facts.has_path(token):
                        found.append(("file", token))
                elif re.match(r"^(python3?|pip|npm|yarn|pnpm|make|node|git clone|pytest|go run)\s", token):
                    total += 1
                    found += _check_command(token, facts)
        issues += [Issue(kind, claim, line) for kind, claim in found]
    return issues, total


def scrub(markdown: str, issues: list[Issue]) -> tuple[str, int]:
    """Delete every line that carries an unsupported claim. Returns (markdown, lines removed)."""
    bad = {i.line for i in issues}
    kept = [line for line in markdown.split("\n") if line not in bad]
    return "\n".join(kept), len(markdown.split("\n")) - len(kept)
