"""The shipped rule packs: ast-grep's own tests pass, YAML is clean, references resolve, TS pack in sync."""
import re
import shutil
import subprocess
import sys

import pytest
import yaml

from conftest import ROOT, SCRIPTS, SKILL

sys.path.insert(0, str(SCRIPTS))
from _common import find_ast_grep  # noqa: E402

SG = find_ast_grep()
needs_sg = pytest.mark.skipif(SG is None, reason="ast-grep not installed")
RULE_FILES = sorted((SKILL / "rules").rglob("*.yml"))


class _StrictLoader(yaml.SafeLoader):
    pass


def _no_dupes(loader, node, deep=False):
    keys = [loader.construct_object(k, deep=deep) for k, _ in node.value]
    dupes = {k for k in keys if keys.count(k) > 1}
    assert not dupes, f"duplicate YAML keys {dupes} line {node.start_mark.line + 1}"
    return loader.construct_mapping(node, deep)


_StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_dupes)


@needs_sg
def test_ast_grep_rule_tests_pass():
    proc = subprocess.run([*SG, "test", "-c", str(SKILL / "sgconfig.yml"), "--skip-snapshot-tests"],
                          capture_output=True, text=True, encoding="utf-8", cwd=SKILL)
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-2000:]
    assert "0 failed" in proc.stdout


@pytest.mark.parametrize("path", RULE_FILES, ids=lambda p: p.name)
def test_rule_yaml_has_no_duplicate_keys(path):
    yaml.load(path.read_text(encoding="utf-8"), Loader=_StrictLoader)


def rules():
    return [yaml.safe_load(p.read_text(encoding="utf-8")) | {"_path": p}
            for p in RULE_FILES if "utils" not in p.parts]


@pytest.mark.parametrize("rule", rules(), ids=lambda r: r["id"])
def test_rule_metadata_and_reference_anchor(rule):
    for key in ("id", "language", "severity", "message", "note", "url", "metadata", "rule"):
        assert key in rule, f"{rule['id']} misses {key}"
    for key in ("category", "impact", "confidence"):
        assert key in rule["metadata"]
    assert rule["metadata"]["impact"] in ("high", "medium", "low")
    assert rule["id"].startswith("gs-")
    doc, _, anchor = rule["url"].partition("#")
    text = (SKILL / doc).read_text(encoding="utf-8")
    slugs = {re.sub(r"[^a-z0-9 -]", "", h.lower()).strip().replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, re.M)}
    assert anchor in slugs, f"{rule['id']}: anchor #{anchor} not found in {doc}"


@pytest.mark.parametrize("rule", rules(), ids=lambda r: r["id"])
def test_every_rule_has_positive_and_negative_tests(rule):
    test = SKILL / "rule-tests" / f"{rule['id']}-test.yml"
    assert test.exists(), f"missing {test.name}"
    data = yaml.safe_load(test.read_text(encoding="utf-8"))
    assert data.get("invalid"), "needs at least one positive case (invalid:)"
    assert data.get("valid"), "needs at least one negative case (valid:)"


def test_typescript_pack_is_in_sync_with_javascript(tmp_path):
    js = sorted(p.name.replace("gs-js-", "gs-ts-") for p in (SKILL / "rules/javascript").glob("*.yml"))
    ts = sorted(p.name for p in (SKILL / "rules/typescript").glob("*.yml"))
    assert js == ts, "run python tools/build_ts_rules.py"
    for p in (SKILL / "rules/javascript").glob("*.yml"):
        body = p.read_text(encoding="utf-8").replace("language: javascript", "language: tsx")
        body = body.replace("gs-js-", "gs-ts-").replace("js-in-loop", "ts-in-loop")
        generated = (SKILL / "rules/typescript" / p.name.replace("gs-js-", "gs-ts-")).read_text(encoding="utf-8")
        assert generated.endswith(body), f"{p.name} changed: run python tools/build_ts_rules.py"


def test_catalog_lists_every_rule():
    catalog = (SKILL / "references/rules-catalog.md").read_text(encoding="utf-8")
    for r in rules():
        assert f"`{r['id']}`" in catalog, f"{r['id']} missing: run python tools/build_catalog.py"
