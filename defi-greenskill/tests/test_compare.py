import json

from conftest import measurement, run_script, write

CPU_BASE = [1.00, 1.02, 0.98, 1.01, 0.99, 1.00, 1.03, 0.97]


def decide(tmp_path, base, cand, *extra):
    b = write(tmp_path / "b.json", base)
    c = write(tmp_path / "c.json", cand)
    out = tmp_path / "d.json"
    run_script("compare.py", "--baseline", b, "--candidate", c, "--out", out, *extra)
    return json.loads(out.read_text(encoding="utf-8"))


def cpu(values, rss=None):
    m = {"cpu_total_s": ("s", "measured", values)}
    if rss:
        m["peak_rss_mb"] = ("MiB", "measured", rss)
    return m


def test_accepted(tmp_path):
    d = decide(tmp_path, measurement(metrics=cpu(CPU_BASE)), measurement(metrics=cpu([v * 0.5 for v in CPU_BASE])),
               "--tests-before", "pass", "--tests-after", "pass")
    assert d["verdict"] == "accepted"
    row = next(m for m in d["metrics"] if m["metric"] == "cpu_total_s")
    assert abs(row["rel_change"] + 0.5) < 1e-9 and row["direction"] == "better"


def test_rejected_on_test_failure(tmp_path):
    d = decide(tmp_path, measurement(metrics=cpu(CPU_BASE)), measurement(metrics=cpu([v * 0.5 for v in CPU_BASE])),
               "--tests-before", "pass", "--tests-after", "fail")
    assert d["verdict"] == "rejected"


def test_rejected_on_output_change(tmp_path):
    d = decide(tmp_path, measurement(metrics=cpu(CPU_BASE)),
               measurement(metrics=cpu([v * 0.5 for v in CPU_BASE]), stdout_hash="bbb"),
               "--tests-before", "pass", "--tests-after", "pass")
    assert d["verdict"] == "rejected" and d["checks"]["stdout_identical"] is False


def test_output_change_allowed_explicitly(tmp_path):
    d = decide(tmp_path, measurement(metrics=cpu(CPU_BASE)),
               measurement(metrics=cpu([v * 0.5 for v in CPU_BASE]), stdout_hash="bbb"),
               "--tests-before", "pass", "--tests-after", "pass", "--allow-output-change")
    assert d["verdict"] == "accepted"


def test_needs_review_on_memory_tradeoff(tmp_path):
    d = decide(tmp_path, measurement(metrics=cpu(CPU_BASE, rss=[100.0] * 8)),
               measurement(metrics=cpu([v * 0.5 for v in CPU_BASE], rss=[160.0] * 8)),
               "--tests-before", "pass", "--tests-after", "pass")
    assert d["verdict"] == "needs_review"
    assert d["regressions"][0]["metric"] == "peak_rss_mb"


def test_budget_override_accepts_tradeoff(tmp_path):
    d = decide(tmp_path, measurement(metrics=cpu(CPU_BASE, rss=[100.0] * 8)),
               measurement(metrics=cpu([v * 0.5 for v in CPU_BASE], rss=[160.0] * 8)),
               "--tests-before", "pass", "--tests-after", "pass", "--budget", "peak_rss_mb=1.0")
    assert d["verdict"] == "accepted"


def test_inconclusive_within_noise(tmp_path):
    noisy = [1.0, 1.3, 0.8, 1.2, 0.9, 1.1, 0.85, 1.25]
    d = decide(tmp_path, measurement(metrics=cpu(noisy)), measurement(metrics=cpu([v * 0.97 for v in reversed(noisy)])),
               "--tests-before", "pass", "--tests-after", "pass")
    assert d["verdict"] == "inconclusive"


def test_unverified_without_tests(tmp_path):
    d = decide(tmp_path, measurement(metrics=cpu(CPU_BASE)), measurement(metrics=cpu([v * 0.5 for v in CPU_BASE])))
    assert d["verdict"] == "unverified"


def test_unverified_when_target_missing(tmp_path):
    d = decide(tmp_path, measurement(metrics=cpu(CPU_BASE)), measurement(metrics=cpu(CPU_BASE)),
               "--target", "http_requests", "--tests-before", "pass", "--tests-after", "pass")
    assert d["verdict"] == "unverified"


def test_instrumented_counts_any_increase_is_regression(tmp_path):
    base = {"cpu_total_s": ("s", "measured", CPU_BASE), "sql_queries": ("count", "instrumented", [10.0] * 8)}
    cand = {"cpu_total_s": ("s", "measured", [v * 0.5 for v in CPU_BASE]), "sql_queries": ("count", "instrumented", [11.0] * 8)}
    d = decide(tmp_path, measurement(metrics=base), measurement(metrics=cand), "--tests-before", "pass", "--tests-after", "pass")
    assert d["verdict"] == "needs_review"


def test_zero_baseline(tmp_path):
    base = {"http_requests": ("count", "instrumented", [0.0] * 5)}
    d = decide(tmp_path, measurement(metrics=base), measurement(metrics=base), "--target", "http_requests",
               "--tests-before", "pass", "--tests-after", "pass")
    row = d["metrics"][0]
    assert row["rel_change"] is None and row["direction"] == "unchanged"
    assert d["verdict"] == "inconclusive"


def test_baseline_failures_are_reported(tmp_path):
    d = decide(tmp_path, measurement(metrics=cpu(CPU_BASE)), measurement(metrics=cpu([v * 0.5 for v in CPU_BASE])),
               "--tests-before", "fail", "--tests-after", "fail")
    assert d["verdict"] == "accepted"
    assert any("already failing" in r for r in d["reasons"])


def test_target_worse_is_rejected(tmp_path):
    d = decide(tmp_path, measurement(metrics=cpu(CPU_BASE)), measurement(metrics=cpu([v * 1.5 for v in CPU_BASE])),
               "--tests-before", "pass", "--tests-after", "pass")
    assert d["verdict"] == "rejected"


def test_ledger_keeps_every_attempt(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    for i, factor in enumerate((0.5, 1.5)):
        b = write(tmp_path / f"b{i}.json", measurement(metrics=cpu(CPU_BASE)))
        c = write(tmp_path / f"c{i}.json", measurement(metrics=cpu([v * factor for v in CPU_BASE])))
        run_script("compare.py", "--baseline", b, "--candidate", c, "--tests-before", "pass", "--tests-after", "pass",
                   "--ledger", ledger, "--out", tmp_path / f"d{i}.json")
    lines = [json.loads(x) for x in ledger.read_text(encoding="utf-8").splitlines()]
    assert [x["verdict"] for x in lines] == ["accepted", "rejected"]
