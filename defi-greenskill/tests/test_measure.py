import json
import sys

from conftest import run_script


def workload(tmp_path, body):
    p = tmp_path / "w.py"
    p.write_text(body, encoding="utf-8")
    return p


def test_success_records_metrics_and_runs(tmp_path):
    w = workload(tmp_path, "s=sum(range(200000))\nprint('ok', s)\n")
    out = tmp_path / "m.json"
    run_script("measure.py", "--runs", 3, "--warmup", 0, "--out", out, "--", sys.executable, w)
    d = json.loads(out.read_text(encoding="utf-8"))
    assert d["runs"] == 3 and d["exit_codes"] == [0]
    for m in ("wall_time_s", "cpu_total_s", "peak_rss_mb"):
        assert len(d["metrics"][m]["values"]) == 3
        assert d["metrics"][m]["provenance"] == "measured"
    assert d["stdout"]["deterministic"] is True
    assert "energy_pkg_j" in d["unavailable"] or "energy_pkg_j" in d["metrics"]


def test_failure_exit_code_aborts(tmp_path):
    w = workload(tmp_path, "import sys; sys.exit(3)\n")
    out = tmp_path / "m.json"
    proc = run_script("measure.py", "--runs", 2, "--warmup", 0, "--out", out, "--", sys.executable, w, check=False)
    assert proc.returncode == 2
    assert "exited with code 3" in json.loads(out.read_text(encoding="utf-8"))["error"]


def test_allow_failure_records_exit_code(tmp_path):
    w = workload(tmp_path, "import sys; sys.exit(3)\n")
    out = tmp_path / "m.json"
    run_script("measure.py", "--runs", 2, "--warmup", 0, "--allow-failure", "--out", out, "--", sys.executable, w)
    assert json.loads(out.read_text(encoding="utf-8"))["exit_codes"] == [3]


def test_timeout_kills_the_workload(tmp_path):
    w = workload(tmp_path, "import time; time.sleep(30)\n")
    out = tmp_path / "m.json"
    proc = run_script("measure.py", "--runs", 1, "--warmup", 0, "--timeout", 1, "--out", out, "--", sys.executable, w, check=False)
    assert proc.returncode == 2
    assert "timed out" in json.loads(out.read_text(encoding="utf-8"))["error"]


def test_custom_instrumented_metrics(tmp_path):
    w = workload(tmp_path, "import json, os\njson.dump({'http_requests': 42, 'label': 'x'}, open(os.environ['GREENSKILL_METRICS_FILE'], 'w'))\n")
    out = tmp_path / "m.json"
    run_script("measure.py", "--runs", 2, "--warmup", 0, "--out", out, "--", sys.executable, w)
    m = json.loads(out.read_text(encoding="utf-8"))["metrics"]["http_requests"]
    assert m["values"] == [42.0, 42.0] and m["provenance"] == "instrumented"


def test_nondeterministic_output_is_flagged(tmp_path):
    w = workload(tmp_path, "import time; print(time.perf_counter_ns())\n")
    out = tmp_path / "m.json"
    run_script("measure.py", "--runs", 3, "--warmup", 0, "--out", out, "--", sys.executable, w)
    assert json.loads(out.read_text(encoding="utf-8"))["stdout"]["deterministic"] is False


def test_child_process_cpu_is_counted(tmp_path):
    child = workload(tmp_path, "s=0\nfor i in range(3_000_000): s+=i\n")
    parent = tmp_path / "parent.py"
    parent.write_text(f"import subprocess, sys\nsubprocess.run([sys.executable, r'{child}'], check=True)\n", encoding="utf-8")
    out = tmp_path / "m.json"
    run_script("measure.py", "--runs", 2, "--warmup", 0, "--out", out, "--", sys.executable, parent)
    cpu = json.loads(out.read_text(encoding="utf-8"))["metrics"]["cpu_total_s"]["values"]
    assert min(cpu) > 0.05, f"child CPU not accounted: {cpu}"


def test_invalid_configuration(tmp_path):
    proc = run_script("measure.py", "--runs", 0, "--", sys.executable, "-c", "pass", check=False)
    assert proc.returncode != 0
    proc = run_script("measure.py", check=False)
    assert proc.returncode != 0
