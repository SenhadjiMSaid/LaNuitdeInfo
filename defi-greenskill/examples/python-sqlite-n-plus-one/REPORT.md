# GreenSkill evidence report

_2026-12-04 04:43 — greenskill 1.0.0_

## Executive summary

- 1 static candidate(s) — database: 1, network: 1
- Attempts by verdict: ✅ accepted 1
- ✅ **gs-py-db-query-in-loop @ report.py:6**: sql_queries 20,001 → 1 (**-99.99%**, instrumented)

## Prioritised findings (static candidates)

| # | Priority | Rule | Location | Status |
|---|---:|---|---|---|
| 1 | 2.1 | `gs-py-db-query-in-loop` | `report.py:6` | detected |

## Optimisation attempts

### 1. ✅ gs-py-db-query-in-loop @ report.py:6 — **ACCEPTED**

- Change: N+1 lookups -> one JOIN filtered in SQL
- Workload: `D:\Anaconda3\python.exe bench.py`
- Runs: 10 vs 10 (target: sql_queries; min effect 5%)
- Machine: Windows 11, 16 CPUs, Python 3.13.5
- Functional checks: tests before=pass, after=pass, stdout identical=True, exit codes={'baseline': [0], 'candidate': [0]}

| Metric | Before (median) | After (median) | Change | 95% CI of ratio | Provenance |
|---|---:|---:|---:|---|---|
| wall_time_s | 198.1 ms | 113.3 ms | -42.8% ✔ | [0.548, 0.597] | measured |
| cpu_user_s | 140.6 ms | 62.5 ms | -55.6% ✔ | [0.333, 0.474] | measured |
| cpu_system_s | 39.1 ms | 31.2 ms | -20.0% | n/a | measured |
| cpu_total_s | 187.5 ms | 101.6 ms | -45.8% ✔ | [0.417, 0.636] | measured |
| peak_rss_mb | 22.5 MiB | 21.6 MiB | -4.1% | n/a | measured |
| peak_tree_commit_mb | 13.0 MiB | 12.9 MiB | -0.7% | n/a | measured |
| io_read_ops | 89 | 89 | +0.0% | n/a | measured |
| io_write_ops | 2 | 2 | +0.0% | n/a | measured |
| io_read_mb | 0.6 MiB | 0.6 MiB | -0.0% | n/a | measured |
| io_write_mb | 0.0 MiB | 0.0 MiB | -7.4% | n/a | measured |
| **sql_queries** | 20,001 | 1 | -99.99% ✔ | [0.000, 0.000] | instrumented |

**Rationale:**

- target improved: sql_queries -100.0%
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

- `C:\Users\oussa\Desktop\greencode\examples\python-sqlite-n-plus-one\.greenskill\baseline-1.json` vs `C:\Users\oussa\Desktop\greencode\examples\python-sqlite-n-plus-one\.greenskill\candidate-1.json` → `python scripts/compare.py --baseline C:\Users\oussa\Desktop\greencode\examples\python-sqlite-n-plus-one\.greenskill\baseline-1.json --candidate C:\Users\oussa\Desktop\greencode\examples\python-sqlite-n-plus-one\.greenskill\candidate-1.json --target sql_queries`
