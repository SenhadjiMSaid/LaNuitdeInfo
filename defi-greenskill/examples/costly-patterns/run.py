#!/usr/bin/env python3
"""Measure the 'costly patterns' found by web research, with GreenSkill's own pipeline.

For each case: characterisation test (the BEFORE output at several small sizes is the spec, the AFTER
variant must reproduce it) -> measure.py baseline/candidate -> compare.py verdict -> RESULTS.md.

    python examples/costly-patterns/run.py [--runs 5] [--only spread]

Needs node (+ `npm i` here), python with pandas/numpy, php and dotnet; missing runtimes are SKIPPED.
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
SCRIPTS = HERE.parents[1] / ".claude" / "skills" / "greenskill-analyser" / "scripts"
PY = sys.executable
LOCAL = Path(os.environ.get("LOCALAPPDATA", "~")).expanduser()


def which(name: str, local: Path | None = None) -> str | None:
    if local and local.exists():
        return str(local)
    return shutil.which(name)


NODE = which("node")
PHP = which("php", LOCAL / "greenskill-php" / "php" / "php.exe")
DOTNET = which("dotnet", LOCAL / "greenskill-dotnet" / "sdk" / "dotnet.exe")
COSTLY = str(HERE / "cs" / "bin" / "Release" / "net8.0" / "Costly.dll")

# case: (rule, runtime ok, command, target metrics, small sizes for the characterisation test, description)
CASES = {
    "spread": ("gs-js-accumulating-spread", NODE, [NODE, "spread.js"], ["cpu_total_s"], ["50", "300", "1000"],
               "JS reduce with {...acc} / [...acc] (6,000 products) -> mutate the reduce-owned accumulator / map"),
    "effect": ("gs-js-effect-without-deps", NODE, [NODE, "effect.js"], ["http_requests"], ["5", "40"],
               "React useEffect without deps, card re-rendered 300x while typing -> deps [id] + stale-response guard"),
    "redos-js": ("gs-js-redos-nested-quantifier", NODE, [NODE, "redos.js"], ["cpu_total_s"], ["3", "10", "16"],
                 "JS /^(\\w+\\s?)*$/ on one crafted 29-char input -> equivalent unambiguous regex"),
    "pandas": ("gs-py-array-grow-in-loop", PY, [PY, "pandas_grow.py"], ["cpu_total_s"], ["1", "20", "200"],
               "pd.concat + np.append per row (3,000 rows) -> build the DataFrame/array once"),
    "redos-py": ("gs-py-redos-nested-quantifier", PY, [PY, "redos.py"], ["cpu_total_s"], ["3", "10", "16"],
                 "Python re r'^(\\w+\\s?)*$' on one crafted 25-char input -> equivalent unambiguous regex"),
    "merge": ("gs-php-array-merge-in-loop", PHP, [PHP or "php", "merge.php"], ["cpu_total_s"], ["1", "10", "100"],
              "PHP array_merge($all, $page) per page (2,000 pages) -> collect then array_merge(...$chunks)"),
    "cs-linear": ("gs-cs-linear-search-in-loop", DOTNET, [DOTNET or "dotnet", COSTLY, "linear"], ["cpu_total_s"], ["0"],
                  "C# blockedCustomers.Any(c => c.Id == id) per order (40,000 x 4,000) -> HashSet built once"),
    "cs-redos": ("gs-cs-redos-nested-quantifier", DOTNET, [DOTNET or "dotnet", COSTLY, "redos"], ["cpu_total_s"], ["3", "10", "16"],
                 "C# new Regex(@\"^(\\w+\\s?)*$\") on one crafted 27-char input -> equivalent unambiguous regex"),
}


def run(cmd, env=None, check=True):
    env = {**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1", **(env or {})}
    p = subprocess.run([str(c) for c in cmd], cwd=HERE, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and p.returncode != 0:
        raise RuntimeError(f"{cmd} failed:\n{p.stdout[-1500:]}\n{p.stderr[-1500:]}")
    return p


def characterise(cmd, sizes) -> tuple[str, str]:
    """BEFORE output at small sizes is the spec; returns (tests_before, tests_after)."""
    ok_after = True
    for n in sizes:
        b = run(cmd, {"VARIANT": "before", "N": n}, check=False)
        a = run(cmd, {"VARIANT": "after", "N": n}, check=False)
        if b.returncode != 0:
            return "fail", "not_run"
        ok_after &= a.returncode == 0 and a.stdout == b.stdout
    return "pass", "pass" if ok_after else "fail"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--only")
    a = ap.parse_args()
    gs = HERE / ".greenskill"
    gs.mkdir(exist_ok=True)
    if DOTNET:
        run([DOTNET, "build", str(HERE / "cs"), "-c", "Release", "-nologo", "-v", "q"])
    rows = []
    for case, (rule, rt, cmd, target, sizes, desc) in CASES.items():
        if a.only and case != a.only:
            continue
        if not rt:
            rows.append((case, rule, desc, None, "SKIPPED (runtime missing)"))
            continue
        tb, ta = characterise(cmd, sizes)
        for v, label in (("before", f"{case}-baseline"), ("after", f"{case}-candidate")):
            run([PY, SCRIPTS / "measure.py", "--label", label, "--runs", str(a.runs), "--warmup", "1",
                 "--env", f"VARIANT={v}", "--out", gs / f"{label}.json", "--", *cmd])
        out = gs / f"{case}-decision.json"
        t_args = [x for t in target for x in ("--target", t)]
        run([PY, SCRIPTS / "compare.py", "--baseline", gs / f"{case}-baseline.json", "--candidate", gs / f"{case}-candidate.json",
             *t_args, "--tests-before", tb, "--tests-after", ta, "--finding", f"{rule} ({case})", "--change", desc, "--out", out])
        d = json.loads(out.read_text(encoding="utf-8"))
        rows.append((case, rule, desc, d, d["verdict"].upper()))
        print(f"{case:10} {d['verdict']}", flush=True)

    def fmt(m):
        v, u = m, m["unit"]
        f = (lambda x: f"{x * 1000:.0f} ms" if x < 1 else f"{x:.2f} s") if u == "s" else \
            (lambda x: f"{x:.1f} MiB") if u == "MiB" else (lambda x: f"{x:,.0f}")
        return f"{f(v['baseline']['median'])} → {f(v['candidate']['median'])} ({v['rel_change']:+.1%})"

    lines = ["# Costly patterns from web research — measured", "",
             f"Each case: characterisation test (before output at small sizes = spec) + `measure.py` ({a.runs} runs + 1 warm-up per side) + `compare.py`.", "",
             "| Case | Rule | Change | Target | CPU total | Peak memory | Verdict |", "|---|---|---|---|---|---|---|"]
    for case, rule, desc, d, verdict in rows:
        if not d:
            lines.append(f"| {case} | `{rule}` | {desc} | | | | {verdict} |")
            continue
        ms = {m["metric"]: m for m in d["metrics"]}
        tgt = "; ".join(f"{t}: {fmt(ms[t])}" for t in d["target"] if t in ms)
        lines.append(f"| {case} | `{rule}` | {desc} | {tgt} | {fmt(ms['cpu_total_s'])} | "
                     f"{fmt(ms['peak_rss_mb']) if 'peak_rss_mb' in ms else 'n/a'} | **{verdict}** |")
    (HERE / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print((HERE / "RESULTS.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
