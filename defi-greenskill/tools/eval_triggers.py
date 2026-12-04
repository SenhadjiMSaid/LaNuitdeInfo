"""Trigger evaluation: does Claude Code activate greenskill-analyser for the right prompts?

Runs each prompt of tests/triggers/cases.json through headless Claude Code (`claude -p`) from the
repository root (where the project skill lives) and checks whether the first turn invokes the Skill
tool with `greenskill-analyser`. Only the first turn matters, so tools other than Skill/Read/Glob/Grep
are disallowed and turns are capped: nothing is modified.

    python tools/eval_triggers.py [--limit N] [--out tests/triggers/results.json]
"""
import argparse
import json
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def triggered(prompt: str, timeout: int = 240) -> tuple[bool, str]:
    claude = shutil.which("claude")
    cmd = [claude, "-p", prompt, "--output-format", "stream-json", "--verbose", "--max-turns", "2",
           "--allowedTools", "Skill,Read,Glob,Grep", "--disallowedTools", "Bash,Edit,Write,PowerShell,NotebookEdit,WebFetch,WebSearch,Agent"]
    try:
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, "timeout"
    for line in proc.stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") != "assistant":
            continue
        for block in ev.get("message", {}).get("content", []):
            if block.get("type") == "tool_use" and block.get("name") == "Skill":
                skill = str(block.get("input", {}).get("skill", ""))
                if "greenskill-analyser" in skill:
                    return True, skill
    return False, proc.stderr[-200:] if proc.returncode else "no skill call"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default=str(ROOT / "tests/triggers/results.json"))
    a = ap.parse_args()
    cases = json.loads((ROOT / "tests/triggers/cases.json").read_text(encoding="utf-8"))
    items = [(p, True) for p in cases["should_trigger"]] + [(p, False) for p in cases["should_not_trigger"]]
    if a.limit:
        items = items[: a.limit]
    t0 = time.time()
    with ThreadPoolExecutor(a.workers) as pool:
        results = list(pool.map(lambda it: (it[0], it[1], *triggered(it[0])), items))
    rows = [{"prompt": p, "expected": e, "triggered": t, "detail": d, "ok": t == e} for p, e, t, d in results]
    pos = [r for r in rows if r["expected"]]
    neg = [r for r in rows if not r["expected"]]
    summary = {"recall": sum(r["ok"] for r in pos) / max(len(pos), 1),
               "specificity": sum(r["ok"] for r in neg) / max(len(neg), 1),
               "total": len(rows), "correct": sum(r["ok"] for r in rows), "seconds": round(time.time() - t0)}
    Path(a.out).write_text(json.dumps({"summary": summary, "results": rows}, indent=2, ensure_ascii=False), encoding="utf-8")
    for r in rows:
        print(("OK  " if r["ok"] else "MISS") + f" expected={r['expected']!s:5} triggered={r['triggered']!s:5} | {r['prompt']}")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
