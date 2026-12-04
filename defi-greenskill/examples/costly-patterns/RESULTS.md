# Costly patterns from web research — measured

Each case: characterisation test (before output at small sizes = spec) + `measure.py` (5 runs + 1 warm-up per side) + `compare.py`.

| Case | Rule | Change | Target | CPU total | Peak memory | Verdict |
|---|---|---|---|---|---|---|
| spread | `gs-js-accumulating-spread` | JS reduce with {...acc} / [...acc] (6,000 products) -> mutate the reduce-owned accumulator / map | cpu_total_s: 5.61 s → 47 ms (-99.2%) | 5.61 s → 47 ms (-99.2%) | 96.2 MiB → 36.4 MiB (-62.2%) | **ACCEPTED** |
| effect | `gs-js-effect-without-deps` | React useEffect without deps, card re-rendered 300x while typing -> deps [id] + stale-response guard | http_requests: 302 → 1 (-99.7%) | 78 ms → 94 ms (+20.0%) | 39.6 MiB → 39.0 MiB (-1.4%) | **ACCEPTED** |
| redos-js | `gs-js-redos-nested-quantifier` | JS /^(\w+\s?)*$/ on one crafted 29-char input -> equivalent unambiguous regex | cpu_total_s: 1.80 s → 31 ms (-98.3%) | 1.80 s → 31 ms (-98.3%) | 29.7 MiB → 29.7 MiB (-0.1%) | **ACCEPTED** |
| pandas | `gs-py-array-grow-in-loop` | pd.concat + np.append per row (3,000 rows) -> build the DataFrame/array once | cpu_total_s: 1.53 s → 516 ms (-66.3%) | 1.53 s → 516 ms (-66.3%) | 83.8 MiB → 83.4 MiB (-0.5%) | **ACCEPTED** |
| redos-py | `gs-py-redos-nested-quantifier` | Python re r'^(\w+\s?)*$' on one crafted 25-char input -> equivalent unambiguous regex | cpu_total_s: 1.64 s → 31 ms (-98.1%) | 1.64 s → 31 ms (-98.1%) | 13.1 MiB → 13.1 MiB (+0.3%) | **ACCEPTED** |
| merge | `gs-php-array-merge-in-loop` | PHP array_merge($all, $page) per page (2,000 pages) -> collect then array_merge(...$chunks) | cpu_total_s: 641 ms → 47 ms (-92.7%) | 641 ms → 47 ms (-92.7%) | 54.6 MiB → 55.9 MiB (+2.3%) | **ACCEPTED** |
| cs-linear | `gs-cs-linear-search-in-loop` | C# blockedCustomers.Any(c => c.Id == id) per order (40,000 x 4,000) -> HashSet built once | cpu_total_s: 906 ms → 47 ms (-94.8%) | 906 ms → 47 ms (-94.8%) | 29.9 MiB → 24.4 MiB (-18.5%) | **ACCEPTED** |
| cs-redos | `gs-cs-redos-nested-quantifier` | C# new Regex(@"^(\w+\s?)*$") on one crafted 27-char input -> equivalent unambiguous regex | cpu_total_s: 5.03 s → 47 ms (-99.1%) | 5.03 s → 47 ms (-99.1%) | 22.6 MiB → 22.5 MiB (-0.6%) | **ACCEPTED** |
