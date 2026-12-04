# Architecture

```
 user: « réduis la consommation de X » / "/greenskill-analyser optimize src/"
                     │
                     ▼
┌──────────────────────────── Claude Code + SKILL.md (router, 135 lines) ─────────────────────────────┐
│ 1 discover ─► 2 scan ─► 3 semantic review ─► 4 prioritise ─► 5 optimise loop ─► 6 report             │
│      │           │              │                                   │                   │            │
│ discover.py   scan.py      references/*.md (loaded one         snapshot.py · measure.py   report.py  │
│ (manifests,   (ast-grep +  at a time: cpu, network,            tests · compare.py         (MD + JSON,│
│  tests, fw)   49 rules)    database, memory, disk-io, …)       (acceptance gate)          FR / EN)   │
└───────────────────────────────────────────────────────────────────────────────────────────────────┘
                                          artefacts: <project>/.greenskill/
         project.json · findings.json · baseline-N.json · candidate-N.json · attempt-N.json · ledger.jsonl
```

## Layers
| Layer | Component | Deterministic? |
|---|---|---|
| Orchestration | `SKILL.md`: modes, workflow, routing, safety rules | instructions |
| Project intelligence | `scripts/discover.py`, `scripts/doctor.py` | yes |
| Static detection | `scripts/scan.py` + `rules/<lang>/*.yml` (ast-grep), `rule-tests/` | yes |
| Semantic validation | Claude + `references/*.md` (problem → recognise → fix → risks → measure) | AI, guided |
| Measurement | `scripts/measure.py` (Job Object / wait4, custom metrics via `GREENSKILL_METRICS_FILE`) | yes |
| Verification & decision | tests + `scripts/compare.py` (multi-resource gate) + `scripts/snapshot.py` (rollback) | yes |
| Reporting | `scripts/report.py` | yes |

## Data contracts (JSON, versioned by `schema`)
- `greenskill.project/1` — languages (files, lines, rule coverage), frameworks, manifests, test commands, CI files.
- `greenskill.findings/1` — findings: id, rule_id, file, start/end, category, severity, impact, confidence, priority, message, fix_guidance, reference, status, in_test_code.
- `greenskill.measurement/1` — command, runs, environment, exit codes, stdout hash, per-metric `{unit, provenance, method, values, stats}`, `unavailable` with reasons.
- `greenskill.decision/1` — verdict, reasons, functional checks, per-metric comparison (medians, rel change, CI, direction), regressions, budgets.
- `greenskill.report/1` — everything above + verdict counts + limitations.

## Acceptance gate (compare.py)
```
functional failure (tests pass→fail, exit code change, stdout hash change) ─► REJECTED
target metric not measured ─────────────────────────────────────────────────► UNVERIFIED
target metric significantly worse ──────────────────────────────────────────► REJECTED
target not improved beyond noise / min effect ─────────────────────────────► INCONCLUSIVE (revert)
another resource regresses beyond its budget ──────────────────────────────► NEEDS_REVIEW (trade-off)
tests not run ─────────────────────────────────────────────────────────────► UNVERIFIED
otherwise ─────────────────────────────────────────────────────────────────► ACCEPTED
```
Significance = bootstrap CI of the median ratio excludes 1 AND |change| ≥ min effect AND |Δ| ≥ absolute floor; exact instrumented counts skip the statistics.

## Design choices
- **Skill, not a framework**: Claude Code is the agent; no MCP server, no web app, no LLM orchestration code.
- **Stdlib-only scripts** (psutil optional) → the skill folder is self-contained and installs by copying it.
- **Rules are data**: YAML + tests, generated catalogue, TS pack generated from JS → one source of truth.
- **Frugality of the skill itself**: 887-char description, router body, references loaded on demand, scripts executed instead of read, scan limited to the requested scope.
