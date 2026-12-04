#!/usr/bin/env python3
"""GreenSkill scan: run the eco-design ast-grep rule packs and emit prioritised candidate findings.

Findings are HYPOTHESES produced by structural (AST) matching. Each one must be validated in context
(how often does this code run? is the collection large? is the call really remote?) before any change.

Examples
  python scan.py src/                       # Markdown summary on stdout
  python scan.py . --json --out .greenskill/findings.json
  python scan.py app/orders.py app/api.ts   # specific files
  python scan.py . --rules 'http|db'        # only rules whose id matches the regex
"""
from __future__ import annotations

import argparse
import hashlib
import re
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ inside the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import EXCLUDED_DIRS, SKILL_DIR, VERSION, dump_json, find_ast_grep  # noqa: E402

IMPACT = {"high": 3.0, "medium": 2.0, "low": 1.0}
CONFIDENCE = {"high": 1.0, "medium": 0.7, "low": 0.4}
SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2, "hint": 3}
TEST_PATH = re.compile(
    r"(^|/)(tests?|__tests__|__mocks__|test[-_]?utils|spec|specs|testing|e2e|cypress|fixtures?)(/|$)"
    r"|(^|/)test_[^/]*\.py$|(^|/)(tests|conftest)\.py$|_test\.(py|go)$|\.(test|spec)\.[cm]?[jt]sx?$|Tests?\.(cs|java|php)$|(^|/)[^/]*Tests?/",
    re.I)
GENERATED_GLOBS = ["*.min.js", "*-min.js", "*.min.mjs", "*.bundle.js", "*.umd.js", "*.designer.cs", "*.g.cs",
                   "*_pb2.py", "*.generated.*"]
# Third-party front-end libraries copied into the repo (not the team's code: report upstream instead).
VENDORED_GLOBS = ["**/wwwroot/lib/**", "**/wwwroot/lib_npm/**", "**/lib_npm/**", "**/third_party/**", "**/third-party/**",
                  "**/static/vendor/**", "**/public/vendor/**", "**/assets/vendor/**"]
# Code that runs once (schema/data migrations, seeders, demo-data generators): rarely worth optimising.
# Django/Rails/Laravel admin commands named like data loaders count too (a scheduled `cleanup` command does not).
ONE_SHOT_PATH = re.compile(r"(^|/)(migrations?|seeds?|seeders)(/|$)|(^|/)random_data\.py$|(^|/)[^/]*_seeder\.[a-z]+$"
                           r"|(^|/)management/commands/(load|seed|import|populate|bootstrap|init|create_demo|fixture)[^/]*\.py$",
                           re.I)


def run_ast_grep(sg: list[str], paths: list[str], rule_filter: str | None) -> tuple[list[dict], str]:
    cmd = [*sg, "scan", "-c", str(SKILL_DIR / "sgconfig.yml"), "--json=stream", "--include-metadata"]
    for d in sorted(EXCLUDED_DIRS):
        cmd += ["--globs", f"!**/{d}/**"]
    for g in GENERATED_GLOBS:
        cmd += ["--globs", f"!{g}"]
    for g in VENDORED_GLOBS:
        cmd += ["--globs", f"!{g}"]
    if rule_filter:
        cmd += ["--filter", rule_filter]
    cmd += paths
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    matches = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                matches.append(json.loads(line))
            except ValueError:
                pass
    return matches, proc.stderr.strip()


def to_finding(m: dict) -> dict:
    meta = m.get("metadata") or {}
    impact = meta.get("impact", "medium")
    confidence = meta.get("confidence", "medium")
    start, end = m["range"]["start"], m["range"]["end"]
    file = Path(m["file"]).as_posix()
    rid = m.get("ruleId", "?")
    key = f"{rid}|{file}|{start['line']}|{start['column']}"
    lines = (m.get("lines") or m.get("text") or "").strip()
    return {
        "id": "GS-" + hashlib.sha1(key.encode()).hexdigest()[:8],
        "rule_id": rid,
        "file": file,
        "start": {"line": start["line"] + 1, "column": start["column"] + 1},
        "end": {"line": end["line"] + 1, "column": end["column"] + 1},
        "language": m.get("language"),
        "category": meta.get("category", "unknown").split(","),
        "severity": m.get("severity", "info"),
        "impact": impact,
        "confidence": confidence,
        "priority": round(IMPACT.get(impact, 2) * CONFIDENCE.get(confidence, 0.7), 2),
        "message": m.get("message", ""),
        "fix_guidance": (m.get("note") or "").strip(),
        "reference": None,  # filled from the rule's url below
        "concept": meta.get("concept"),
        "code": lines[:400],
        "detection": "ast-grep structural rule",
        "status": "detected",
        "in_test_code": bool(TEST_PATH.search(file)),
        "in_one_shot_code": bool(ONE_SHOT_PATH.search(file)),
    }


def rule_urls() -> dict:
    """Map rule id -> reference anchor, read from the rule YAML (ast-grep JSON output omits `url`)."""
    urls = {}
    for p in (SKILL_DIR / "rules").rglob("*.yml"):
        rid = url = None
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.startswith("id:"):
                rid = line.split(":", 1)[1].strip()
            elif line.startswith("url:"):
                url = line.split(":", 1)[1].strip()
        if rid and url:
            urls[rid] = url
    return urls


def markdown(findings: list[dict], summary: dict) -> str:
    out = [f"# GreenSkill scan - {summary['total']} candidate finding(s)", ""]
    if summary.get("error"):
        out += [f"**Scanner error:** {summary['error']}", ""]
    if not findings:
        out += ["No rule matched. This does NOT mean the code is efficient: continue with semantic review "
                "(cross-file N+1, algorithmic complexity, caching, payload sizes).", ""]
        return "\n".join(out)
    out += ["By category: " + ", ".join(f"{k} {v}" for k, v in summary["by_category"].items()), "",
            "| # | Priority | Rule | Location | Message |", "|---|---:|---|---|---|"]
    for i, f in enumerate(findings, 1):
        out.append(f"| {i} | {f['priority']} | `{f['rule_id']}` | `{f['file']}:{f['start']['line']}` | {f['message']} |")
    out += ["", "Priority = impact weight x rule confidence (heuristic, NOT a measurement). "
            "Validate each candidate in context; runtime evidence overrides this ranking.", ""]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", default=["."], help="files or directories to scan (default .)")
    ap.add_argument("--rules", help="regex: only run rules whose id matches")
    ap.add_argument("--min-severity", choices=["hint", "info", "warning", "error"], default="info")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of Markdown")
    ap.add_argument("--out", help="write output to this file")
    ap.add_argument("--include-tests", action="store_true",
                    help="keep findings located in test code (excluded by default: tests loop on purpose)")
    ap.add_argument("--include-one-shot", action="store_true",
                    help="also report findings in migrations/seeders (code that runs once; skipped and counted by default)")
    ap.add_argument("--limit", type=int, default=0, help="keep only the N highest-priority findings")
    a = ap.parse_args(argv)

    for p in a.paths:
        if not Path(p).exists():
            ap.error(f"path does not exist: {p}")
    sg = find_ast_grep()
    summary: dict = {"schema": "greenskill.findings/1", "tool": f"greenskill scan.py {VERSION}",
                     "paths": [str(Path(p).resolve()) for p in a.paths]}
    findings: list[dict] = []
    if sg is None:
        summary["error"] = ("ast-grep not found. Install it (npm i -g @ast-grep/cli | pip install ast-grep-cli | "
                            "cargo install ast-grep) or set GREENSKILL_AST_GREP. Falling back to semantic review only.")
    else:
        matches, stderr = run_ast_grep(sg, a.paths, a.rules)
        if stderr and not matches and "error" in stderr.lower():
            summary["error"] = stderr[-1000:]
        urls = rule_urls()
        limit = SEVERITY_ORDER[a.min_severity]
        for m in matches:
            f = to_finding(m)
            if SEVERITY_ORDER.get(f["severity"], 3) > limit:
                continue
            f["reference"] = urls.get(f["rule_id"])
            if f["in_test_code"] and not a.include_tests:
                summary["skipped_test_findings"] = summary.get("skipped_test_findings", 0) + 1
                continue
            if f["in_one_shot_code"] and not a.include_one_shot:
                summary["skipped_one_shot_findings"] = summary.get("skipped_one_shot_findings", 0) + 1
                continue
            findings.append(f)
        summary["scanner"] = " ".join(Path(x).name if i == 0 else x for i, x in enumerate(sg))
    findings.sort(key=lambda f: (-f["priority"], SEVERITY_ORDER.get(f["severity"], 3), f["file"], f["start"]["line"]))
    if a.limit:
        findings = findings[: a.limit]
    summary["total"] = len(findings)
    summary["by_category"] = dict(Counter(c for f in findings for c in f["category"]).most_common())
    summary["by_rule"] = dict(Counter(f["rule_id"] for f in findings).most_common())
    summary["files_with_findings"] = len({f["file"] for f in findings})
    summary["caveat"] = ("Static matches are hypotheses. A loop of 3 items is not a hotspot; a repeated query may be "
                         "required for correctness. Validate in context and measure before claiming a gain.")
    result = {**summary, "findings": findings}
    if a.json:
        dump_json(result, a.out)
    else:
        text = markdown(findings, summary)
        if a.out:
            Path(a.out).parent.mkdir(parents=True, exist_ok=True)
            Path(a.out).write_text(text, encoding="utf-8")
        else:
            sys.stdout.reconfigure(encoding="utf-8") if hasattr(sys.stdout, "reconfigure") else None
            print(text)
    return 1 if summary.get("error") and sg is None else 0


if __name__ == "__main__":
    sys.exit(main())
