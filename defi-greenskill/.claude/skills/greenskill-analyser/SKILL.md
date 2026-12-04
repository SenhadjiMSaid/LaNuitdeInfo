---
name: greenskill-analyser
description: >-
  Finds, fixes and proves reductions of the computing resources code wastes (CPU, memory, network calls,
  database queries, disk I/O) - eco-design, green coding, sobriété numérique. Detects anti-patterns with
  tested ast-grep rules (C#, Python, JS/TS, Java, PHP) plus semantic review for any language, measures
  before/after, re-runs tests and accepts or rejects each fix with evidence. Use when the user asks to
  reduce resource or energy consumption, optimise CPU/memory/requests/queries, audit inefficient code,
  find N+1 queries, string concatenation or web-service calls in loops, or says in French « réduis la
  consommation de … », « optimise la mémoire », « éco-conception », « sobriété numérique », « appels
  réseau inutiles », « code plus vert ». Also invoked as /greenskill-analyser [audit|optimize|measure|verify] [path].
  Not for feature work, styling, renaming or explaining concepts.
license: MIT
compatibility: Needs Python 3.9+ and ast-grep (npm i -g @ast-grep/cli, pip install ast-grep-cli, or npx). Runtimes of the analysed project are needed only to measure it.
metadata:
  author: GreenSkill team - Nuit de l'Info 2026
  version: "1.0.0"
---

# GreenSkill Analyser

Make code consume fewer resources **and prove it**. A static match is a hypothesis; a gain exists only when
measured on a fixed workload with behaviour verified. Faster is not automatically greener, concurrent
requests are not removed requests, and no energy/CO₂ number is ever derived from time.

`SKILL` below = the directory containing this file (`${CLAUDE_SKILL_DIR}` in Claude Code).
Scripts are stdlib Python (`python` or `python3`); each supports `--help`. Write artefacts to `.greenskill/`
in the project (suggest adding it to `.gitignore`). Answer in the user's language (FR/EN), reports too (`--lang fr`).

## 1. Choose the mode

Arguments (if any): $ARGUMENTS — first word may be a mode, the rest a scope (file, folder, function, glob).

| Mode | When | Edits code? |
|---|---|---|
| `audit` | "analyse / audit / find / identifie / quels problèmes…" | No |
| `optimize` | "réduis la consommation de X", "optimise", "fix", "make it greener" | Yes, verified |
| `measure` | "how much does X consume / mesure" | No |
| `verify` | "check my optimisation / is this change really better" | No (may restore on request) |

No mode given → infer it: asking only for analysis = `audit`; asking to reduce/optimise = `optimize`.
"Réduis la consommation de [telle portion de code]" = `optimize` scoped to that portion. If the scope is
the whole repo in `optimize` mode, audit first, then optimise the top findings (ask before touching more than ~3).

## 2. Workflow

### Step 1 — Discover (all modes)
```bash
python "$SKILL/scripts/doctor.py"                      # once per machine: ast-grep found? runtimes?
python "$SKILL/scripts/discover.py" <project> --out .greenskill/project.json
```
Note languages, frameworks, test commands and which languages have deterministic rules
(`rule_coverage`). If ast-grep is missing, say so, offer the install command, and continue with semantic review.

### Step 2 — Static scan (audit, optimize)
```bash
python "$SKILL/scripts/scan.py" <scope> --json --out .greenskill/findings.json   # or without --json for a table
```
Test code is excluded by default (`--include-tests` to keep it). Each finding has `rule_id`, location,
`category`, `priority` (heuristic), `fix_guidance` and a `reference` anchor.

### Step 3 — Semantic review (always — rules cannot see everything)
Read the scoped code and its callers. Look for what AST rules miss: queries/HTTP calls hidden behind
methods called from loops (cross-file N+1), ORM lazy loading, nested iterations over the same data,
recomputation of invariant results, whole tables/files loaded to use a few items, redundant
serialisation, unbounded caches/parallelism, polling, repeated model/config loading, oversized payloads.
The scan is a starting point, not the audit: also sweep the hot paths yourself —
- **per-item methods** (row importers, `Process*`, event handlers, mappers/factories): find the loop that
  calls them and treat every query/HTTP/file call inside as "in a loop" (rules only see lexical loops);
- **service/repository calls in loops** (`await _xService.GetXAsync(id)` per item): N+1 unless cached;
- **"load everything, then search linearly"** (`GetAll*` then `FirstOrDefault` per row) and
  **"load everything to count"** (`pageSize: int.MaxValue` then `.Count`).
For EVERY candidate (static or semantic) answer before proposing a change:
1. Is it really inefficient here? (collection size, real remote call, already cached?)
2. How often does it run — hot path, per request, per item, or once at start-up?
3. Which resource: CPU, memory, network, database, disk, frontend?
4. What behaviour must be preserved (order, format, errors, side effects, transactions)?
5. What could the fix make worse (memory, staleness, complexity, latency)?
Mark findings `confirmed` or `dismissed` (with the reason). Don't propose a fix for a cold path or a tiny loop.

Load only the reference you need:
| Category / topic | Reference |
|---|---|
| cpu, algorithms, strings, regex, LINQ | [references/cpu-and-algorithms.md](references/cpu-and-algorithms.md) |
| network, HTTP, web services, polling, caching | [references/network.md](references/network.md) |
| database, SQL, ORM, N+1 | [references/database.md](references/database.md) |
| memory, allocations, GC | [references/memory.md](references/memory.md) |
| disk-io, files, logs | [references/disk-io.md](references/disk-io.md) |
| frontend, DOM, React/Vue, assets | [references/frontend.md](references/frontend.md) |
| concurrency, async, timers | [references/concurrency.md](references/concurrency.md) |
| LLM/ML calls, CI/CD, containers | [references/ai-and-infrastructure.md](references/ai-and-infrastructure.md) |
| how to measure (before measuring) | [references/measurement-protocol.md](references/measurement-protocol.md) |
| how to change safely (before editing) | [references/verification-protocol.md](references/verification-protocol.md) |
| which rules exist per language | [references/rules-catalog.md](references/rules-catalog.md) |

### Step 4 — Prioritise and present (audit stops here)
Rank confirmed findings by expected impact × execution frequency × confidence, runtime evidence first.
Network/database round-trips and algorithmic blow-ups on hot paths come before micro-optimisations.
Present a table: `# | location | resource | problem | why it matters here | proposed fix | risk`.
Then offer to optimise the top items. Generate a report if useful:
`python "$SKILL/scripts/report.py" --project .greenskill/project.json --findings .greenskill/findings.json --lang fr|en --out-md GREENSKILL_REPORT.md`

### Step 5 — Optimise, one finding at a time (optimize)
Read [verification-protocol](references/verification-protocol.md) and [measurement-protocol](references/measurement-protocol.md) first. For each confirmed finding, attempt N:
1. **Tests**: run the relevant existing tests; if the behaviour is not covered, write characterisation tests that pin the CURRENT outputs (golden values computed from the current code, plus empty/boundary/ordering/error cases). Record real pass/fail.
2. **Workload**: reuse a benchmark or write `.greenskill/bench_<name>.*` with fixed input that exercises the code and prints a result digest; for network/DB targets, count requests/queries on a local mock and write them to `GREENSKILL_METRICS_FILE`. Never hit production or third-party services without permission.
3. **Baseline**: `python "$SKILL/scripts/snapshot.py" save --attempt N <files>` then
   `python "$SKILL/scripts/measure.py" --label baseline --runs 10 --out .greenskill/baseline-N.json -- <workload>`
4. **Change**: smallest edit that removes the waste, behaviour-preserving (see the reference's *Risks*). Then `snapshot.py applied --attempt N`.
5. **Verify**: build/lint, same tests + characterisation tests (never edit assertions to make them pass).
6. **Re-measure** with the identical command → `.greenskill/candidate-N.json`.
7. **Decide**: `python "$SKILL/scripts/compare.py" --baseline … --candidate … --target <metric> --tests-before pass|fail|not_run --tests-after pass|fail|not_run --finding "<rule>@<file>:<line>" --change "<what>" --out .greenskill/attempt-N.json --ledger .greenskill/ledger.jsonl`
   - `accepted` → keep · `rejected` → `snapshot.py restore --attempt N`, at most one alternative strategy · `needs_review` → show the trade-off, let the user choose · `inconclusive` → restore (neutral changes are reverted) · `unverified` → keep only if the user wants, claim nothing.

### Step 6 — Report
```bash
python "$SKILL/scripts/report.py" --project .greenskill/project.json --findings .greenskill/findings.json \
  --decision .greenskill/attempt-1.json [--decision …] --lang fr|en --out-md GREENSKILL_REPORT.md --out-json .greenskill/report.json
```
In chat, summarise: what was found, what was changed, the before→after table for the target metrics
(with provenance), rejected/inconclusive attempts and why, what could not be measured, remaining findings.

`measure` mode = Steps 1 + workload + measure.py only. `verify` mode = given an existing change: run tests,
measure both versions (stash nothing: measure the current tree, and the previous version from a copy or
`git worktree` of the base commit), then compare.py.

## 3. Rules that are never broken
| Temptation | Reality |
|---|---|
| "The fix is obvious, no need to measure" | Unmeasured wins are how neutral complexity lands. Measure or say "not measured". |
| "Parallelise the calls with Promise.all / WhenAll" | Same number of requests and bytes; latency change only. Remove, dedupe or batch instead. |
| "Wall time dropped 40%, so energy dropped 40%" | Never. Report CPU, memory, I/O separately; energy only from a hardware counter. |
| "Tests fail, I'll adjust the assertion" | That is a behaviour change → reject, or ask the developer explicitly. |
| "It didn't help much but doesn't hurt" | Neutral = revert. |
| "Cache it" | Only if expensive *and* reused; define key, bound, expiry; memory goes up. |
| "Undo with git checkout / stash" | Never: it can destroy the developer's work. Use snapshot.py restore. |

- Never fabricate numbers, test results or CO₂ figures; unavailable metrics stay "unavailable".
- Never install dependencies, run migrations or execute code with external side effects without asking.
- At most ~5 optimisation attempts per session unless the user asks for more.
- GreenSkill should itself be frugal: scan only the requested scope, load one reference at a time, reuse `.greenskill/` artefacts instead of re-running scans.
