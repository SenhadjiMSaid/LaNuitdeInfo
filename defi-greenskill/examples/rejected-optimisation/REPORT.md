# GreenSkill evidence report

_2026-12-04 04:45 — greenskill 1.0.0_

## Executive summary

- 1 static candidate(s) — cpu: 1
- Attempts by verdict: ❌ rejected 1, ✅ accepted 1
- ✅ **gs-py-list-membership-in-loop @ tags.py:5 (attempt 2)**: cpu_total_s 2.234 s → 46.9 ms (**-97.9%**, measured)

## Prioritised findings (static candidates)

| # | Priority | Rule | Location | Status |
|---|---:|---|---|---|
| 1 | 2.1 | `gs-py-list-membership-in-loop` | `tags.py:5` | detected |

## Optimisation attempts

### 1. ❌ gs-py-list-membership-in-loop @ tags.py:5 (attempt 1) — **REJECTED**

- Change: list(set(tags))
- Workload: `D:\Anaconda3\python.exe bench.py`
- Runs: 10 vs 10 (target: cpu_total_s; min effect 5%)
- Machine: Windows 11, 16 CPUs, Python 3.13.5
- Functional checks: tests before=pass, after=fail, stdout identical=False, exit codes={'baseline': [0], 'candidate': [0]}

| Metric | Before (median) | After (median) | Change | 95% CI of ratio | Provenance |
|---|---:|---:|---:|---|---|
| wall_time_s | 2.248 s | 64.7 ms | -97.1% ✔ | [0.028, 0.030] | measured |
| cpu_user_s | 2.141 s | 31.2 ms | -98.5% ✔ | [0.007, 0.018] | measured |
| cpu_system_s | 78.1 ms | 31.2 ms | -60.0% ✔ | [0.176, 0.571] | measured |
| **cpu_total_s** | 2.250 s | 62.5 ms | -97.2% ✔ | [0.021, 0.028] | measured |
| peak_rss_mb | 19.3 MiB | 19.4 MiB | +0.6% | n/a | measured |
| peak_tree_commit_mb | 11.5 MiB | 11.6 MiB | +1.0% | n/a | measured |
| io_read_ops | 71 | 71 | +0.0% | n/a | measured |
| io_write_ops | 1 | 1 | +0.0% | n/a | measured |
| io_read_mb | 0.6 MiB | 0.6 MiB | -0.0% | n/a | measured |
| io_write_mb | 0.0 MiB | 0.0 MiB | +4.0% | n/a | measured |

**Rationale:**

- tests pass on the baseline but FAIL on the candidate (functional regression)
- workload stdout differs between baseline and candidate (behaviour changed)

### 2. ✅ gs-py-list-membership-in-loop @ tags.py:5 (attempt 2) — **ACCEPTED**

- Change: list(dict.fromkeys(tags))
- Workload: `D:\Anaconda3\python.exe bench.py`
- Runs: 10 vs 10 (target: cpu_total_s; min effect 5%)
- Machine: Windows 11, 16 CPUs, Python 3.13.5
- Functional checks: tests before=pass, after=pass, stdout identical=True, exit codes={'baseline': [0], 'candidate': [0]}

| Metric | Before (median) | After (median) | Change | 95% CI of ratio | Provenance |
|---|---:|---:|---:|---|---|
| wall_time_s | 2.236 s | 65.1 ms | -97.1% ✔ | [0.028, 0.031] | measured |
| cpu_user_s | 2.102 s | 23.4 ms | -98.9% ✔ | [0.007, 0.015] | measured |
| cpu_system_s | 125.0 ms | 31.2 ms | -75.0% ✔ | [0.111, 0.667] | measured |
| **cpu_total_s** | 2.234 s | 46.9 ms | -97.9% ✔ | [0.017, 0.028] | measured |
| peak_rss_mb | 19.2 MiB | 19.5 MiB | +1.3% | n/a | measured |
| peak_tree_commit_mb | 11.4 MiB | 11.7 MiB | +2.5% | n/a | measured |
| io_read_ops | 71 | 71 | +0.0% | n/a | measured |
| io_write_ops | 1 | 1 | +0.0% | n/a | measured |
| io_read_mb | 0.6 MiB | 0.6 MiB | -0.0% | n/a | measured |
| io_write_mb | 0.0 MiB | 0.0 MiB | +0.0% | n/a | measured |

**Rationale:**

- target improved: cpu_total_s -97.9%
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

- `C:\Users\oussa\Desktop\greencode\examples\rejected-optimisation\.greenskill\baseline-1.json` vs `C:\Users\oussa\Desktop\greencode\examples\rejected-optimisation\.greenskill\candidate-1.json` → `python scripts/compare.py --baseline C:\Users\oussa\Desktop\greencode\examples\rejected-optimisation\.greenskill\baseline-1.json --candidate C:\Users\oussa\Desktop\greencode\examples\rejected-optimisation\.greenskill\candidate-1.json --target cpu_total_s`
- `C:\Users\oussa\Desktop\greencode\examples\rejected-optimisation\.greenskill\baseline-2.json` vs `C:\Users\oussa\Desktop\greencode\examples\rejected-optimisation\.greenskill\candidate-2.json` → `python scripts/compare.py --baseline C:\Users\oussa\Desktop\greencode\examples\rejected-optimisation\.greenskill\baseline-2.json --candidate C:\Users\oussa\Desktop\greencode\examples\rejected-optimisation\.greenskill\candidate-2.json --target cpu_total_s`
