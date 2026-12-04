# GreenSkill evidence report

_2026-12-04 04:47 — greenskill 1.0.0_

## Executive summary

- Attempts by verdict: ⚠️ needs_review 1

## Optimisation attempts

### 1. ⚠️ semantic review: trial division in hot loop — **NEEDS_REVIEW**

- Change: sieve + prefix sums
- Workload: `D:\Anaconda3\python.exe bench.py`
- Runs: 10 vs 10 (target: cpu_total_s; min effect 5%)
- Machine: Windows 11, 16 CPUs, Python 3.13.5
- Functional checks: tests before=pass, after=pass, stdout identical=True, exit codes={'baseline': [0], 'candidate': [0]}

| Metric | Before (median) | After (median) | Change | 95% CI of ratio | Provenance |
|---|---:|---:|---:|---|---|
| wall_time_s | 13.456 s | 342.8 ms | -97.5% ✔ | [0.025, 0.026] | measured |
| cpu_user_s | 12.758 s | 296.9 ms | -97.7% ✔ | [0.021, 0.025] | measured |
| cpu_system_s | 492.2 ms | 39.1 ms | -92.1% ✔ | [0.048, 0.184] | measured |
| **cpu_total_s** | 13.375 s | 335.9 ms | -97.5% ✔ | [0.024, 0.027] | measured |
| peak_rss_mb | 13.3 MiB | 170.0 MiB | +1180.1% ✖ | [12.710, 12.866] | measured |
| peak_tree_commit_mb | 7.0 MiB | 165.3 MiB | +2258.0% ✖ | [23.229, 23.798] | measured |
| io_read_ops | 69 | 69 | +0.0% | n/a | measured |
| io_write_ops | 1 | 1 | +0.0% | n/a | measured |
| io_read_mb | 0.5 MiB | 0.5 MiB | +0.1% | n/a | measured |
| io_write_mb | 0.0 MiB | 0.0 MiB | +0.0% | n/a | measured |

**Rationale:**

- trade-off: peak_rss_mb +1180.1% (budget +10%), peak_tree_commit_mb +2258.0% (budget +10%)

**Secondary-resource regressions (trade-offs):** peak_rss_mb +1180.1%, peak_tree_commit_mb +2258.0%

## Unavailable metrics

- `energy_pkg_j`: no readable RAPL counter (Linux /sys/class/powercap); energy is NOT estimated from time - use an external meter or CodeCarbon if energy figures are required
- `carbon_gco2e`: not computed: requires measured energy plus a documented grid carbon-intensity factor; GreenSkill never converts time into CO2

## Limitations

- Static findings are structural hypotheses; only attempts with measurements carry evidence.
- Measurements apply to the stated workload and machine; production gains may differ.
- Passing tests show behaviour is preserved for the tested inputs, not for all inputs.
- Lower wall time does not imply lower energy; CPU time, memory and I/O are reported separately.
- No energy or carbon figure is derived from time. Energy appears only if a hardware counter was read.

## Reproducibility

- `C:\Users\oussa\Desktop\greencode\examples\tradeoff-memory\.greenskill\baseline-1.json` vs `C:\Users\oussa\Desktop\greencode\examples\tradeoff-memory\.greenskill\candidate-1.json` → `python scripts/compare.py --baseline C:\Users\oussa\Desktop\greencode\examples\tradeoff-memory\.greenskill\baseline-1.json --candidate C:\Users\oussa\Desktop\greencode\examples\tradeoff-memory\.greenskill\candidate-1.json --target cpu_total_s`
