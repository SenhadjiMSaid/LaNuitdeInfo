#!/usr/bin/env python3
"""Re-run every GreenSkill demo from scratch: tests on both variants, measurements, decision, report.

    python examples/reproduce.py [--runs 10] [--only js-network]

Demos whose runtime is missing (node, dotnet) are reported as SKIPPED, never faked.
Results go to examples/<demo>/.greenskill/ and examples/<demo>/REPORT.md.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / ".claude" / "skills" / "greenskill-analyser" / "scripts"
PY = sys.executable


def dotnet() -> str | None:
    exe = shutil.which("dotnet")
    local = Path(os.environ.get("LOCALAPPDATA", "~")).expanduser() / "greenskill-dotnet" / "sdk" / ("dotnet.exe" if os.name == "nt" else "dotnet")
    for cand in (exe, str(local) if local.exists() else None):
        if cand and subprocess.run([cand, "--list-sdks"], capture_output=True, text=True).stdout.strip():
            return cand
    return None


DN = dotnet()
NODE = shutil.which("node")

# name: (runtime available, build cmd, test cmd per variant, workload, [(attempt, before, after, target, finding, change)], scan path)
DEMOS = {
    "python-lookup": (True, None, [PY, "-m", "unittest", "-q", "test_orders"], [PY, "bench.py"],
                      [(1, "before", "after", "cpu_total_s", "gs-py-list-membership-in-loop + gs-py-string-concat-in-loop @ orders.py:17",
                        "list -> set for active ids; parts list + join")], "before"),
    "python-sqlite-n-plus-one": (True, None, [PY, "-m", "unittest", "-q", "test_report"], [PY, "bench.py"],
                                 [(1, "before", "after", "sql_queries", "gs-py-db-query-in-loop @ report.py:6",
                                   "N+1 lookups -> one JOIN filtered in SQL")], "before"),
    "js-network": (NODE is not None, None, [NODE or "node", "--test"], [NODE or "node", "bench.js"],
                   [(1, "before", "after", "http_requests", "gs-js-http-in-loop @ cart.js:7",
                     "dedupe product ids + one batch request /products?ids=")], "before"),
    "csharp-challenge": (DN is not None, [DN or "dotnet", "build", "-c", "Release", "-nologo", "-v", "q"],
                         [DN or "dotnet", "bin/Release/net8.0/GreenDemo.dll", "selftest"], None,
                         [(1, "before", "after", "cpu_total_s", "gs-cs-string-concat-in-loop @ Before.cs:13",
                           "string += in foreach -> pre-sized StringBuilder", "csv"),
                          (2, "before", "after", "http_requests", "gs-cs-http-in-loop + gs-cs-httpclient-per-call @ Before.cs:24",
                           "dedupe ids + one batch call through a shared HttpClient", "http")], "Before.cs"),
    "rejected-optimisation": (True, None, [PY, "-m", "unittest", "-q", "test_tags"], [PY, "bench.py"],
                              [(1, "before", "candidate_bad", "cpu_total_s", "gs-py-list-membership-in-loop @ tags.py:5 (attempt 1)", "list(set(tags))"),
                               (2, "before", "after", "cpu_total_s", "gs-py-list-membership-in-loop @ tags.py:5 (attempt 2)", "list(dict.fromkeys(tags))")],
                              "before"),
    "tradeoff-memory": (True, None, [PY, "-m", "unittest", "-q", "test_primes"], [PY, "bench.py"],
                        [(1, "before", "after", "cpu_total_s", "semantic review: trial division in hot loop", "sieve + prefix sums")], None),
}


def run(cmd, cwd, env=None, check=True):
    env = {**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1", "PYTHONHASHSEED": "0", **(env or {})}
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and p.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, cmd))} failed:\n{p.stdout[-2000:]}\n{p.stderr[-2000:]}")
    return p


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--only")
    a = ap.parse_args()
    summary = []
    for name, (available, build, test, workload, attempts, scan_path) in DEMOS.items():
        if a.only and name != a.only:
            continue
        d = HERE / name
        if not available:
            summary.append((name, "SKIPPED (runtime not installed)"))
            continue
        gs = d / ".greenskill"
        gs.mkdir(exist_ok=True)
        if build:
            run(build, d)
        decisions = []
        for att in attempts:
            n, before, after, target, finding, change, *mode = att
            tests = {}
            for v in (before, after):
                tests[v] = "pass" if run(test, d, {"VARIANT": v}, check=False).returncode == 0 else "fail"
            wl = workload or [DN, "bin/Release/net8.0/GreenDemo.dll", mode[0]]
            for v, label in ((before, f"baseline-{n}"), (after, f"candidate-{n}")):
                run([PY, SCRIPTS / "measure.py", "--label", label, "--runs", str(a.runs), "--warmup", "1",
                     "--env", f"VARIANT={v}", "--env", "PYTHONHASHSEED=0", "--out", gs / f"{label}.json", "--", *wl], d)
            out = gs / f"attempt-{n}.json"
            run([PY, SCRIPTS / "compare.py", "--baseline", gs / f"baseline-{n}.json", "--candidate", gs / f"candidate-{n}.json",
                 "--target", target, "--tests-before", tests[before], "--tests-after", tests[after],
                 "--finding", finding, "--change", change, "--out", out], d)
            verdict = json.loads(out.read_text(encoding="utf-8"))["verdict"]
            summary.append((f"{name} #{n}", f"{verdict.upper()} (tests {before}={tests[before]}, {after}={tests[after]})"))
            decisions += ["--decision", out]
        rep = [PY, SCRIPTS / "report.py", *decisions, "--out-md", d / "REPORT.md", "--out-json", gs / "report.json"]
        if scan_path:
            run([PY, SCRIPTS / "scan.py", scan_path, "--json", "--out", gs / "findings.json"], d)
            rep += ["--findings", gs / "findings.json"]
        run(rep, d)
    print("\nDemo results")
    for k, v in summary:
        print(f"  {k:32} {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
