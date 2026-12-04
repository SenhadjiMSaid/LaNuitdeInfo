# 🌱 GreenSkill — `greenskill-analyser`

**A Claude skill that finds the code that wastes CPU, memory, network, database and disk resources, fixes it, and proves the fix — with measurements, tests and an accept/reject decision.**
Built for the *GreenSkill* challenge (Salvia Développement) of **Nuit de l'Info 2026**.

> « Réduis la consommation de la fonction `active_orders_report` »  → GreenSkill scans it, finds `x in list` and `+=` in a loop, writes characterisation tests, measures the baseline, applies the fix, re-runs the tests, re-measures, and reports **CPU −93.97 % (measured, 10 runs, output identical)**.

Most "green coding" prompts stop at advice. GreenSkill treats every static finding as a **hypothesis** and keeps a change only when evidence supports it:

| | Generic AI optimisation prompt | GreenSkill |
|---|---|---|
| Detection | model intuition | 63 tested ast-grep rules (C#, Python, JS, TS, Java, PHP) **+** guided semantic review (any language) |
| "It's faster" | claimed | **measured**: CPU, memory, I/O per process tree, repeated runs, bootstrap confidence intervals |
| Network / DB | "use Promise.all" | requests and queries **counted** at a local mock; concurrency is never sold as savings |
| Behaviour | hoped | tests + characterisation tests + identical-output hash, **before and after** |
| Decision | always "done" | `accepted` · `rejected` · `needs_review` (trade-off) · `inconclusive` · `unverified` |
| Rollback | `git checkout` (destroys your WIP) | hash-checked snapshot of only the files GreenSkill touched |
| Energy / CO₂ | "-40 % CO₂" invented from time | only from a hardware counter; otherwise listed as *unavailable* |

---

## Results on the demos (real measurements, Windows 11, 16 CPUs, 10 runs per side)

| Demo | Finding (rule) | Target metric: before → after | Other resources | Verdict |
|---|---|---|---|---|
| **C# — challenge example 1** | `+=` string in `foreach` (`gs-cs-string-concat-in-loop`) | CPU **2.84 s → 78 ms (−97.25 %)** | peak memory −48 % | ✅ accepted |
| **C# — challenge example 2** | web service called in a loop + `new HttpClient` per call | HTTP requests **1,000 → 1 (−99.90 %)** | response bytes −84 %, CPU −68 % | ✅ accepted |
| JavaScript network | `fetch` per order line (`gs-js-http-in-loop`) | HTTP requests **2,000 → 1** | bytes −94 %, CPU −92 %, memory −55 % | ✅ accepted |
| Python algorithm | `x in list` + `+=` in loop | CPU **1.55 s → 94 ms (−93.97 %)** | memory +7 % (within budget) | ✅ accepted |
| Python + SQLite | N+1 queries (`gs-py-db-query-in-loop`) | SQL queries **20,001 → 1** | CPU −46 % | ✅ accepted |
| Rejected optimisation | `list(set(tags))` "fix" | CPU −97 % **but order changed**: tests fail, stdout differs | — | ❌ **rejected**, then `dict.fromkeys` ✅ accepted |
| Trade-off | sieve + prefix table instead of trial division | CPU **13.38 s → 336 ms** | memory **+1180 %** | ⚠️ **needs_review** |

Each demo folder contains `before/` and `after/` code, the tests, the workload, the raw measurement JSON (`.greenskill/`) and the generated evidence report (`REPORT.md`; French version: [`examples/csharp-challenge/REPORT.fr.md`](examples/csharp-challenge/REPORT.fr.md)).
Reproduce everything: `python examples/reproduce.py`. Numbers vary between machines; the verdicts should not.

![All 13 accepted optimisations, as reduction factors on a log scale: from ×3 (pandas) to ×20,001 (N+1 SQL queries)](docs/charts/reduction-factors.svg)

<sub>Charts: `python tools/make_charts.py` (values copied from the measurement reports; hover a bar for the exact numbers).</sub>


## v2 improvements — research, real websites, and Claude alone vs Claude + skill

### 1. Costly patterns from web research (new rules, measured)
| Pattern (source) | Measured before → after | Verdict |
|---|---|---|
| JS/TS `reduce` with `{...acc}` / `[...acc]` (Biome/Oxc lint concept) | CPU 5.61 s → 47 ms (−99 %), memory −62 % | ✅ |
| React `useEffect` without deps (re-render while typing) | HTTP requests 302 → 1 | ✅ |
| ReDoS nested quantifier `(\w+\s?)*` — JS / Python / C# | CPU 1.80 s / 1.64 s / 5.03 s → 31–47 ms | ✅ |
| pandas `concat` / `np.append` in a loop | CPU −66 % | ✅ |
| PHP `array_merge($all, …)` in a loop (Exakat concept) | CPU −93 % | ✅ |
| C# `list.Any(c => c.Id == id)` per item → `HashSet` | CPU −95 % (note: `List<int>.Contains` is SIMD-fast in .NET 8, gain small) | ✅ |

Details and reproduction: [`examples/costly-patterns/RESULTS.md`](examples/costly-patterns/RESULTS.md) (`python examples/costly-patterns/run.py`).
Rules: 49 → **63**, all with positive/negative tests; 231 pytest tests pass; official validator: *Valid skill*.

### 2. Real open-source websites (nopCommerce C#, Saleor Python, Ghost Node/TS, Monica PHP — 4–8 k files each)
Scan time 5–15 s per site. Noise found on real code and fixed: vendored libs (`wwwroot/lib_npm`, `*.umd.js`),
one-shot migrations/seeders (skipped and counted), `test-utils/`, `CONSTANT_LIST.includes`, literal `x in [A, B]`,
EF query composition `q = q.Where(ids.Contains…)`, `useEffect` that only registers handlers/timers, bounded `{1,3}` regexes.
New high-confidence rule `full-collection-scan-in-loop` (`allProducts.FirstOrDefault(...)` per imported row) ranks real hot spots first.

| | v1 (49 rules) | v2 (63 rules) |
|---|---|---|
| Findings on the 4 sites | 1,190 | 1,012 (fewer, while detecting 6 more pattern families) |
| Top-10 per site judged real & worth a look (manual review, 1 reviewer) | 28 / 40 | **39 / 40** |

![Top-10 findings judged real: 28 of 40 with v1, 39 of 40 with v2](docs/charts/real-sites-precision.svg)

### 3. Claude alone vs Claude + skill (headless Claude Code, Opus 5.5, identical prompts and tools)
**Task A — audit of a real site** (nopCommerce ExportImport/Configuration/Discounts/Customers, ~14.6 k lines C#, 2 runs each):

| | Claude alone | Claude + GreenSkill |
|---|---|---|
| Cost / duration | $3.35–3.60 / 191–210 s | **$2.20–2.23 / 159–162 s** (−37 % cost) |
| Issues listed (all locations valid) | 42–51 | 29–32 |
| 10 known high-impact hot spots found | 10/10, 10/10 | 10/10, 8/10 |

![Audit cost and duration per run: Claude alone $3.35–3.60 and 191–210 s, Claude + GreenSkill $2.20–2.23 and 159–162 s](docs/charts/audit-claude-vs-skill.svg)

Honest reading: a strong model already audits well; the skill makes it cheaper and more focused. The 2 misses were
per-row methods called from a loop elsewhere (inter-procedural) — a rule for that was tried and **rejected** (696 noisy
hits); `SKILL.md` now tells the agent to trace per-item methods back to their loops.

**Task B — « Réduis la consommation de ce projet »** on a mini-shop backend with 7 seeded problems (N+1 SQL, per-item
HTTP, config re-read per order, list membership, O(n²) ranking, string `+=`, ReDoS) and **hidden tests** never shown to the agents:

| | Original | Claude alone | Claude + GreenSkill |
|---|---|---|---|
| Hidden tests | ✅ | ✅ (2/2 runs) | ✅ (2/2 runs) |
| SQL queries / HTTP requests | 6,005 / 1,800 | 5–6 / 150 | 6 / 150 |
| Workload wall time | 4.15 s | 0.38 s | 0.36 s |
| Before/after measurements, accept/reject decisions | — | **none** (claims not measured) | **4 and 6 measured attempts** with verdicts (`.greenskill/attempt-*.json`) |
| Cost / duration | — | $0.40 / 63–302 s wall | ~$0.8–1.3 / 427–578 s wall |

Honest reading: both reach the same end result on this small project; the skill costs ~2–3× more because it
**proves** each change (characterisation tests, repeated measurements, verdict, rollback-ready snapshots) instead of asserting it —
which is what the challenge asks ("detect AND fix", with evidence).

## Install

1. **The skill** is the folder [`.claude/skills/greenskill-analyser/`](.claude/skills/greenskill-analyser) — self-contained, stdlib Python, no server.
   - Claude Code, all projects: copy it to `~/.claude/skills/greenskill-analyser/`
   - Claude Code, one project: copy it to `<project>/.claude/skills/greenskill-analyser/` (as in this repository)
   - claude.ai: zip the folder and upload it under *Settings → Capabilities → Skills* (the frontmatter uses only portable spec fields)
2. **ast-grep** (structural scanner, MIT): `npm i -g @ast-grep/cli` · or `pip install ast-grep-cli` · or let the skill use `npx @ast-grep/cli`.
3. Python ≥ 3.9. Check with `python .claude/skills/greenskill-analyser/scripts/doctor.py`.

## Use

Just ask (French or English) — the skill activates automatically:
- « Réduis la consommation de `src/orders.py` » · « Analyse les problèmes d'éco-conception de ce projet » · « Identifie les appels réseau inutiles »
- "Reduce the CPU consumption of this function" · "Find N+1 queries" · "Audit this repo for resource-hungry code"

Or invoke it explicitly: `/greenskill-analyser [audit|optimize|measure|verify] [path]`

| Mode | Does |
|---|---|
| `audit` | discover → scan → semantic review → prioritised table (no edits) |
| `optimize` | audit, then per finding: tests → baseline → minimal fix → tests → re-measure → gate → keep or restore → report |
| `measure` | run a workload and report resources with provenance |
| `verify` | check an existing optimisation the same way |

Bilingual trigger evaluation with headless Claude Code (`python tools/eval_triggers.py`): **12/12 should-trigger prompts activated the skill, 0/8 unrelated prompts did** ([results](tests/triggers/results.json)).

## How it works

```
 discover.py ─► scan.py (ast-grep, 63 rules) ─► semantic review (references/*.md, loaded on demand)
     ─► snapshot.py save ─► measure.py baseline ─► minimal fix ─► tests ─► measure.py candidate
     ─► compare.py (multi-resource acceptance gate) ─► keep / snapshot.py restore ─► report.py (MD + JSON, FR/EN)
```
- **Measurement** (`measure.py`): exact OS accounting, not polling — Windows Job Objects (CPU, I/O and peak commit of the whole process tree), POSIX `wait4` rusage; wall time; stdout SHA-256; Linux RAPL energy when readable. Workloads can report their own counts (`http_requests`, `sql_queries`, …) through `GREENSKILL_METRICS_FILE` → labelled *instrumented*.
- **Decision** (`compare.py`): bootstrap 95 % CI of the median ratio + minimum effect (5 %) + absolute noise floors; functional gates (tests, exit codes, identical output); per-resource budgets so a CPU win that costs memory is flagged, not hidden.
- **Safety**: no `git stash/reset/checkout`; never benchmarks against production/third-party services; never edits assertions; max ~5 attempts.
- Details: [docs/architecture.md](docs/architecture.md) · [docs/research.md](docs/research.md) · [docs/limitations.md](docs/limitations.md) · [docs/extending.md](docs/extending.md) · [rule catalogue](.claude/skills/greenskill-analyser/references/rules-catalog.md)

## Supported languages

| Deterministic rules (tested) | Rules | Semantic review only |
|---|---|---|
| C# | 12 | Go, Rust, C/C++, Kotlin, Ruby, Swift, Dart, … |
| Python | 10 | (Claude reviews with the same references; no deterministic detection is claimed) |
| JavaScript / TypeScript / TSX | 9 + 9 | |
| Java | 5 | |
| PHP | 4 | |

Categories: CPU & algorithms, memory, network, database, disk I/O, frontend, concurrency, AI/CI workloads.

## Quality checks run

- `ast-grep test`: 49 rules, every rule with positive and negative cases — all pass.
- `python -m pytest tests`: 188 tests (rules metadata & anchors, measurement incl. child processes/timeouts/failures, every gate verdict, discovery of polyglot monorepos, scan exclusions, snapshot safety, report consistency) — all pass.
- `agentskills validate` (official reference validator): **Valid skill**.
- Noise check on 5 real repositories (eShopOnWeb, Flask, Express, Spring PetClinic, Koel) after excluding test code.
- End-to-end run: headless Claude Code with only the skill installed, prompt « Réduis la consommation de la fonction active_orders_report dans orders.py » — see [docs/e2e-run.md](docs/e2e-run.md).

## Repository layout

```
.claude/skills/greenskill-analyser/   ← THE SKILL (install this folder)
  SKILL.md                            router: modes, workflow, safety rules (135 lines)
  scripts/                            doctor · discover · scan · measure · compare · snapshot · report
  rules/<lang>/*.yml, rules/utils/    ast-grep rule packs + loop-context utilities
  rule-tests/                         positive/negative cases for every rule
  references/                         knowledge base, loaded one file at a time
examples/                             6 reproducible demos + reproduce.py
tests/                                pytest suite + bilingual trigger cases/results
tools/                                rule generators (TS pack, catalogue), trigger evaluator
docs/                                 research, architecture, limitations, extending, e2e run
```

## Licence
MIT — see [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Green-coding rule *concepts* from the GPL-3.0 creedengo project are cited, never copied.

---

### 🇫🇷 En bref
GreenSkill est un *skill* Claude qui détecte les structures de code gourmandes (concaténation de chaînes en boucle, appels de services web en boucle, requêtes N+1, recherches linéaires, E/S répétées…), les corrige **et prouve le gain** : tests de caractérisation, mesures répétées avant/après (CPU, mémoire, E/S, requêtes comptées), décision automatique *acceptée / rejetée / à arbitrer / non concluante / non vérifiée*, et rapport en français. Aucun chiffre d'énergie ou de CO₂ n'est inventé : sans compteur matériel, il est déclaré indisponible.
