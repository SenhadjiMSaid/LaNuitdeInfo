# Verification protocol

Load before modifying code (optimize mode) and in verify mode.

## Before the change
1. **Find the relevant tests** (discover.py lists test commands; grep for the function name in test folders). Run them once; record pass/fail. If they already fail, record it: you will report it, not fix it silently.
2. **If the changed behaviour is not covered, write characterisation tests first** (in the project's test framework, or a `.greenskill/` script if none). Pin the CURRENT behaviour, even if it looks odd:
   - ordinary input with a golden output (compute the expected value from the current code, don't guess it);
   - empty input; boundary values; duplicates;
   - ordering of results; exact output formatting (separators, trailing newline, number/culture formatting);
   - error paths (which exception/status for missing or invalid items);
   - observable side effects (files written, calls made, rows inserted).
   Run them on the original code: they must pass.
3. **Snapshot the files you will edit:**
   `python "$SKILL/scripts/snapshot.py" save --attempt N path/a.py path/b.py`
4. **Measure the baseline** (measurement-protocol.md).

## The change
- Smallest change that removes the inefficiency; no unrelated refactors, renames, formatting or dependency upgrades.
- Keep public signatures, error types/messages, ordering, cancellation, transactions, resource disposal, thread-safety, security checks.
- Comment the change briefly (`// GreenSkill (<rule-id>): <why>`) only if the project style allows comments.
- Then: `python "$SKILL/scripts/snapshot.py" applied --attempt N`

## After the change
1. Build/compile and lint if the project has them.
2. Run the same tests + characterisation tests. **Never weaken, skip or edit an assertion to make the candidate pass** — a candidate that needs a test change is a behaviour change and needs the developer's explicit approval.
3. Measure the candidate with the identical workload; run `compare.py` with the real test results.
4. Act on the verdict:
   | Verdict | Action |
   |---|---|
   | `accepted` | keep the change |
   | `rejected` | `snapshot.py restore --attempt N`; report why; at most one alternative strategy |
   | `needs_review` | keep or restore according to the developer's choice; show the trade-off numbers |
   | `inconclusive` | restore (a neutral change is maintenance cost for nothing) unless it is a pure readability win the user wants |
   | `unverified` | do not claim a gain; say what could not be run |
5. Every attempt (including rejected ones) goes into the ledger and the report.

## Safety
- Never use `git stash`, `git reset --hard`, `git checkout -- <file>` or similar to undo: they can destroy the developer's own uncommitted work. `snapshot.py restore` only touches files GreenSkill saved and refuses if someone else changed them since.
- Do not install dependencies, run migrations, or execute project code with side effects (emails, payments, external APIs, production databases) without asking.
- Max 2 strategies per finding, max ~5 attempts per session unless the user asks for more: no endless optimisation loops.

## What "verified" means
Tests passing = behaviour preserved **for the tested inputs**. Say exactly which tests ran. Identical stdout hashes across baseline and candidate is additional evidence for the benchmark input only.
