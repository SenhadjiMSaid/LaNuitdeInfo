#!/usr/bin/env python3
"""GreenSkill report: assemble an evidence report (Markdown + JSON) from GreenSkill artefacts.

Every number in the report comes from the input files; nothing is estimated or invented.
Metrics that were not measured are listed as unavailable, with the reason.

  python report.py --project .greenskill/project.json --findings .greenskill/findings.json \\
      --decision .greenskill/attempt-1.json --decision .greenskill/attempt-2.json \\
      --lang fr --out-md GREENSKILL_REPORT.md --out-json .greenskill/report.json
"""
from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ inside the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import VERSION, dump_json, load_json  # noqa: E402

T = {
    "en": {
        "title": "GreenSkill evidence report", "summary": "Executive summary", "project": "Project profile",
        "findings": "Prioritised findings (static candidates)", "attempts": "Optimisation attempts",
        "measure": "Before / after measurements", "metric": "Metric", "before": "Before (median)",
        "after": "After (median)", "change": "Change", "ci": "95% CI of ratio", "prov": "Provenance",
        "verdict": "Verdict", "reasons": "Rationale", "unavail": "Unavailable metrics",
        "limits": "Limitations", "repro": "Reproducibility", "none": "none",
        "lang": "Languages", "fw": "Frameworks", "tests": "Detected test commands",
        "workload": "Workload", "runs": "Runs", "env": "Machine", "func": "Functional checks",
        "noattempt": "No optimisation attempt was recorded (audit only).",
        "nofind": "No static candidate (semantic review may still find issues).",
        "tradeoff": "Secondary-resource regressions (trade-offs)",
        "counts": "Attempts by verdict", "cands": "static candidate(s)", "chg": "Change",
        "fhead": "| # | Priority | Rule | Location | Status |", "tgt": "target", "mineff": "min effect",
    },
    "fr": {
        "title": "Rapport de preuves GreenSkill", "summary": "Synthèse", "project": "Profil du projet",
        "findings": "Constats priorisés (candidats statiques)", "attempts": "Tentatives d'optimisation",
        "measure": "Mesures avant / après", "metric": "Métrique", "before": "Avant (médiane)",
        "after": "Après (médiane)", "change": "Variation", "ci": "IC 95 % du ratio", "prov": "Provenance",
        "verdict": "Verdict", "reasons": "Justification", "unavail": "Métriques indisponibles",
        "limits": "Limites", "repro": "Reproductibilité", "none": "aucun",
        "lang": "Langages", "fw": "Frameworks", "tests": "Commandes de test détectées",
        "workload": "Charge de travail", "runs": "Exécutions", "env": "Machine", "func": "Contrôles fonctionnels",
        "noattempt": "Aucune tentative d'optimisation enregistrée (audit seul).",
        "nofind": "Aucun candidat statique (la revue sémantique peut tout de même trouver des problèmes).",
        "tradeoff": "Régressions sur d'autres ressources (compromis)",
        "counts": "Tentatives par verdict", "cands": "candidat(s) statique(s)", "chg": "Modification",
        "fhead": "| # | Priorité | Règle | Emplacement | Statut |", "tgt": "cible", "mineff": "effet minimal",
    },
}
VERDICT_ICON = {"accepted": "✅", "rejected": "❌", "needs_review": "⚠️", "inconclusive": "➖", "unverified": "❔"}
VERDICT_FR = {"accepted": "acceptée", "rejected": "rejetée", "needs_review": "à arbitrer",
              "inconclusive": "non concluante", "unverified": "non vérifiée"}
PROV_FR = {"measured": "mesurée", "instrumented": "instrumentée", "estimated": "estimée", "unavailable": "indisponible"}

LIMITATIONS = {
    "en": [
        "Static findings are structural hypotheses; only attempts with measurements carry evidence.",
        "Measurements apply to the stated workload and machine; production gains may differ.",
        "Passing tests show behaviour is preserved for the tested inputs, not for all inputs.",
        "Lower wall time does not imply lower energy; CPU time, memory and I/O are reported separately.",
        "No energy or carbon figure is derived from time. Energy appears only if a hardware counter was read.",
    ],
    "fr": [
        "Les constats statiques sont des hypothèses structurelles ; seules les tentatives mesurées constituent une preuve.",
        "Les mesures valent pour la charge et la machine indiquées ; les gains en production peuvent différer.",
        "Des tests au vert montrent que le comportement est préservé pour les entrées testées, pas pour toutes.",
        "Moins de temps écoulé n'implique pas moins d'énergie ; temps CPU, mémoire et E/S sont rapportés séparément.",
        "Aucune valeur d'énergie ou de carbone n'est déduite du temps. L'énergie n'apparaît que si un compteur matériel a été lu.",
    ],
}


def fmt(v, unit: str | None) -> str:
    if v is None:
        return "n/a"
    if unit == "s":
        return f"{v * 1000:.1f} ms" if abs(v) < 1 else f"{v:.3f} s"
    if unit in ("MiB",):
        return f"{v:.1f} MiB"
    if unit in ("count", "ops"):
        return f"{v:,.0f}" if float(v).is_integer() else f"{v:,.1f}"
    if unit == "J":
        return f"{v:.2f} J"
    return f"{v:.4g}"


def pct(r) -> str:
    if r is None:
        return "n/a"
    if r == float("inf"):
        return "+∞"
    if -1 < r <= -0.999:  # e.g. 20001 -> 1 queries: truncate to -99.99 %, never round up to a false -100 %
        return f"-{math.floor(-r * 10000) / 100:.2f}%"
    return f"{r:+.1%}"


def build(a) -> tuple[str, dict]:
    t = T[a.lang]
    project = load_json(a.project) if a.project else None
    findings = load_json(a.findings) if a.findings else None
    decisions = [load_json(p) for p in a.decision]
    md = [f"# {t['title']}", "", f"_{time.strftime('%Y-%m-%d %H:%M')} — greenskill {VERSION}_", ""]

    # ---- summary
    counts: dict = {}
    for d in decisions:
        counts[d["verdict"]] = counts.get(d["verdict"], 0) + 1
    md += [f"## {t['summary']}", ""]
    if findings:
        md.append(f"- {findings.get('total', 0)} {t['cands']} — " + ", ".join(
            f"{k}: {v}" for k, v in findings.get("by_category", {}).items()))
    if decisions:
        md.append(f"- {t['counts']}: " + ", ".join(
            f"{VERDICT_ICON.get(k, '')} {VERDICT_FR.get(k, k) if a.lang == 'fr' else k} {v}" for k, v in counts.items()))
        for d in decisions:
            if d["verdict"] == "accepted":
                best = [m for m in d["metrics"] if m["metric"] in d["target"] and m.get("direction") == "better"]
                for m in best:
                    md.append(f"- ✅ **{d.get('finding') or d.get('change') or 'attempt'}**: {m['metric']} "
                              f"{fmt(m['baseline']['median'], m['unit'])} → {fmt(m['candidate']['median'], m['unit'])} "
                              f"(**{pct(m['rel_change'])}**, {PROV_FR.get(m['provenance'], m['provenance']) if a.lang == 'fr' else m['provenance']})")
    else:
        md.append(f"- {t['noattempt']}")
    md.append("")

    # ---- project
    if project:
        md += [f"## {t['project']}", ""]
        md.append(f"- {t['lang']}: " + (", ".join(
            f"{l['language']} ({l['files']} files{', rules' if l['greenskill_rules'] else ''})" for l in project["languages"][:10]) or t["none"]))
        md.append(f"- {t['fw']}: " + (", ".join(project.get("frameworks", [])) or t["none"]))
        md.append(f"- {t['tests']}: " + (", ".join(f"`{c['command']}` ({c['dir']})" for c in project.get("test_commands", [])) or t["none"]))
        md.append("")

    # ---- findings
    if findings is not None:
        md += [f"## {t['findings']}", ""]
        fl = findings.get("findings", [])
        if not fl:
            md += [t["nofind"], ""]
        else:
            md += [t["fhead"], "|---|---:|---|---|---|"]
            for i, f in enumerate(fl[: a.max_findings], 1):
                md.append(f"| {i} | {f['priority']} | `{f['rule_id']}` | `{Path(f['file']).name}:{f['start']['line']}` | {f.get('status', 'detected')} |")
            if len(fl) > a.max_findings:
                md.append(f"\n… {len(fl) - a.max_findings} more in the JSON report.")
            md.append("")

    # ---- attempts
    md += [f"## {t['attempts']}", ""]
    if not decisions:
        md += [t["noattempt"], ""]
    unavailable: dict = {}
    for i, d in enumerate(decisions, 1):
        v = d["verdict"]
        vlabel = VERDICT_FR.get(v, v) if a.lang == "fr" else v
        md += [f"### {i}. {VERDICT_ICON.get(v, '')} {d.get('finding') or 'attempt'} — **{vlabel.upper()}**", ""]
        if d.get("change"):
            md.append(f"- {t['chg']}: {d['change']}")
        wl = d.get("workload")
        md.append(f"- {t['workload']}: `{' '.join(wl) if isinstance(wl, list) else wl}`")
        md.append(f"- {t['runs']}: {d['runs']['baseline']} vs {d['runs']['candidate']} ({t['tgt']}: {', '.join(d['target'])}; {t['mineff']} {d['min_effect']:.0%})")
        env = d.get("environment") or {}
        md.append(f"- {t['env']}: {env.get('os')} {env.get('os_release')}, {env.get('cpu_count')} CPUs, Python {env.get('python')}")
        c = d.get("checks", {})
        md.append(f"- {t['func']}: tests before={c.get('tests_before')}, after={c.get('tests_after')}, "
                  f"stdout identical={c.get('stdout_identical')}, exit codes={c.get('exit_codes')}")
        md += ["", f"| {t['metric']} | {t['before']} | {t['after']} | {t['change']} | {t['ci']} | {t['prov']} |",
               "|---|---:|---:|---:|---|---|"]
        for m in d["metrics"]:
            ci = m.get("ci95_ratio")
            ci_s = f"[{ci[0]:.3f}, {ci[1]:.3f}]" if ci else "n/a"
            mark = " ✔" if m.get("direction") == "better" else " ✖" if m.get("direction") == "worse" else ""
            name = f"**{m['metric']}**" if m["metric"] in d["target"] else m["metric"]
            prov = PROV_FR.get(m["provenance"], m["provenance"]) if a.lang == "fr" else m["provenance"]
            md.append(f"| {name} | {fmt(m['baseline']['median'], m['unit'])} | {fmt(m['candidate']['median'], m['unit'])} "
                      f"| {pct(m['rel_change'])}{mark} | {ci_s} | {prov} |")
        md += ["", f"**{t['reasons']}:**", ""] + [f"- {r}" for r in d["reasons"]] + [""]
        if d.get("regressions"):
            md += [f"**{t['tradeoff']}:** " + ", ".join(f"{r['metric']} {pct(r['rel_change'])}" for r in d["regressions"]), ""]
        unavailable.update(d.get("unavailable", {}))

    # ---- unavailable + limitations + repro
    unavailable.setdefault("carbon_gco2e", "not computed: requires measured energy plus a documented grid carbon-intensity "
                                           "factor; GreenSkill never converts time into CO2")
    md += [f"## {t['unavail']}", ""] + [f"- `{k}`: {v}" for k, v in unavailable.items()] + [""]
    md += [f"## {t['limits']}", ""] + [f"- {x}" for x in LIMITATIONS[a.lang]] + [""]
    md += [f"## {t['repro']}", ""]
    for d in decisions:
        md.append(f"- `{d.get('baseline_file')}` vs `{d.get('candidate_file')}` → "
                  f"`python scripts/compare.py --baseline {d.get('baseline_file')} --candidate {d.get('candidate_file')} "
                  + " ".join(f"--target {x}" for x in d["target"]) + "`")
    md.append("")
    data = {"schema": "greenskill.report/1", "tool": f"greenskill report.py {VERSION}",
            "generated": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "language": a.lang,
            "project": project, "findings": findings, "decisions": decisions,
            "verdict_counts": counts, "unavailable": unavailable, "limitations": LIMITATIONS[a.lang]}
    return "\n".join(md), data


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", help="discover.py JSON")
    ap.add_argument("--findings", help="scan.py --json output")
    ap.add_argument("--decision", action="append", default=[], help="compare.py decision JSON (repeatable)")
    ap.add_argument("--lang", choices=["en", "fr"], default="en")
    ap.add_argument("--max-findings", type=int, default=25)
    ap.add_argument("--out-md", help="Markdown output (default stdout)")
    ap.add_argument("--out-json", help="JSON output")
    a = ap.parse_args(argv)
    if not (a.project or a.findings or a.decision):
        ap.error("give at least one of --project, --findings, --decision")
    md, data = build(a)
    if a.out_md:
        Path(a.out_md).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out_md).write_text(md, encoding="utf-8")
        print(f"wrote {a.out_md}", file=sys.stderr)
    else:
        sys.stdout.reconfigure(encoding="utf-8") if hasattr(sys.stdout, "reconfigure") else None
        print(md)
    if a.out_json:
        dump_json(data, a.out_json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
