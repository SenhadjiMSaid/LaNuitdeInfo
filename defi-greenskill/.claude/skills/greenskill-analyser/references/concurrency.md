# Concurrency

Load when findings involve polling, threads, async, parallelism, timers.

**Faster is not greener.** Parallelism usually reduces wall time while *keeping or increasing* total CPU time (coordination overhead, contention, more cores powered). Always compare `cpu_total_s`, not only `wall_time_s`.

## Polling and busy waiting
**Problem.** `while (!done) { check(); Thread.Sleep(100); }`, `while True: ...; time.sleep(1)`, spin loops without sleep (100% of a core), `setInterval` polling.
**Recognise.** `gs-cs-sleep-polling`, `gs-py-sleep-polling`, `gs-js-polling-interval`.
**Fix.** Block on the event instead: `SemaphoreSlim`/`Channel`/`TaskCompletionSource`, `threading.Event().wait()`, `queue.get()`, `asyncio.Event`, `FileSystemWatcher`/`watchdog`, webhooks/push. If polling is unavoidable: exponential back-off, jitter, a stop condition, longer intervals.

## Unbounded parallelism
`Promise.all(hugeArray.map(fetch))`, `Parallel.ForEach` without `MaxDegreeOfParallelism`, one thread per item: saturates sockets/connection pools, triggers rate limits (HTTP 429 → retries → more traffic), spikes memory. Bound it (p-limit, `SemaphoreSlim`, `ThreadPoolExecutor(max_workers=…)`), and first ask whether the calls can be removed or batched (network.md).

## Repeated pool creation
Creating a thread pool / executor / process pool per call pays start-up cost each time: create once and reuse.

## Blocking in async contexts
Sync-over-async (`.Result`, `.Wait()`), synchronous file/network calls on the Node event loop or in `async def` (without `run_in_executor`): threads blocked, more threads spawned, latency spikes. Use the async APIs end to end.

## Synchronisation
Coarse locks around I/O, lock contention in hot loops: shrink critical sections, use concurrent collections or per-thread accumulation then merge.

## Measure
`cpu_total_s` vs `wall_time_s` from `measure.py` exposes the trade-off: a change that halves wall time but increases CPU time is a latency win, not a resource win: the gate will report the CPU regression.
