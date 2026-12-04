# End-to-end run (headless Claude Code, skill only)

**Setup.** A fresh git repository containing only `orders.py` (the inefficient code of the python-lookup demo),
a 2-test `test_orders.py`, and the skill copied to `.claude/skills/greenskill-analyser/`. No hint about the problem.

**Command.**
```bash
claude -p "Réduis la consommation de la fonction active_orders_report dans orders.py" \
  --permission-mode acceptEdits --allowedTools "Skill,Read,Edit,Write,Glob,Grep,Bash(python:*),..."
```

**What the agent did (20 turns, 18 tool calls, ≈ $0.46).**
1. Invoked the `greenskill-analyser` skill from the French request (natural-language trigger).
2. Ran `doctor.py`, `discover.py`, `scan.py` (ast-grep was not reachable on that machine at the time → it said so and fell back to semantic review; the npx fallback has since been fixed and finds both rules on this file).
3. Read the code and tests, ran the tests (pass), snapshot `save`, measured the baseline (10 runs).
4. Attempt 1 — `set` + list/`join`: tests pass, output identical, CPU −94 %, but `compare.py` returned **needs_review**: `peak_tree_commit_mb +10.1 %` (budget 10 %).
5. Attempt 2 — `set` + `io.StringIO`: CPU **1.492 s → 0.078 s (−94.8 %)**, memory within noise, identical output, tests pass → **accepted**.
6. Wrote `GREENSKILL_REPORT.md`, declared energy **unavailable** ("no hardware counter; not derived from time"), committed nothing,
   and warned about a stray `.pyc` file (since fixed: scripts no longer write bytecode).

**Evidence in this folder:** [`e2e-run/orders.diff`](e2e-run/orders.diff) (final change), [`e2e-run/ledger.jsonl`](e2e-run/ledger.jsonl)
(all three compare calls, including the first one with a mistyped metric name → `unverified`; compare.py now lists valid metric
names in that case), [`e2e-run/attempt-1.json`](e2e-run/attempt-1.json), [`e2e-run/attempt-2.json`](e2e-run/attempt-2.json),
[`e2e-run/GREENSKILL_REPORT.md`](e2e-run/GREENSKILL_REPORT.md).

**Why it matters.** The trade-off gate changed the agent's decision: it did not stop at the first "−94 % CPU" result
because a secondary resource regressed beyond its budget, and it found a variant without that cost.
