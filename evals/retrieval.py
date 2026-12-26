"""recall@k of the index on evals/retrieval_questions.json. Run from the repo root: python evals/retrieval.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))
import ingest  # noqa: E402
from index import Index  # noqa: E402

KS = (3, 5, 10)
VARIANTS = {"body only": (0.0, False), "body + path/symbol": (2.0, False), "hybrid with embeddings (RRF)": (2.0, True)}


def main() -> None:
    data = json.loads((Path(__file__).parent / "retrieval_questions.json").read_text("utf-8"))
    hits = {v: {k: 0 for k in KS} for v in VARIANTS}
    total = 0
    for repo in data["repos"]:
        owner, name = repo["url"].rstrip("/").split("/")[-2:]
        files = ingest.fetch_repo((owner, name), repo["sha"])
        indexes = {v: Index(files, meta_weight=w, dense=d) for v, (w, d) in VARIANTS.items()}
        for item in repo["questions"]:
            total += 1
            for variant, index in indexes.items():
                ranked = [c.path for c in index.retrieve(item["q"], max(KS))]
                for k in KS:
                    hits[variant][k] += any(g in ranked[:k] for g in item["gold"])
        print(f"{owner}/{name}: {len(files)} files, {len(indexes['body only'].chunks)} chunks", file=sys.stderr)
    lines = [f"recall@k over {total} questions in {len(data['repos'])} repos (a hit = a gold file in the top-k chunks)", "",
             "| variant | " + " | ".join(f"@{k}" for k in KS) + " |", "|---|" + "---|" * len(KS)]
    for variant in VARIANTS:
        lines.append(f"| {variant} | " + " | ".join(f"{hits[variant][k] / total:.2f}" for k in KS) + " |")
    out = "\n".join(lines) + "\n"
    (Path(__file__).parent / "retrieval_results.md").write_text(out, "utf-8")
    print(out)


if __name__ == "__main__":
    main()
