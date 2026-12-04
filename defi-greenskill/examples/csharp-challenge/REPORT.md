# GreenSkill evidence report

_2026-12-04 04:44 — greenskill 1.0.0_

## Executive summary

- 3 static candidate(s) — network: 2, cpu: 1, memory: 1
- Attempts by verdict: ✅ accepted 2
- ✅ **gs-cs-string-concat-in-loop @ Before.cs:13**: cpu_total_s 2.836 s → 78.1 ms (**-97.2%**, measured)
- ✅ **gs-cs-http-in-loop + gs-cs-httpclient-per-call @ Before.cs:24**: http_requests 1,000 → 1 (**-99.90%**, instrumented)

## Prioritised findings (static candidates)

| # | Priority | Rule | Location | Status |
|---|---:|---|---|---|
| 1 | 3.0 | `gs-cs-string-concat-in-loop` | `Before.cs:13` | detected |
| 2 | 2.1 | `gs-cs-http-in-loop` | `Before.cs:24` | detected |
| 3 | 2.0 | `gs-cs-httpclient-per-call` | `Before.cs:20` | detected |

## Optimisation attempts

### 1. ✅ gs-cs-string-concat-in-loop @ Before.cs:13 — **ACCEPTED**

- Change: string += in foreach -> pre-sized StringBuilder
- Workload: `C:\Users\oussa\AppData\Local\greenskill-dotnet\sdk\dotnet.exe bin/Release/net8.0/GreenDemo.dll csv`
- Runs: 10 vs 10 (target: cpu_total_s; min effect 5%)
- Machine: Windows 11, 16 CPUs, Python 3.13.5
- Functional checks: tests before=pass, after=pass, stdout identical=True, exit codes={'baseline': [0], 'candidate': [0]}

| Metric | Before (median) | After (median) | Change | 95% CI of ratio | Provenance |
|---|---:|---:|---:|---|---|
| wall_time_s | 1.942 s | 74.0 ms | -96.2% ✔ | [0.036, 0.040] | measured |
| cpu_user_s | 1.609 s | 46.9 ms | -97.1% ✔ | [0.015, 0.041] | measured |
| cpu_system_s | 1.258 s | 31.2 ms | -97.5% ✔ | [0.012, 0.039] | measured |
| **cpu_total_s** | 2.836 s | 78.1 ms | -97.2% ✔ | [0.022, 0.030] | measured |
| peak_rss_mb | 67.0 MiB | 34.5 MiB | -48.5% ✔ | [0.441, 0.530] | measured |
| peak_tree_commit_mb | 51.3 MiB | 17.5 MiB | -65.8% ✔ | [0.279, 0.355] | measured |
| io_read_ops | 31 | 31 | +0.0% | n/a | measured |
| io_write_ops | 2 | 2 | +0.0% | n/a | measured |
| io_read_mb | 0.1 MiB | 0.1 MiB | +0.0% | n/a | measured |
| io_write_mb | 0.0 MiB | 0.0 MiB | +0.0% | n/a | measured |

**Rationale:**

- target improved: cpu_total_s -97.2%
- workload output identical (SHA-256 of stdout)

### 2. ✅ gs-cs-http-in-loop + gs-cs-httpclient-per-call @ Before.cs:24 — **ACCEPTED**

- Change: dedupe ids + one batch call through a shared HttpClient
- Workload: `C:\Users\oussa\AppData\Local\greenskill-dotnet\sdk\dotnet.exe bin/Release/net8.0/GreenDemo.dll http`
- Runs: 10 vs 10 (target: http_requests; min effect 5%)
- Machine: Windows 11, 16 CPUs, Python 3.13.5
- Functional checks: tests before=pass, after=pass, stdout identical=True, exit codes={'baseline': [0], 'candidate': [0]}

| Metric | Before (median) | After (median) | Change | 95% CI of ratio | Provenance |
|---|---:|---:|---:|---|---|
| wall_time_s | 399.9 ms | 144.9 ms | -63.8% ✔ | [0.340, 0.393] | measured |
| cpu_user_s | 226.6 ms | 85.9 ms | -62.1% ✔ | [0.250, 0.522] | measured |
| cpu_system_s | 265.6 ms | 78.1 ms | -70.6% ✔ | [0.206, 0.414] | measured |
| cpu_total_s | 484.4 ms | 156.2 ms | -67.7% ✔ | [0.288, 0.373] | measured |
| peak_rss_mb | 46.6 MiB | 38.5 MiB | -17.3% ✔ | [0.818, 0.835] | measured |
| peak_tree_commit_mb | 18.4 MiB | 10.0 MiB | -45.7% ✔ | [0.532, 0.546] | measured |
| io_read_ops | 31 | 31 | +0.0% | n/a | measured |
| io_write_ops | 3 | 3 | +0.0% | n/a | measured |
| io_read_mb | 0.1 MiB | 0.1 MiB | +0.0% | n/a | measured |
| io_write_mb | 0.0 MiB | 0.0 MiB | -6.2% | n/a | measured |
| **http_requests** | 1,000 | 1 | -99.90% ✔ | [0.001, 0.001] | instrumented |
| http_response_bytes | 23,011 | 3,603 | -84.3% ✔ | [0.157, 0.157] | instrumented |

**Rationale:**

- target improved: http_requests -99.9%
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

- `C:\Users\oussa\Desktop\greencode\examples\csharp-challenge\.greenskill\baseline-1.json` vs `C:\Users\oussa\Desktop\greencode\examples\csharp-challenge\.greenskill\candidate-1.json` → `python scripts/compare.py --baseline C:\Users\oussa\Desktop\greencode\examples\csharp-challenge\.greenskill\baseline-1.json --candidate C:\Users\oussa\Desktop\greencode\examples\csharp-challenge\.greenskill\candidate-1.json --target cpu_total_s`
- `C:\Users\oussa\Desktop\greencode\examples\csharp-challenge\.greenskill\baseline-2.json` vs `C:\Users\oussa\Desktop\greencode\examples\csharp-challenge\.greenskill\candidate-2.json` → `python scripts/compare.py --baseline C:\Users\oussa\Desktop\greencode\examples\csharp-challenge\.greenskill\baseline-2.json --candidate C:\Users\oussa\Desktop\greencode\examples\csharp-challenge\.greenskill\candidate-2.json --target http_requests`
