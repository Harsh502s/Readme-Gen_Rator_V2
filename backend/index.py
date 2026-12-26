"""Chunk a repo by function and class with tree-sitter and retrieve chunks with BM25 over code and symbols."""
import math
import re
from collections import Counter
from dataclasses import dataclass

from ingest import SourceFile

WINDOW, OVERLAP, MAX_CHUNK_CHARS = 60, 10, 4000

_LANGS = {".py": "python", ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript", ".cjs": "javascript",
          ".ts": "typescript", ".go": "go", ".java": "java"}
_UNITS = {  # node types that start a chunk
    "python": {"function_definition", "class_definition"},
    "javascript": {"function_declaration", "class_declaration", "method_definition", "generator_function_declaration"},
    "typescript": {"function_declaration", "class_declaration", "method_definition", "interface_declaration"},
    "go": {"function_declaration", "method_declaration", "type_declaration"},
    "java": {"class_declaration", "interface_declaration", "method_declaration", "enum_declaration"},
}
_parsers: dict = {}


@dataclass(frozen=True)
class Chunk:
    """A span of one file; `symbol` is the function or class name, empty for plain text windows."""

    path: str
    start: int  # 1-based line numbers, inclusive
    end: int
    symbol: str
    text: str


def _parser(lang: str):
    if lang not in _parsers:
        import tree_sitter
        module = {"javascript": "tree_sitter_javascript", "python": "tree_sitter_python",
                  "go": "tree_sitter_go", "java": "tree_sitter_java"}.get(lang)
        if lang == "typescript":
            import tree_sitter_typescript
            language = tree_sitter.Language(tree_sitter_typescript.language_typescript())
        else:
            language = tree_sitter.Language(__import__(module).language())
        _parsers[lang] = tree_sitter.Parser(language)
    return _parsers[lang]


def _windows(path: str, lines: list[str], first: int = 1) -> list[Chunk]:
    out, step = [], WINDOW - OVERLAP
    for i in range(0, max(len(lines), 1), step):
        part = lines[i:i + WINDOW]
        if part:
            out.append(Chunk(path, first + i, first + i + len(part) - 1, "", "\n".join(part)[:MAX_CHUNK_CHARS]))
        if i + WINDOW >= len(lines):
            break
    return out


def _symbol(node) -> str:
    name = node.child_by_field_name("name")
    if name is None:  # Go `type X struct`
        for child in node.children:
            name = child.child_by_field_name("name")
            if name is not None:
                break
    return name.text.decode("utf-8", "ignore") if name is not None else ""


def chunk_file(file: SourceFile) -> list[Chunk]:
    """Split by top-level function/class for known languages (the code between them is kept), else by line windows."""
    lines = file.text.split("\n")
    lang = _LANGS.get("." + file.path.rsplit(".", 1)[-1].lower()) if "." in file.path else None
    if not lang:
        return _windows(file.path, lines)
    try:
        tree = _parser(lang).parse(file.text.encode("utf-8"))
    except Exception:  # a missing or broken grammar must not stop indexing
        return _windows(file.path, lines)
    chunks, covered = [], 0  # covered = 0-based index of the first line not yet in a chunk

    def emit(first: int, last: int, symbol: str) -> None:
        body = "\n".join(lines[first:last + 1])
        if body.strip():
            for c in (_windows(file.path, lines[first:last + 1], first + 1) if len(body) > MAX_CHUNK_CHARS
                      else [Chunk(file.path, first + 1, last + 1, symbol, body)]):
                chunks.append(Chunk(c.path, c.start, c.end, symbol, c.text))

    def visit(node) -> None:
        nonlocal covered
        for child in node.children:
            if child.type in _UNITS[lang]:
                if child.start_point[0] > covered:
                    emit(covered, child.start_point[0] - 1, "")
                emit(max(child.start_point[0], covered), child.end_point[0], _symbol(child))
                covered = max(covered, child.end_point[0] + 1)
            elif child.type in {"export_statement", "decorated_definition", "program", "module", "source_file",
                                "class_body", "declaration_list"} and child.child_count:
                visit(child)

    visit(tree.root_node)
    if covered < len(lines):
        emit(covered, len(lines) - 1, "")
    return chunks or _windows(file.path, lines)


def tokens(text: str) -> list[str]:
    """Identifier-aware tokens: `getUserName` and `get_user_name` both give get, user, name (plus the whole word)."""
    out = []
    for word in re.findall(r"[A-Za-z][A-Za-z0-9]*(?:[_-][A-Za-z0-9]+)*", text):
        out.append(word.lower())
        parts = [p for w in re.split(r"[_-]", word) for p in re.findall(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])", w)]
        if len(parts) > 1:
            out.extend(p.lower() for p in parts)
    return out


class _BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(d) for d in docs]
        self.len = [len(d) for d in docs]
        self.avg = (sum(self.len) / len(docs)) or 1 if docs else 1
        df = Counter(t for c in self.tf for t in c)
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: list[str]) -> list[float]:
        out = []
        for tf, length in zip(self.tf, self.len):
            s = 0.0
            for t in query:
                f = tf.get(t)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * length / self.avg))
            out.append(s)
        return out


class Index:
    """BM25 over chunk text plus a second BM25 over path and symbol names, which is weighted higher."""

    def __init__(self, files: list[SourceFile], meta_weight: float = 2.0, dense: bool = False):
        self.chunks = [c for f in files for c in chunk_file(f)]
        self.meta_weight = meta_weight
        self._vectors = None
        if dense:  # optional ONNX embeddings fused with BM25 by reciprocal rank
            self._vectors = _embed([f"{c.path} {c.symbol}\n{c.text[:1500]}" for c in self.chunks])
        self._body = _BM25([tokens(c.text) for c in self.chunks])
        self._meta = _BM25([tokens(c.path + " " + c.symbol) for c in self.chunks])

    def retrieve(self, query: str, k: int = 8) -> list[Chunk]:
        """The k best chunks for a natural-language or identifier query."""
        q = list(dict.fromkeys(tokens(query)))
        if not q or not self.chunks:
            return []
        body, meta = self._body.scores(q), self._meta.scores(q)
        lexical = [body[i] + self.meta_weight * meta[i] for i in range(len(self.chunks))]
        order = sorted(range(len(self.chunks)), key=lambda i: -lexical[i])
        if self._vectors is not None:
            sim = (self._vectors @ _embed([query])[0]).tolist()
            dense_order = sorted(range(len(self.chunks)), key=lambda i: -sim[i])
            rrf = [0.0] * len(self.chunks)
            for ranking in (order, dense_order):
                for rank, i in enumerate(ranking):
                    rrf[i] += 1 / (60 + rank)
            order = sorted(range(len(self.chunks)), key=lambda i: -rrf[i])
            body = [1.0] * len(self.chunks)  # every chunk has a dense score, so none is filtered out
        return [self.chunks[i] for i in order[:k] if body[i] + meta[i] > 0]


_embedder = None


def _embed(texts: list[str]):
    """Unit-length vectors from a small ONNX model (downloaded on first use)."""
    global _embedder
    import numpy as np
    if _embedder is None:
        from fastembed import TextEmbedding
        _embedder = TextEmbedding("BAAI/bge-small-en-v1.5")
    vectors = np.array(list(_embedder.embed(texts)))
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
