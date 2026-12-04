# Measurement protocol

Load before measuring anything (optimize / measure / verify modes).

## 1. Build a workload
A workload is a **command** that exercises the code path under change with **fixed, deterministic input**, exits 0 and prints a summary of its result (counts + a hash of the output) on stdout.
- Prefer an existing benchmark (`benchmark*`, `bench/`, BenchmarkDotNet, pytest-benchmark, JMH, `go test -bench`) or a test that drives the hot path.
- Otherwise write a small driver in the workspace, e.g. `.greenskill/bench_<name>.py`, that imports the target function, builds fixed data (no randomness, or a fixed seed), calls the function, prints `rows=… sha=…`. Same command for baseline and candidate.
- Size it so one run takes ≥ 0.5 s when the code under test is CPU-bound (start-up time otherwise dominates; Windows CPU accounting ticks every ~15.6 ms). For count metrics (requests, queries) size does not matter.
- Network/database: use local fixtures only (in-process mock server, SQLite, a test container already present). **Never** benchmark against production or third-party services without the user's explicit permission.
- Compiled languages: build in Release/optimised mode first; measure the built artifact (`dotnet bin/Release/.../App.dll`, `java -jar`, the binary), not `dotnet run`/`mvn exec` which include build time.

## 2. Instrument application-level counts (when the target is network/DB/IO)
Each run receives `GREENSKILL_METRICS_FILE`. The workload may write a JSON object of numbers there:
```python
import json, os
if p := os.environ.get("GREENSKILL_METRICS_FILE"):
    json.dump({"http_requests": api.count, "sql_queries": n_queries, "http_response_bytes": nbytes}, open(p, "w"))
```
Count at the ground truth: the mock server, the DB driver's trace hook (`sqlite3.set_trace_callback`, SQLAlchemy events, EF Core interceptors), or an HTTP client hook. Such metrics are labelled `instrumented`.

## 3. Run baseline and candidate the same way
```bash
python "$SKILL/scripts/measure.py" --label baseline  --runs 10 --warmup 1 --out .greenskill/baseline.json  -- python .greenskill/bench_x.py
# ...apply the change...
python "$SKILL/scripts/measure.py" --label candidate --runs 10 --warmup 1 --out .greenskill/candidate.json -- python .greenskill/bench_x.py
```
- ≥ 5 runs per side (10 recommended); keep warm-up ≥ 1 (JIT, disk cache).
- Same machine, same power state (on battery? `environment.on_battery`), close heavy applications; do not run other benchmarks in parallel.
- `measure.py` aborts on a non-zero exit code or timeout (pass `--allow-failure` only for measuring failing programs deliberately).
- For long-running services: measure a client script that drives N requests against a locally started instance; or measure the server process with a fixed request script.

## 4. What is measured, and how (provenance)
| Metric | Windows | Linux / macOS | Provenance |
|---|---|---|---|
| `wall_time_s` | perf_counter | perf_counter | measured |
| `cpu_user_s`, `cpu_system_s`, `cpu_total_s` | Job Object accounting, whole process tree | `wait4` rusage (child + waited descendants) | measured |
| `peak_rss_mb` | PeakWorkingSetSize of the root process | `ru_maxrss` (largest process) | measured |
| `peak_tree_commit_mb` | Job Object peak private commit, whole tree | — | measured |
| `io_*` | Job Object I/O counters (files, pipes, devices; cache hits included) | `ru_inblock/oublock` (block layer only) | measured |
| `energy_pkg_j` | unavailable | RAPL package counter **system-wide** if readable | measured (not attributed) |
| custom (`http_requests`, `sql_queries`, …) | GREENSKILL_METRICS_FILE | same | instrumented |

## 5. Compare and decide
```bash
python "$SKILL/scripts/compare.py" --baseline .greenskill/baseline.json --candidate .greenskill/candidate.json \
   --target cpu_total_s --tests-before pass --tests-after pass \
   --finding "<rule>@<file>:<line>" --change "<one line>" --out .greenskill/attempt-1.json --ledger .greenskill/ledger.jsonl
```
- `--target` = the resource the change is meant to reduce (`cpu_total_s`, `peak_rss_mb`, `http_requests`, `sql_queries`, `io_write_ops`…). Repeatable.
- Significance: bootstrap 95% CI of the ratio of medians excludes 1 **and** the change ≥ `--min-effect` (5%) **and** above an absolute noise floor. Identical-per-run instrumented counts need no statistics.
- Budgets: secondary metrics may not regress beyond 5–10% (counts: 0%). Override with `--budget peak_rss_mb=0.25` when the developer accepts a trade-off.
- `--tests-before/--tests-after` must reflect **tests you actually ran** (never assume).

## 6. Energy and carbon: rules
- Never convert time or CPU savings into energy or CO₂ percentages. Report energy only from a hardware counter (RAPL) or an external meter, and say it is system-wide.
- If the user wants CO₂: energy (measured) × grid carbon intensity (state source, region, year) and label the result `estimated`. Otherwise list it as `unavailable` with the reason; `report.py` does this automatically.
- CodeCarbon (MIT) can be used as an optional estimator; label its numbers `estimated` (it uses RAPL where available, TDP-based models otherwise).
