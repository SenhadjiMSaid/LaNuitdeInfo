# Memory

Load when a finding's category is `memory` or the user mentions RAM, allocations, GC, leaks, OOM.

Memory matters for energy too: more allocations mean more garbage-collection CPU, larger heaps need bigger machines, and swapping multiplies I/O.

## Avoid intermediate collections
**Problem.** Materialising lists only to iterate or reduce them once: `sum([x for x in xs])`, `any([...])` (also loses short-circuit), `.ToList()` in the middle of a LINQ chain, `.collect::<Vec<_>>()` followed by another iteration, `arr.map(...).filter(...).reduce(...)` over huge arrays.
**Recognise.** `gs-py-materialized-reduction`, `gs-cs-materialize-then-query`.
**Fix.** Generators/iterators/LINQ deferred execution; single-pass loops for very large arrays.
**Risk.** Lazy sequences are re-evaluated on each enumeration (C# `IEnumerable` enumerated twice runs the query twice): materialise exactly once if it is reused.

## Accumulating copies
Growing an immutable/contiguous structure by re-creating it each iteration (`pd.concat`/`np.append` in a loop, PHP `array_merge($acc, …)`, JS `[...acc, x]`) allocates n buffers of increasing size: O(n²) bytes allocated and copied, peak memory ≈ 2× the final size at the last step, heavy GC. Collect parts in a list and combine **once**, or preallocate. Full guidance: cpu-and-algorithms.md#accumulating-copies.

## Loading whole files or results
Reading entire files (`readlines()`, `File.ReadAllLines`, `fs.readFileSync` on big files) or whole result sets keeps everything in RAM. Stream (see disk-io.md#streaming-instead-of-loading, database.md).

## Unbounded caches and collections
Module-level dicts, static lists, memo tables, event listeners that are never removed grow forever (leak-like). Bound them (`functools.lru_cache(maxsize=...)`, `MemoryCache` with size limits, LRU maps) and define eviction. Remove listeners/subscriptions on teardown (frontend).

## Unnecessary copies
Pass large structures by reference (`const T&` in C++, `Span<T>`/`ReadOnlySpan<T>`/`Memory<T>` in C#, slices in Go), avoid `[...arr]`/`list(x)` copies made "just in case", avoid `Substring` in parsing hot paths (use spans).

## Pre-sizing
Growing collections double their buffer repeatedly; when the final size is known, pre-size (`new List<T>(n)`, `new StringBuilder(n)`, `make([]T, 0, n)`, `ArrayList(n)`). Over-estimating wastes memory: use a real bound.

## Trade-off reminder
Many CPU optimisations spend memory (indexes, caches, sieves, memo tables). GreenSkill's gate returns `needs_review` when CPU improves but memory regresses beyond its budget (see the `tradeoff-memory` demo). State both numbers and let the developer decide.

## Measure
`peak_rss_mb` (OS peak working set / max RSS) and `peak_tree_commit_mb` (Windows) from `measure.py`; for allocation detail use language tools: `tracemalloc`/`memray` (Python), `dotnet-counters`/BenchmarkDotNet `[MemoryDiagnoser]` (.NET), `--inspect` heap snapshots (Node), JFR (Java). RSS includes runtime overhead: do not attribute all of it to the changed code.
