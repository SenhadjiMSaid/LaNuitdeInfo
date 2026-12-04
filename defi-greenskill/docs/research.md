# Research notes and decisions

What was verified before building GreenSkill, and why each decision was taken. Sources were read
directly (repository files, official docs); claims from AI-generated research drafts were re-checked
and several were corrected (see the end).

## Official challenge (nuitdelinfo.com, défi GreenSkill, Salvia Développement)
- Build one or more Claude *skills* that detect **and fix** code structures wasting resources (memory, CPU, I/O…).
- Examples given: C# string concatenation in loops instead of `StringBuilder`; repeated web-service calls in loops.
- Activation: natural request « réduis la consommation de [telle portion de code] » or explicit `/greenskill-analyser`.
- The skill must detect and fix structures **in the code developed for the national subject** → GreenSkill is generic (language-agnostic workflow + 6 rule packs) so it applies to whatever stack that code uses.
- No scoring grid, submission format or deadline is published on the page.

## Agent Skills format (agentskills.io/specification, code.claude.com/docs/en/skills)
- `SKILL.md` with YAML frontmatter; `name` ≤ 64 chars, lowercase/digits/hyphens, must match the folder; `description` ≤ 1024 chars, says *what* and *when*.
- Portable fields: `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`. Claude-Code-only fields (`argument-hint`, `context`, …) make claude.ai uploads fail → **GreenSkill uses portable fields only** and still receives slash arguments (`$ARGUMENTS`).
- Progressive disclosure: metadata (~100 tokens) always loaded; body (< 5000 tokens, < 500 lines) on activation; references/scripts on demand, one level deep → SKILL.md is a 135-line router; knowledge lives in 11 reference files; deterministic logic lives in scripts (executed, not loaded).
- Validated with the reference validator `skills-ref` (`agentskills validate` → "Valid skill").

## Similar skills studied
| Repository | License | Kept |
|---|---|---|
| addyosmani/agent-skills · performance-optimization | MIT | measure → identify → fix → verify → guard; "a fix is a hypothesis until re-measured"; "neutral is a revert"; rationalisation table |
| wieslawsoltes/Performance-Skill (.NET) | MIT | evidence before implementation; reject invalid conclusions (e.g. single-run claims) |
| PaulPerigault/design-system · encre-greenops | MIT | never "green" without measurement and method; report *unknown* instead of zero; label estimates with model/version |
| hrzjanati/skills · performance-optimization | none found | thin; only "report what changed + residual risks" |
None of them combines automated detection, measurement, behavioural verification and an accept/reject decision: that loop is GreenSkill's contribution.

## Static analysis engine: ast-grep (MIT) — chosen
- Tree-sitter based structural matching, YAML rules with relational operators (`inside`, `has`, `follows`), metavariables unified across sub-rules (used to tie `s += …` to a `string s` declaration), utility rules (`matches:`), built-in `ast-grep test`, JSON output with metadata. Single binary, installable via npm/pip/cargo, fast.
- Verified behaviours that shaped the rules: `inside: {field: body}` restricts to loop bodies (excludes `foreach (var x in await GetAll())` headers); C# generic calls appear as `Name<T>` in the `name` field; in TSX, `await x.get<T>()` parses as a call whose callee is an `await_expression`.
- Alternatives: Semgrep (LGPL-2.1 engine, heavier, rules registry licensing varies) and SonarQube + creedengo plugins (GPL-3.0, server required) were rejected for the default path; Roslyn analyzers are excellent for C# but single-language.

## Green rule catalogue: creedengo (GPL-3.0) — concepts only
Relevant rule ideas: GCI69 loop-invariant calls in loop conditions, GCI72 SQL in loops, GCI75 string concatenation in loops (C#), GCI91 filter before sort, GCI3 collection size in loop condition, GCI77 `Pattern.compile` in non-static context, GCI105 Python string concatenation. Because the plugins are GPL-3.0, GreenSkill rules are written from scratch and only cite the concept id.

## Measurement
- **Decision: own stdlib runner with exact OS accounting** instead of polling: Windows Job Objects give total user/kernel CPU, I/O counters and peak commit for the whole process tree; POSIX `wait4` gives rusage of the child and its descendants. Polling (psutil) misses short-lived children and the last interval.
- hyperfine (MIT/Apache) measures wall time well but not memory/I/O per run → optional, not required.
- Energy: RAPL (Linux, often root-only) is system-wide; Windows has no unprivileged per-process energy counter. CodeCarbon (MIT) falls back to TDP-based *estimates*. Scaphandre (Apache-2.0), PowerJoular (GPL-3.0), Kepler (Kubernetes) need privileged agents. → GreenSkill reads RAPL when readable and otherwise reports energy as **unavailable**; it never derives energy/CO₂ from time.
- Statistics: medians, IQR, bootstrap 95% CI of the median ratio (seeded, 2000 resamples), minimum effect (5%) and absolute noise floors (e.g. Windows CPU tick ≈ 15.6 ms).

## Corrections to the AI research drafts we were given
- A "zero-server polyglot AST scanner in one Python script" (proposed) would have been regex-level matching → replaced by ast-grep with tested rules.
- "Bounded-concurrency batching" was proposed as the fix for HTTP calls in loops: it keeps the same number of requests → GreenSkill dedupes/batches/removes instead and labels concurrency as latency-only.
- Several licenses were "unconfirmed" or wrong in the drafts; the table in THIRD_PARTY_NOTICES.md lists only verified ones and marks the rest.
- Proposed extras (LLM break-even calculator, Impact-Framework manifests, prompt compression) were dropped: they cannot be backed by measurements in this context.
