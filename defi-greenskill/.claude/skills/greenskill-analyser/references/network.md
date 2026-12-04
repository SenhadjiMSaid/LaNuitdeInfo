# Network

Load when a finding's category is `network` or the user mentions HTTP/API calls, web services, requests, bandwidth.

**Principle: concurrent requests are not eliminated requests.** `Promise.all`, `Task.WhenAll`, `asyncio.gather`, thread pools, `curl_multi` reduce *latency* but keep the same number of requests, bytes, TLS work and server-side executions, and often *increase* peak load. Never report parallelisation as a resource saving; classify it as a latency change.

## Calls in loops
**Problem.** One HTTP/web-service call per loop iteration (the challenge's second example): N round-trips, N request/response headers, N server executions, often for duplicate keys.
**Recognise.** `gs-cs-http-in-loop`, `gs-py-http-in-loop`, `gs-js-http-in-loop`, `gs-ts-http-in-loop`, `gs-java-http-in-loop`, `gs-php-http-in-loop`; semantically: calls hidden behind a repository/service method invoked from a loop (cross-file: follow the call).
**Fix, in this order of preference:**
1. **Remove** calls whose result is unused or already known.
2. **Deduplicate**: fetch each distinct key once (`new Set(ids)`, `Distinct()`, `set(ids)`), then map results back. Preserves multiplicity semantics if you sum per original line.
3. **Batch**: use an existing bulk endpoint (`/items?ids=1,2,3`, GraphQL, `$batch`). Do not invent an endpoint the server does not have; if none exists, say so and recommend it.
4. **Fetch once and look up locally** when the full collection is small and stable.
5. **Cache** with an explicit lifetime/invalidation (see caching below).
**Preserve.** Result order, error behaviour (a missing item must still fail the same way), partial-failure semantics, auth headers, pagination limits (batch size caps → chunk the ids), idempotency.
**Measure.** Instrumented counts are the ground truth: count requests and response bytes on a local mock server or via an HTTP client hook, and write them to `GREENSKILL_METRICS_FILE` (`{"http_requests": n, "http_response_bytes": b}`). Never send benchmark traffic to real third-party or production services without explicit permission.

## Connection reuse
**Problem.** A new client per call (`new HttpClient()` in a method, `requests.get` without a `Session`, a new `OkHttpClient`/`HttpClient.newHttpClient()` per request) repeats DNS + TCP + TLS handshakes and can exhaust sockets (`TIME_WAIT`).
**Recognise.** `gs-cs-httpclient-per-call`, `gs-java-expensive-object-in-loop`.
**Fix.** One shared client: static/singleton `HttpClient` or `IHttpClientFactory` (C#), `requests.Session()` / `httpx.Client()` (Python), keep-alive agents (Node ≥ 19 has keep-alive by default in `fetch`), a single `HttpClient` (Java 11+).
**Risk.** DNS changes with long-lived clients in .NET (set `PooledConnectionLifetime`); per-call headers must not leak through shared `DefaultRequestHeaders`.

## Payload size
**Problem.** Fetching full objects to use one field, uncompressed JSON, no pagination, chatty polling of unchanged data.
**Fix.** Field selection (`fields=`, GraphQL selection, sparse DTOs), pagination, gzip/br compression, conditional requests (`ETag`/`If-None-Match` → 304), delta sync.
**Measure.** `http_response_bytes` instrumented on the mock server; transferred vs decoded size must be named explicitly.

## Polling
**Problem.** `setInterval(fetch, 2000)`, `while True: get(); sleep(5)`: requests and wake-ups even when nothing changed, often continuing in background tabs.
**Recognise.** `gs-js-polling-interval`, `gs-py-sleep-polling`, `gs-cs-sleep-polling`.
**Fix.** Push (WebSocket, Server-Sent Events, webhooks), conditional requests, adaptive intervals with back-off, pause on `document.hidden`.

## Caching
Cache only what is expensive *and* reused. Every cache needs: a key that includes everything the result depends on (tenant, user permissions, locale, query params), a bounded size (LRU), an expiry/invalidation rule, and a note on staleness risk. "Just cache it" on a cheap call adds memory and stale-data bugs for no gain.
