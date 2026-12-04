# Known limitations

- **Static rules are syntactic.** They have no type information: a `+=` on a variable declared elsewhere (field, parameter) may be missed; a `.get()` on an object named `client` that is not an HTTP client may match. Every finding is validated by Claude before any change, and rules carry a confidence level.
- **Language coverage.** Deterministic rules: C#, Python, JavaScript, TypeScript/TSX, Java, PHP (49 rules). Other languages (Go, Rust, C/C++, Kotlin, Ruby…) get semantic review only — no deterministic detection is claimed for them.
- **Cross-file problems** (N+1 through repositories, lazy loading) are found by semantic review, not by rules.
- **Measurement scope.** Process-level metrics include runtime start-up; small workloads (< 0.5 s) mostly measure the interpreter. Windows CPU accounting has ~15.6 ms granularity. Peak RSS on Windows is the root process (tree commit is reported separately); on Linux it is the largest process of the waited tree.
- **I/O counters are not disk energy.** Windows counts all file/pipe/device I/O including cache hits; Linux counts only block-layer I/O.
- **Energy/carbon.** Measured only through Linux RAPL when readable (system-wide, not attributed). Otherwise unavailable. No CO₂ figure is ever computed from time.
- **Interleaving.** Baseline and candidate runs are sequential, not interleaved; thermal/background drift is mitigated by warm-up, repetitions and bootstrap CIs, not eliminated. Re-run both if the machine state changed.
- **Correctness.** Passing tests prove preservation only for tested inputs. Characterisation tests are written by Claude and may miss behaviours.
- **Trigger evaluation** depends on the model; results in `tests/triggers/results.json` are from one run on one model version.
- **Frameworks.** No framework-specific rules yet for React re-renders, EF Core lazy loading or Django templates (covered in references, not in rules).
