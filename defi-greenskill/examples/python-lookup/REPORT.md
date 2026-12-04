# GreenSkill evidence report

_2026-12-04 04:43 — greenskill 1.0.0_

## Executive summary

- 2 static candidate(s) — cpu: 2, memory: 1
- Attempts by verdict: ✅ accepted 1
- ✅ **gs-py-list-membership-in-loop + gs-py-string-concat-in-loop @ orders.py:17**: cpu_total_s 1.555 s → 93.8 ms (**-94.0%**, measured)

## Prioritised findings (static candidates)

| # | Priority | Rule | Location | Status |
|---|---:|---|---|---|
| 1 | 2.1 | `gs-py-list-membership-in-loop` | `orders.py:17` | detected |
| 2 | 1.4 | `gs-py-string-concat-in-loop` | `orders.py:18` | detected |

## Optimisation attempts

### 1. ✅ gs-py-list-membership-in-loop + gs-py-string-concat-in-loop @ orders.py:17 — **ACCEPTED**

- Change: list -> set for active ids; parts list + join
- Workload: `D:\Anaconda3\python.exe bench.py`
- Runs: 10 vs 10 (target: cpu_total_s; min effect 5%)
- Machine: Windows 11, 16 CPUs, Python 3.13.5
- Functional checks: tests before=pass, after=pass, stdout identical=True, exit codes={'baseline': [0], 'candidate': [0]}

| Metric | Before (median) | After (median) | Change | 95% CI of ratio | Provenance |
|---|---:|---:|---:|---|---|
| wall_time_s | 1.565 s | 107.5 ms | -93.1% ✔ | [0.065, 0.071] | measured |
| cpu_user_s | 1.508 s | 54.7 ms | -96.4% ✔ | [0.026, 0.043] | measured |
| cpu_system_s | 78.1 ms | 46.9 ms | -40.0% | [0.400, 1.000] | measured |
| **cpu_total_s** | 1.555 s | 93.8 ms | -94.0% ✔ | [0.049, 0.071] | measured |
| peak_rss_mb | 35.8 MiB | 38.2 MiB | +6.8% ✖ | [1.057, 1.080] | measured |
| peak_tree_commit_mb | 28.2 MiB | 30.4 MiB | +7.8% ✖ | [1.064, 1.093] | measured |
| io_read_ops | 71 | 71 | +0.0% | n/a | measured |
| io_write_ops | 1 | 1 | +0.0% | n/a | measured |
| io_read_mb | 0.6 MiB | 0.6 MiB | +0.0% | n/a | measured |
| io_write_mb | 0.0 MiB | 0.0 MiB | +0.0% | n/a | measured |

**Rationale:**

- target improved: cpu_total_s -94.0%
- workload output identical (SHA-256 of stdout)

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

- `C:\Users\oussa\Desktop\greencode\examples\python-lookup\.greenskill\baseline-1.json` vs `C:\Users\oussa\Desktop\greencode\examples\python-lookup\.greenskill\candidate-1.json` → `python scripts/compare.py --baseline C:\Users\oussa\Desktop\greencode\examples\python-lookup\.greenskill\baseline-1.json --candidate C:\Users\oussa\Desktop\greencode\examples\python-lookup\.greenskill\candidate-1.json --target cpu_total_s`
