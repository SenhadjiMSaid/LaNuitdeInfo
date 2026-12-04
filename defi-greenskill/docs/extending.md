# Extending GreenSkill

## Add a rule
1. Create `rules/<lang>/gs-<lang>-<what>.yml` in the skill folder:
   ```yaml
   id: gs-py-example
   language: python
   severity: warning            # error | warning | info | hint
   message: "One-line description of the waste."
   note: |
     How to fix it, and when NOT to.
   url: references/cpu-and-algorithms.md#an-existing-heading   # must resolve (tests check it)
   metadata:
     category: cpu              # cpu, memory, network, database, disk-io, frontend (comma-separated)
     impact: high               # high | medium | low
     confidence: medium         # high | medium | low
     concept: GreenSkill original
   rule:
     matches: py-in-loop        # reuse the loop-context utility of the language
     pattern: something($$$)
   ```
   Inspect node kinds with `ast-grep run -l <lang> -p '<code>' --debug-query=ast file`.
2. Add `rule-tests/gs-<lang>-<what>-test.yml` with `invalid:` (must match) and `valid:` (must not match) snippets, including the false positives you thought of.
3. Run `ast-grep test -c .claude/skills/greenskill-analyser/sgconfig.yml --skip-snapshot-tests` (or `npx ast-grep …`).
4. JavaScript rules: run `python tools/build_ts_rules.py` to regenerate the TypeScript pack (TS-only cases go in `tools/ts-extra-tests/`).
5. `python tools/build_catalog.py` to refresh `references/rules-catalog.md`, then `python -m pytest tests`.
6. Scan a few real repositories to check the noise level before enabling the rule.

## Add a language
Add a `rules/utils/<lang>-in-loop.yml` utility (loop bodies + iteration callbacks), a `rules/<lang>/` directory listed in `sgconfig.yml`, the language in `tools/build_catalog.py` and `RULE_PACKS` in `scripts/discover.py`.

## Add a metric
Application-level metrics need no code change: the workload writes `{"metric_name": number}` to `$GREENSKILL_METRICS_FILE`; it is recorded as `instrumented` and can be a `--target` in `compare.py`. OS-level metrics go in `METRIC_INFO` (measure.py) and, if needed, `DEFAULT_BUDGETS`/`ABS_FLOOR` (compare.py).

## Add knowledge
Add a section to the relevant `references/*.md` file using the pattern *Problem → Recognise → Fix → Exceptions/Risks → Measure*, and route to it from the SKILL.md table if it is a new file.
