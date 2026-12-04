#!/usr/bin/env python3
"""GreenSkill compare: multi-resource acceptance gate for one optimisation attempt.

Compares a baseline and a candidate measurement (from measure.py) and decides:

  accepted      functional checks pass, the target resource improves beyond noise and the minimum
                effect, and no other resource regresses beyond its budget
  rejected      functional check failed (tests, exit code, changed stdout) or a hard budget is broken
  needs_review  target improves but another resource regresses significantly (a trade-off a human
                must accept, e.g. less CPU for more memory)
  inconclusive  difference is within measurement noise or below the minimum effect
  unverified    tests were not run / data missing, so nothing can be claimed

Noise handling: a change counts only if the bootstrap 95% confidence interval of the ratio of
medians (candidate/baseline, 2000 seeded resamples) excludes 1.0 AND the median change reaches the
minimum effect. Metrics that are identical across runs (e.g. request counts) need no statistics.

Example
  python compare.py --baseline .greenskill/baseline.json --candidate .greenskill/candidate.json \\
      --target cpu_total_s --tests-before pass --tests-after pass --finding "gs-py-list-membership-in-loop@app.py:42" \\
      --out .greenskill/attempt-1.json --ledger .greenskill/ledger.jsonl
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ inside the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import VERSION, dump_json, load_json  # noqa: E402

# Default budgets: maximum tolerated significant regression of a secondary metric, as a fraction.
# These are conventions, not scientific constants - override with --budget metric=fraction.
DEFAULT_BUDGETS = {
    "cpu_total_s": 0.05, "cpu_user_s": 0.10, "cpu_system_s": 0.25, "wall_time_s": 0.10,
    "peak_rss_mb": 0.10, "peak_tree_commit_mb": 0.10,
    "io_read_ops": 0.10, "io_write_ops": 0.10, "io_read_mb": 0.10, "io_write_mb": 0.10,
    "energy_pkg_j": 0.05,
}
CUSTOM_DEFAULT_BUDGET = 0.0  # instrumented counts (requests, queries...) must not increase at all
# Absolute changes below these floors are treated as noise whatever the relative change
# (e.g. 3 KiB -> 4 KiB of pipe reads is +33% but meaningless). Windows CPU accounting ticks at ~15.6 ms.
ABS_FLOOR = {
    "wall_time_s": 0.005, "cpu_total_s": 0.016, "cpu_user_s": 0.016, "cpu_system_s": 0.016,
    "peak_rss_mb": 1.0, "peak_tree_commit_mb": 1.0, "io_read_mb": 1.0, "io_write_mb": 1.0,
    "io_read_ops": 50, "io_write_ops": 50, "energy_pkg_j": 0.5,
}
# Metrics too correlated/derived to judge separately (cpu_total covers user+system).
SECONDARY_SKIP = {"cpu_user_s", "cpu_system_s"}


def bootstrap_ratio_ci(base: list[float], cand: list[float], iters: int = 2000, seed: int = 42) -> tuple[float, float]:
    rnd = random.Random(seed)
    ratios = []
    for _ in range(iters):
        b = statistics.median(rnd.choices(base, k=len(base)))
        c = statistics.median(rnd.choices(cand, k=len(cand)))
        if b > 0:
            ratios.append(c / b)
    if not ratios:
        return (float("nan"), float("nan"))
    ratios.sort()
    return ratios[int(0.025 * len(ratios))], ratios[int(0.975 * len(ratios)) - 1]


def compare_metric(name: str, b: dict, c: dict, min_effect: float) -> dict:
    bv, cv = b["values"], c["values"]
    bm, cm = statistics.median(bv), statistics.median(cv)
    out = {
        "metric": name, "unit": b.get("unit"), "provenance": b.get("provenance"), "method": b.get("method"),
        "baseline": {"median": bm, "min": min(bv), "max": max(bv), "n": len(bv)},
        "candidate": {"median": cm, "min": min(cv), "max": max(cv), "n": len(cv)},
        "abs_change": cm - bm,
    }
    if bm == 0:
        out["rel_change"] = None if cm == 0 else float("inf")
        out["direction"] = "unchanged" if cm == 0 else "worse"
        out["significant"] = cm != 0 and min(cv) > max(bv)
        out["ci95_ratio"] = None
        return out
    rel = (cm - bm) / bm
    out["rel_change"] = rel
    floor = ABS_FLOOR.get(name, 0)
    if abs(cm - bm) < floor:
        out["ci95_ratio"] = None
        out["significant"] = False
        out["direction"] = "within_noise"
        out["note"] = f"absolute change {cm - bm:+.4g} {b.get('unit') or ''} is below the noise floor ({floor})"
        return out
    if len(set(bv)) == 1 and len(set(cv)) == 1:  # deterministic counts: no noise model needed
        out["ci95_ratio"] = [cm / bm, cm / bm]
        # instrumented counts (requests, queries) are exact: any change is real. OS counters still
        # need to reach the minimum effect to matter.
        out["significant"] = cm != bm and (b.get("provenance") == "instrumented" or abs(rel) >= min_effect)
    elif len(bv) < 3 or len(cv) < 3:
        out["ci95_ratio"] = None
        out["significant"] = False
        out["note"] = "fewer than 3 runs per side: cannot separate the change from noise"
    else:
        lo, hi = bootstrap_ratio_ci(bv, cv)
        out["ci95_ratio"] = [lo, hi]
        out["significant"] = (hi < 1.0 or lo > 1.0) and abs(rel) >= min_effect
    out["direction"] = "better" if out["significant"] and rel < 0 else "worse" if out["significant"] and rel > 0 else "within_noise"
    return out


def decide(base: dict, cand: dict, target: list[str], min_effect: float, budgets: dict, tests_before: str,
           tests_after: str, require_same_output: bool) -> dict:
    reasons: list[str] = []
    checks = {}
    # ---- functional gates
    checks["tests_before"] = tests_before
    checks["tests_after"] = tests_after
    checks["exit_codes"] = {"baseline": base.get("exit_codes"), "candidate": cand.get("exit_codes")}
    b_hash, c_hash = base.get("stdout", {}).get("sha256", []), cand.get("stdout", {}).get("sha256", [])
    same_output = bool(b_hash) and b_hash == c_hash and len(b_hash) == 1
    checks["stdout_identical"] = same_output if (len(b_hash) == 1 and len(c_hash) == 1) else None
    functional_fail = False
    if tests_after == "fail" and tests_before != "fail":
        functional_fail = True
        reasons.append("tests pass on the baseline but FAIL on the candidate (functional regression)")
    if cand.get("exit_codes") != base.get("exit_codes"):
        functional_fail = True
        reasons.append(f"exit codes changed: {base.get('exit_codes')} -> {cand.get('exit_codes')}")
    if require_same_output and checks["stdout_identical"] is False:
        functional_fail = True
        reasons.append("workload stdout differs between baseline and candidate (behaviour changed)")
    if require_same_output and checks["stdout_identical"] is None:
        reasons.append("stdout is not deterministic across runs, so output equality could not be checked")
    if base.get("command") != cand.get("command"):
        reasons.append(f"WARNING: different workload commands ({base.get('command')} vs {cand.get('command')}): comparison may be invalid")

    # ---- resource gates
    bm, cm = base.get("metrics", {}), cand.get("metrics", {})
    rows = [compare_metric(n, bm[n], cm[n], min_effect) for n in bm if n in cm]
    by_name = {r["metric"]: r for r in rows}
    missing_targets = [t for t in target if t not in by_name]
    target_rows = [by_name[t] for t in target if t in by_name]
    improved = [r for r in target_rows if r["direction"] == "better"]
    target_worse = [r for r in target_rows if r["direction"] == "worse"]
    regressions = []
    for r in rows:
        if r["metric"] in target or r["metric"] in SECONDARY_SKIP or r["direction"] != "worse":
            continue
        budget = budgets.get(r["metric"], CUSTOM_DEFAULT_BUDGET if r.get("provenance") == "instrumented" else 0.10)
        rel = r["rel_change"] if r["rel_change"] is not None else float("inf")
        if rel > budget:
            regressions.append({**r, "budget": budget})

    # ---- verdict
    if functional_fail:
        verdict = "rejected"
    elif missing_targets:
        verdict = "unverified"
        reasons.append(f"target metric(s) not measured: {missing_targets}")
    elif target_worse:
        verdict = "rejected"
        reasons.append("target resource got WORSE: " + ", ".join(f"{r['metric']} {r['rel_change']:+.1%}" for r in target_worse))
    elif not improved:
        verdict = "inconclusive"
        reasons.append("no target metric improved beyond noise and the minimum effect "
                       f"({min_effect:.0%}); a neutral change should be reverted")
    elif regressions:
        verdict = "needs_review"
        reasons.append("trade-off: " + ", ".join(f"{r['metric']} {r['rel_change']:+.1%} (budget {r['budget']:+.0%})" for r in regressions))
    elif tests_after in ("not_run", "none") or tests_before in ("not_run", "none"):
        verdict = "unverified"
        reasons.append("resources improved but functional tests were not run: correctness is not verified")
    else:
        verdict = "accepted"
        reasons.append("target improved: " + ", ".join(f"{r['metric']} {r['rel_change']:+.1%}" for r in improved))
        if checks["stdout_identical"]:
            reasons.append("workload output identical (SHA-256 of stdout)")
    if tests_before == "fail":
        reasons.append("NOTE: tests were already failing on the baseline; correctness evidence is partial")
    return {"verdict": verdict, "reasons": reasons, "checks": checks, "target": target,
            "metrics": rows, "regressions": regressions}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--baseline", required=True, help="measurement JSON before the change")
    ap.add_argument("--candidate", required=True, help="measurement JSON after the change")
    ap.add_argument("--target", action="append", default=[],
                    help="metric the change is meant to reduce (repeatable; default cpu_total_s)")
    ap.add_argument("--min-effect", type=float, default=0.05, help="minimum relative improvement to count (default 0.05 = 5%%)")
    ap.add_argument("--budget", action="append", default=[], metavar="METRIC=FRACTION",
                    help="max tolerated regression for a secondary metric, e.g. peak_rss_mb=0.25")
    ap.add_argument("--tests-before", choices=["pass", "fail", "not_run"], default="not_run")
    ap.add_argument("--tests-after", choices=["pass", "fail", "not_run"], default="not_run")
    ap.add_argument("--allow-output-change", action="store_true", help="do not require identical workload stdout")
    ap.add_argument("--finding", help="finding id / description this attempt addresses")
    ap.add_argument("--change", help="one-line description of the code change")
    ap.add_argument("--out", help="write the decision JSON here (default stdout)")
    ap.add_argument("--ledger", help="append a summary line to this JSONL ledger (keeps rejected attempts too)")
    a = ap.parse_args(argv)

    budgets = dict(DEFAULT_BUDGETS)
    for kv in a.budget:
        k, _, v = kv.partition("=")
        budgets[k] = float(v)
    base, cand = load_json(a.baseline), load_json(a.candidate)
    for name, m in (("baseline", base), ("candidate", cand)):
        if m.get("error"):
            print(f"compare: {name} measurement failed: {m['error']}", file=sys.stderr)
            return 2
    target = a.target or ["cpu_total_s"]
    known = sorted(set(base.get("metrics", {})) | set(cand.get("metrics", {})))
    for t in target:
        if t not in known:
            print(f"compare: WARNING target '{t}' was not measured. Available metrics: {', '.join(known)}", file=sys.stderr)
    res = decide(base, cand, target, a.min_effect, budgets, a.tests_before, a.tests_after, not a.allow_output_change)
    result = {
        "schema": "greenskill.decision/1", "tool": f"greenskill compare.py {VERSION}",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "finding": a.finding, "change": a.change,
        "baseline_file": a.baseline, "candidate_file": a.candidate,
        "workload": base.get("command"), "runs": {"baseline": base.get("runs"), "candidate": cand.get("runs")},
        "environment": base.get("environment"),
        "min_effect": a.min_effect, "budgets": budgets,
        **res,
        "unavailable": {**base.get("unavailable", {})},
    }
    dump_json(result, a.out)
    if a.ledger:
        Path(a.ledger).parent.mkdir(parents=True, exist_ok=True)
        with open(a.ledger, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"timestamp": result["timestamp"], "finding": a.finding, "change": a.change,
                                 "verdict": res["verdict"], "reasons": res["reasons"], "decision_file": a.out}) + "\n")
    print(f"verdict: {res['verdict'].upper()} - " + "; ".join(res["reasons"]), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
