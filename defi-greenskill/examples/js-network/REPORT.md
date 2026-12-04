# GreenSkill evidence report

_2026-12-04 04:43 — greenskill 1.0.0_

## Executive summary

- 1 static candidate(s) — network: 1
- Attempts by verdict: ✅ accepted 1
- ✅ **gs-js-http-in-loop @ cart.js:7**: http_requests 2,000 → 1 (**-99.95%**, instrumented)

## Prioritised findings (static candidates)

| # | Priority | Rule | Location | Status |
|---|---:|---|---|---|
| 1 | 2.1 | `gs-js-http-in-loop` | `cart.js:7` | detected |

## Optimisation attempts

### 1. ✅ gs-js-http-in-loop @ cart.js:7 — **ACCEPTED**

- Change: dedupe product ids + one batch request /products?ids=
- Workload: `D:\program inst\node.js\node.EXE bench.js`
- Runs: 10 vs 10 (target: http_requests; min effect 5%)
- Machine: Windows 11, 16 CPUs, Python 3.13.5
- Functional checks: tests before=pass, after=pass, stdout identical=True, exit codes={'baseline': [0], 'candidate': [0]}

| Metric | Before (median) | After (median) | Change | 95% CI of ratio | Provenance |
|---|---:|---:|---:|---|---|
| wall_time_s | 795.9 ms | 96.4 ms | -87.9% ✔ | [0.113, 0.127] | measured |
| cpu_user_s | 750.0 ms | 70.3 ms | -90.6% ✔ | [0.062, 0.109] | measured |
| cpu_system_s | 382.8 ms | 31.2 ms | -91.8% ✔ | [0.041, 0.091] | measured |
| cpu_total_s | 1.156 s | 93.8 ms | -91.9% ✔ | [0.063, 0.103] | measured |
| peak_rss_mb | 92.0 MiB | 41.7 MiB | -54.7% ✔ | [0.451, 0.454] | measured |
| peak_tree_commit_mb | 76.0 MiB | 23.6 MiB | -69.0% ✔ | [0.308, 0.313] | measured |
| io_read_ops | 8 | 8 | +0.0% | n/a | measured |
| io_write_ops | 2 | 2 | +0.0% | n/a | measured |
| io_read_mb | 0.0 MiB | 0.0 MiB | +14.2% | n/a | measured |
| io_write_mb | 0.0 MiB | 0.0 MiB | -4.2% | n/a | measured |
| **http_requests** | 2,000 | 1 | -99.95% ✔ | [0.001, 0.001] | instrumented |
| http_response_bytes | 518,298 | 31,219 | -94.0% ✔ | [0.060, 0.060] | instrumented |

**Rationale:**

- target improved: http_requests -100.0%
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

- `C:\Users\oussa\Desktop\greencode\examples\js-network\.greenskill\baseline-1.json` vs `C:\Users\oussa\Desktop\greencode\examples\js-network\.greenskill\candidate-1.json` → `python scripts/compare.py --baseline C:\Users\oussa\Desktop\greencode\examples\js-network\.greenskill\baseline-1.json --candidate C:\Users\oussa\Desktop\greencode\examples\js-network\.greenskill\candidate-1.json --target http_requests`
