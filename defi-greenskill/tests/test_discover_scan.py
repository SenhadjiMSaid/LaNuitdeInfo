import json

import pytest

from conftest import run_script
from test_rules import needs_sg


@pytest.fixture
def polyglot(tmp_path):
    (tmp_path / "api").mkdir()
    (tmp_path / "api" / "package.json").write_text(json.dumps(
        {"dependencies": {"express": "4", "axios": "1"}, "devDependencies": {"jest": "29"}, "scripts": {"test": "jest", "bench": "node b.js"}}))
    (tmp_path / "api" / "orders.js").write_text("async function f(ids){ for (const id of ids) { await fetch(`/u/${id}`); } }\n")
    (tmp_path / "svc").mkdir()
    (tmp_path / "svc" / "App.csproj").write_text('<Project><ItemGroup><PackageReference Include="Microsoft.EntityFrameworkCore" Version="8" /></ItemGroup></Project>')
    (tmp_path / "svc" / "Report.cs").write_text('class R { string M(string[] xs) { string s = ""; foreach (var x in xs) { s += x; } return s; } }\n')
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "requirements.txt").write_text("requests==2.32\npytest\n")
    (tmp_path / "tools" / "sync.py").write_text("import requests\nfor u in urls:\n    requests.get(u)\n")
    (tmp_path / "tools" / "tests").mkdir()
    (tmp_path / "tools" / "tests" / "test_sync.py").write_text("for u in urls:\n    requests.get(u)\n")
    nm = tmp_path / "api" / "node_modules" / "lib"
    nm.mkdir(parents=True)
    (nm / "index.js").write_text("for (const x of y) { fetch(x); }\n")
    (tmp_path / "api" / "app.min.js").write_text("for(const x of y){fetch(x)}")
    return tmp_path


def test_discover_polyglot_monorepo(polyglot, tmp_path):
    out = tmp_path / "p.json"
    run_script("discover.py", polyglot, "--out", out)
    d = json.loads(out.read_text(encoding="utf-8"))
    langs = {l["language"] for l in d["languages"]}
    assert {"javascript", "csharp", "python"} <= langs
    assert {"Express", "axios", "Jest", "Entity Framework Core", "requests", "pytest"} <= set(d["frameworks"])
    assert d["monorepo"] is True
    cmds = {c["command"] for c in d["test_commands"]}
    assert "npm run test" in cmds and "npm run bench" in cmds and "python -m pytest -q" in cmds
    js = next(l for l in d["languages"] if l["language"] == "javascript")
    assert js["files"] == 1, "node_modules and minified files must be excluded"


def test_discover_unknown_project(tmp_path):
    (tmp_path / "notes.txt").write_text("hello")
    out = tmp_path / "p.json"
    run_script("discover.py", tmp_path, "--out", out)
    d = json.loads(out.read_text(encoding="utf-8"))
    assert d["languages"] == [] and d["manifests"] == [] and d["test_commands"] == []


@needs_sg
def test_scan_finds_challenge_patterns_and_skips_noise(polyglot, tmp_path):
    out = tmp_path / "f.json"
    run_script("scan.py", polyglot, "--json", "--out", out)
    d = json.loads(out.read_text(encoding="utf-8"))
    rules = {f["rule_id"] for f in d["findings"]}
    assert {"gs-cs-string-concat-in-loop", "gs-js-http-in-loop", "gs-py-http-in-loop"} <= rules
    files = {f["file"] for f in d["findings"]}
    assert not any("node_modules" in f or ".min.js" in f or "/tests/" in f for f in files)
    assert d["skipped_test_findings"] == 1
    assert all(f["reference"] for f in d["findings"])


@needs_sg
def test_scan_markdown_and_rule_filter(polyglot):
    proc = run_script("scan.py", polyglot, "--rules", "gs-cs-")
    assert "gs-cs-string-concat-in-loop" in proc.stdout and "gs-js-http-in-loop" not in proc.stdout


def test_scan_rejects_missing_path(tmp_path):
    assert run_script("scan.py", tmp_path / "nope", check=False).returncode != 0


@needs_sg
def test_scan_skips_vendored_libs_and_counts_one_shot_code(tmp_path):
    loop = "for (const x of xs) { fetch(x); }\n"
    for rel in ["src/app.js", "wwwroot/lib_npm/moment/locale.js", "web/wwwroot/lib/jquery/x.js", "assets/vendor/v.js",
                "dist2/marked.umd.js", "src/test-utils/helpers.js"]:
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(loop)
    mig = tmp_path / "shop" / "migrations" / "0042_backfill.py"
    mig.parent.mkdir(parents=True)
    mig.write_text("for pk in pks:\n    Order.objects.filter(pk=pk).update(x=1)\n")
    d = json.loads(run_script("scan.py", str(tmp_path), "--json").stdout)
    assert {f["file"].replace("\\", "/").split(str(tmp_path.name) + "/")[-1] for f in d["findings"]} == {"src/app.js"}
    assert d["skipped_test_findings"] == 1
    assert d["skipped_one_shot_findings"] == 1
    d2 = json.loads(run_script("scan.py", str(tmp_path), "--json", "--include-one-shot").stdout)
    assert any(f["rule_id"] == "gs-py-db-query-in-loop" for f in d2["findings"])


@needs_sg
def test_scan_django_tests_py_and_loader_commands(tmp_path):
    q = "for pk in pks:\n    Order.objects.filter(pk=pk).update(x=1)\n"
    files = {"shop/tests.py": "for p in paths:\n    requests.get(p)\n",
             "shop/management/commands/load_catalog.py": q,
             "shop/management/commands/nightly_cleanup.py": q}
    for rel, code in files.items():
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(code)
    d = json.loads(run_script("scan.py", str(tmp_path), "--json").stdout)
    kept = {f["file"].replace("\\", "/").split("/shop/")[-1] for f in d["findings"]}
    assert kept == {"management/commands/nightly_cleanup.py"}
    assert d["skipped_test_findings"] == 1
    assert d["skipped_one_shot_findings"] == 1
