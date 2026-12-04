import json

from conftest import measurement, run_script, write


def test_snapshot_restores_only_its_own_files(tmp_path):
    (tmp_path / "a.py").write_text("original a")
    (tmp_path / "user_wip.py").write_text("developer's uncommitted work")
    run_script("snapshot.py", "save", "--attempt", "1", "a.py", "new.py", "--root", tmp_path)
    (tmp_path / "a.py").write_text("optimised a")
    (tmp_path / "new.py").write_text("helper created by the attempt")
    (tmp_path / "user_wip.py").write_text("developer kept working")
    run_script("snapshot.py", "applied", "--attempt", "1", "--root", tmp_path)
    run_script("snapshot.py", "restore", "--attempt", "1", "--root", tmp_path)
    assert (tmp_path / "a.py").read_text() == "original a"
    assert not (tmp_path / "new.py").exists()
    assert (tmp_path / "user_wip.py").read_text() == "developer kept working"


def test_snapshot_refuses_to_clobber_later_edits(tmp_path):
    (tmp_path / "a.py").write_text("original")
    run_script("snapshot.py", "save", "--attempt", "7", "a.py", "--root", tmp_path)
    (tmp_path / "a.py").write_text("attempt")
    run_script("snapshot.py", "applied", "--attempt", "7", "--root", tmp_path)
    (tmp_path / "a.py").write_text("someone else edited after the attempt")
    proc = run_script("snapshot.py", "restore", "--attempt", "7", "--root", tmp_path, check=False)
    assert proc.returncode == 3
    assert (tmp_path / "a.py").read_text() == "someone else edited after the attempt"


def _decision(tmp_path):
    base = {"cpu_total_s": ("s", "measured", [2.0] * 6), "sql_queries": ("count", "instrumented", [20001.0] * 6)}
    cand = {"cpu_total_s": ("s", "measured", [0.5] * 6), "sql_queries": ("count", "instrumented", [1.0] * 6)}
    b = write(tmp_path / "b.json", measurement(metrics=base))
    c = write(tmp_path / "c.json", measurement(metrics=cand))
    out = tmp_path / "d.json"
    run_script("compare.py", "--baseline", b, "--candidate", c, "--target", "sql_queries", "--tests-before", "pass",
               "--tests-after", "pass", "--finding", "gs-py-db-query-in-loop@r.py:6", "--out", out)
    return out


def test_report_markdown_and_json_are_consistent(tmp_path):
    d = _decision(tmp_path)
    md, js = tmp_path / "r.md", tmp_path / "r.json"
    run_script("report.py", "--decision", d, "--out-md", md, "--out-json", js)
    text = md.read_text(encoding="utf-8")
    data = json.loads(js.read_text(encoding="utf-8"))
    assert "-99.99%" in text, "near-total reductions must not be rounded to -100%"
    assert "-75.0%" in text
    assert data["verdict_counts"] == {"accepted": 1}
    assert "carbon_gco2e" in data["unavailable"] and "carbon_gco2e" in text
    assert "instrumented" in text and "measured" in text


def test_report_french(tmp_path):
    d = _decision(tmp_path)
    md = tmp_path / "r.md"
    run_script("report.py", "--decision", d, "--lang", "fr", "--out-md", md)
    text = md.read_text(encoding="utf-8")
    assert "Rapport de preuves GreenSkill" in text and "ACCEPTÉE" in text and "instrumentée" in text


def test_report_needs_an_input():
    assert run_script("report.py", check=False).returncode != 0
