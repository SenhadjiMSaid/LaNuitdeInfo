# CPU & algorithms

Load when a finding's category is `cpu`, or when semantic review suspects wasted computation.
Each section: problem → how to recognise → fix → trade-offs/risks → how to measure.

## String building in loops
**Problem.** Strings are immutable in C#, Java, Python, JS, Go. `s += x` in a loop allocates a new string and copies all previous characters: O(n²) bytes copied plus garbage-collection pressure. This is the challenge's flagship C# example.
**Recognise.** `+=` / `s = s + …` on a string inside a loop body (rules `gs-cs-/gs-java-/gs-py-string-concat-in-loop`). Also in recursive builders and `.Aggregate((a, b) => a + b)`.
**Fix.**
- C#: `StringBuilder` (pre-size when the length is predictable: `new StringBuilder(capacity)`), append `char` instead of 1-char strings (`Append(';')`), or `string.Join` / `string.Concat` over a sequence.
- Java: one `StringBuilder` declared before the loop; `StringJoiner` / `String.join` / `Collectors.joining`.
- Python: collect into a list and `"".join(parts)` once, or `io.StringIO`. CPython sometimes resizes in place, but that is an implementation detail (not on PyPy, not when another reference to the string exists).
- JS: engines use ropes, so `+=` is usually cheap; flatten once at the end (`parts.join("")`) only when profiling shows it. Never `innerHTML +=` in a loop (see frontend.md).
**Exceptions.** A loop with a few iterations; concatenating 2–4 fixed strings (interpolation is fine).
**Risks.** Separators, trailing newline, culture-sensitive formatting (`ToString("F2", CultureInfo.InvariantCulture)` must stay identical).
**Measure.** CPU time + peak memory on a workload with ≥10⁴ iterations. Expect the gap to grow quadratically with size.

## Linear lookups in loops
**Problem.** `x in list`, `list.Contains(x)`, `array.includes(x)`, `in_array()`, `find(...)` inside a loop over m items → O(n·m) comparisons.
**Recognise.** Rules `gs-py-list-membership-in-loop`, `gs-js-linear-search-in-loop`, `gs-php-linear-search-in-loop`; semantically: any nested iteration that matches items by key ("join in memory").
**Fix.** Build an index once before the loop: `set`/`HashSet`/`Set` for membership, `dict`/`Dictionary`/`Map` keyed by id for lookups (`new Map(customers.map(c => [c.id, c]))`), `array_flip` + `isset` in PHP. To deduplicate while keeping order: `dict.fromkeys(xs)` (Python), `new Set(xs)` (JS keeps insertion order), `LinkedHashSet` (Java), `DistinctBy`/`HashSet` + list (C#).
**Trade-offs.** O(m) extra memory for the index; elements must be hashable; equality semantics may differ (`in_array` loose vs `isset` exact keys, `includes` uses SameValueZero, `NaN`).
**Risks.** A plain `set` is unordered: `list(set(xs))` changes output order (see the `rejected-optimisation` demo).
**Measure.** CPU time; gains grow with n·m. Check peak memory for very large indexes.

## Accumulating copies
**Problem.** An accumulator rebuilt by copying on every iteration: `[...acc, x]` / `{...acc, [k]: v}` in `reduce` or a loop (JS/TS), `df = pd.concat([df, row])` / `arr = np.append(arr, v)` (Python), `$all = array_merge($all, $chunk)` (PHP), `list = list.Concat(x).ToList()` (C#). Step i copies i elements → O(n²) time **and** n allocations of growing size (GC pressure). A 10,000-item reduce copies ~50 million elements.
**Recognise.** `gs-js-/gs-ts-accumulating-spread`, `gs-py-array-grow-in-loop`, `gs-php-array-merge-in-loop`.
**Fix.** Mutate a local accumulator (`acc.push(x); return acc`, `acc[k] = v; return acc`), or build in one shot: `Object.fromEntries(items.map(...))`, `new Map(...)`, `items.flatMap(...)`; Python: collect into a list then `pd.concat(frames)` / `pd.DataFrame(rows)` / `np.array(values)` once, or `np.empty(n)` + index assignment; PHP: `$chunks[] = $chunk;` then `array_merge(...$chunks)` once.
**Risks.** Mutating the accumulator is safe only when it was created for the reduce (the initial value literal), not when it is shared state (Redux/React state must stay immutable: build the new object once *outside* the loop instead). PHP `array_merge` renumbers integer keys; pandas `ignore_index` and dtypes must stay identical.
**Measure.** CPU and peak memory at 2 sizes (e.g. 10³ and 10⁴): quadratic code shows ~100× growth for 10× more data.

## Catastrophic regex backtracking
**Problem.** Backtracking engines (JS, Python `re`, Java, .NET default, PHP PCRE) take exponential time on non-matching input when a pattern is ambiguous: nested quantifiers `(a+)+`, `(\w+\s?)*`, `([a-zA-Z]+)*`, overlapping alternations `(a|aa)+`. One 30-character string can pin a CPU core for seconds; in Node it blocks the event loop for every user (ReDoS, CWE-1333).
**Recognise.** `gs-js-/gs-ts-/gs-py-/gs-cs-redos-nested-quantifier` (heuristic, confidence low: a quantified group whose last token is itself quantified). Confirm by timing the pattern on `"a" * n + "!"` for growing n: exponential growth = vulnerable.
**Fix.** Remove the ambiguity (`(a+)+` → `a+`, `(\w+\s?)*` → `[\w\s]*`), anchor and bound input length before matching, use a linear-time engine (RE2 / `re2` npm / `google-re2`, `RegexOptions.NonBacktracking` in .NET 7+) or a match timeout (`new Regex(p, o, TimeSpan.FromMilliseconds(100))`).
**Risks.** The rewrite must accept exactly the same language: keep characterisation tests with matching and non-matching samples.
**Measure.** Wall/CPU time of the match on adversarial inputs of growing length (the workload), not on typical inputs.

## Loop invariants
**Problem.** Work whose result does not change between iterations recomputed every iteration: `for (i = 0; i < items.Count(); i++)` (LINQ `Count()` re-enumerates), `count($a)` in a PHP `for` condition, `len(list(gen))`, a `document.querySelector` with a constant selector, config/JSON parsed in the loop.
**Recognise.** `gs-cs-linq-count-in-loop-condition`, `gs-php-count-in-loop-condition`, `gs-js-dom-query-in-loop`, `gs-cs-file-io-in-loop` (reading the same config file).
**Fix.** Hoist: compute once before the loop and reuse.
**Risk.** Only hoist what is truly invariant: the collection must not be mutated inside the loop, and the call must not have side effects that are relied on.

## Repeated expensive initialisation
**Problem.** Objects whose construction is costly, re-created per iteration or per call: compiled regexes (`new Regex`, `Pattern.compile`, `String.matches` in Java compiles each time), serializers/options (`JsonSerializerOptions` caches reflection metadata per instance), `ObjectMapper`, `HttpClient`, `Random`, crypto providers, ML models.
**Recognise.** `gs-cs-regex-ctor-in-loop`, `gs-cs-expensive-object-in-loop`, `gs-java-regex-in-loop`, `gs-java-expensive-object-in-loop`, `gs-py-regex-compile-in-loop`, `gs-js-regexp-in-loop`.
**Fix.** Create once (static readonly field / module constant / before the loop) and reuse; C# `[GeneratedRegex]`; DI singletons.
**Risks.** Thread safety (`SimpleDateFormat`, `Random` are not thread-safe; `Regex`, `HttpClient`, configured `ObjectMapper`, `JsonSerializerOptions` are); JS regexes with `g`/`y` flags carry `lastIndex` state.

## Filter before sort
**Problem.** `OrderBy(...).Where(...)` sorts every element, including the ones discarded by the filter: O(n log n) instead of O(k log k).
**Recognise.** `gs-cs-orderby-before-where`; same idea in streams (`sorted().filter()`), SQL in application code, JS `sort().filter()`.
**Fix.** `Where(...).OrderBy(...)`. For "top k", use a partial selection (`Take` after `OrderBy` on IQueryable is translated to SQL; in memory use a heap / `PriorityQueue`).
**Risk.** Equivalent only for pure predicates; stable-sort order of ties is preserved either way.

## Existence checks
**Problem.** `Count() > 0` enumerates everything (or runs `COUNT(*)` in SQL) to answer "is there at least one?".
**Fix.** `Any()` (stops at the first element; `EXISTS` in SQL), or the `Count`/`Length` property when the collection already knows its size. Python: `any(...)` with a generator, not `len([...]) > 0`.

## Vectorise DataFrames
**Problem.** `df.iterrows()` builds a Series per row (slow, upcasts dtypes); `apply(axis=1)` is a Python loop.
**Fix.** Column operations (`df.a * df.b`), boolean masks, `merge`, `groupby().agg`, `np.where`; at worst `itertuples()`.
**Risk.** NaN handling and dtype differences; compare outputs with `pd.testing.assert_frame_equal`.

## Redundant serialisation
**Problem.** Serialising then deserialising in-process: `JSON.parse(JSON.stringify(x))` deep clones, round-tripping DTOs through JSON between layers, re-parsing the same payload in several places.
**Fix.** `structuredClone(x)`, a shallow copy when depth is not needed, parse once and pass objects.
**Risk.** Semantics differ for `Date`, `undefined`, `Map`, class instances, functions.

## Algorithmic complexity in general (semantic review)
Static rules cannot see everything. During review look for: nested loops over the same collection (pairwise comparisons), repeated sorting inside loops, recursion without memoisation on overlapping sub-problems, recomputing aggregates that could be maintained incrementally, `O(n)` operations on hot paths (`list.pop(0)`, `list.insert(0, x)` → `collections.deque`; `Array.shift()` in loops). Always state the complexity before and after, and measure on a realistic size: an O(n²) loop over 20 items is not worth touching.
