"""Old single prompt vs the agent on the repos in evals/repos.txt. Resumable: python evals/compare.py [--limit N]

Faithfulness = supported claims / claims checked by backend/verify.py (files, commands, env vars, routes).
Both systems are scored on their raw output; the agent's score is after its one revision and before the scrub.
"""
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "backend"))
import agent  # noqa: E402
import ingest  # noqa: E402
import services  # noqa: E402
import verify  # noqa: E402
from llm import LLM, LLMQuotaError  # noqa: E402

RESULTS = HERE / "results.jsonl"
SECTIONS = {  # name: (heading regex, applies to repo?)
    "overview": (r"overview|introduction|about|what is|description", lambda f, p: True),
    "installation": (r"install|setup|getting started|quick ?start", lambda f, p: True),
    "usage": (r"usage|example|quick ?start|getting started|how to", lambda f, p: True),
    "configuration": (r"config|environment|settings|options", lambda f, p: any(
        re.search(r"os\.getenv|os\.environ|process\.env|\.env", x.text) for x in f)),
    "testing": (r"test", lambda f, p: any(re.search(r"(^|/)(tests?|__tests__|spec)(/|\.)|_test\.|\.test\.", x.path) for x in f)),
    "license": (r"licen[sc]e", lambda f, p: any(x.path.upper().startswith(("LICENSE", "COPYING")) for x in f)),
}


def missing_sections(readme: str, files) -> tuple[int, int]:
    """(missing, expected) for the sections that apply to this repo."""
    text = readme.strip()
    body = text.split("\n", 1)[1] if text.startswith("# ") else text
    headings = " ".join(re.findall(r"^#{1,4}\s*(.+)$", readme, re.M)).lower()
    intro = re.split(r"^##", body, maxsplit=1, flags=re.M)[0].strip()
    missing = expected = 0
    for name, (pattern, applies) in SECTIONS.items():
        if applies(files, None):
            expected += 1
            present = bool(re.search(pattern, headings)) or (name == "overview" and len(intro) > 60)
            missing += not present
    return missing, expected


def unfence(text: str) -> str:
    """Remove a ```markdown wrapper some models add around the whole reply."""
    m = re.match(r"^\s*```(?:markdown|md)?\n(.*)\n```\s*$", text, re.S)
    return m[1] if m else text


def score(readme: str, files, repo_url: str) -> dict:
    issues, claims = verify.check(readme, verify.Facts(files, repo_url))
    missing, expected = missing_sections(readme, files)
    return {"claims": claims, "unsupported": len(issues), "missing": missing, "expected": expected,
            "chars": len(readme)}


def timed(fn, llm):
    start, calls, tokens = time.time(), llm.calls, llm.tokens
    for attempt in range(6):  # free-tier per-minute limits: wait and retry; finished calls are cached
        try:
            out = fn()
            break
        except LLMQuotaError:
            if attempt == 5:
                raise
            time.sleep(65)
    return out, {"seconds": round(time.time() - start, 1), "calls": llm.calls - calls, "tokens": llm.tokens - tokens}


def main() -> None:
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    done = {json.loads(line)["repo"] for line in RESULTS.read_text("utf-8").splitlines()} if RESULTS.exists() else set()
    llm = LLM()
    print("providers:", list(llm.providers), file=sys.stderr)
    todo = [line.split() for line in (HERE / "repos.txt").read_text().splitlines() if line.strip()][:limit]
    for name, sha in todo:
        if name in done:
            continue
        url, row = f"https://github.com/{name}", {"repo": name, "sha": sha}
        try:
            files = ingest.fetch_repo(tuple(name.split("/")), sha)
            row["files"] = len(files)
            text, row["baseline"] = timed(lambda: llm.complete(services.baseline_prompt(url, files)), llm)
            row["baseline"] |= score(unfence(text), files, url)
            result, row["agent"] = timed(lambda: agent.run(files, url, llm), llm)
            row["agent"] |= score(result.readme, files, url)
            raw = score(result.readme, files, url)  # after the scrub: nothing unsupported can remain
            row["agent"] |= {"claims": result.claims, "unsupported": result.issues_final,
                             "unsupported_first_pass": result.issues_first_pass, "scrubbed_lines": result.scrubbed_lines,
                             "missing": raw["missing"], "expected": raw["expected"]}
            (HERE / "samples").mkdir(exist_ok=True)
            (HERE / "samples" / f"{name.replace('/', '__')}.md").write_text(result.readme, "utf-8")
        except Exception as error:  # one failing repo must not stop the run; it is reported as an error row
            row["error"] = f"{type(error).__name__}: {error}"[:200]
        with RESULTS.open("a", encoding="utf-8") as out:
            out.write(json.dumps(row) + "\n")
        print(name, row.get("error", "ok"), file=sys.stderr)
    report()


def report() -> None:
    rows = [json.loads(line) for line in RESULTS.read_text("utf-8").splitlines()]
    ok = [r for r in rows if "error" not in r]
    lines = [f"{len(ok)} repos scored, {len(rows) - len(ok)} failed. Same model chain for both systems.", "",
             "| metric | old single prompt | agent |", "|---|---|---|"]

    def agg(system, fn):
        return fn([r[system] for r in ok])

    faith = lambda xs: 1 - sum(x["unsupported"] for x in xs) / max(sum(x["claims"] for x in xs), 1)  # noqa: E731
    miss = lambda xs: sum(x["missing"] for x in xs) / max(sum(x["expected"] for x in xs), 1)  # noqa: E731
    mean = lambda key: (lambda xs: sum(x[key] for x in xs) / max(len(xs), 1))  # noqa: E731
    for label, fn, fmt in [
        ("faithfulness (supported claims / claims checked)", faith, "{:.1%}"),
        ("claims checked per README", mean("claims"), "{:.1f}"),
        ("unsupported claims per README", mean("unsupported"), "{:.1f}"),
        ("missing-section rate", miss, "{:.1%}"),
        ("tokens per README", mean("tokens"), "{:,.0f}"),
        ("LLM calls per README", mean("calls"), "{:.1f}"),
        ("latency, seconds (first run)", mean("seconds"), "{:.0f}"),
    ]:
        lines.append(f"| {label} | {fmt.format(agg('baseline', fn))} | {fmt.format(agg('agent', fn))} |")
    lines += ["", f"Agent claims fixed by its revision pass: {sum(r['agent']['unsupported_first_pass'] - r['agent']['unsupported'] for r in ok)} "
              f"of {sum(r['agent']['unsupported_first_pass'] for r in ok)}; lines removed by the final scrub: "
              f"{sum(r['agent']['scrubbed_lines'] for r in ok)}.", "", "| repo | files | old: unsupported / claims | agent: unsupported / claims |", "|---|---|---|---|"]
    for r in ok:
        b, a = r["baseline"], r["agent"]
        lines.append(f"| {r['repo']} | {r['files']} | {b['unsupported']} / {b['claims']} | {a['unsupported']} / {a['claims']} |")
    for r in rows:
        if "error" in r:
            lines.append(f"| {r['repo']} | | error: {r['error']} | |")
    (HERE / "results.md").write_text("\n".join(lines) + "\n", "utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    report() if "--report" in sys.argv else main()
