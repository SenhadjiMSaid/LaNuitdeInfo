# AI workloads, CI/CD and infrastructure

Load when the code calls LLM/ML models, or the user asks about pipelines, containers, scheduled jobs.

## AI / LLM applications
- **Redundant inference**: the same prompt/embedding computed repeatedly → cache by content hash (with model+version in the key); embed documents once at ingestion, not per query.
- **Model loading**: loading weights per request/iteration (`pipeline(...)`, `torch.load`, `SentenceTransformer(...)` inside a handler or loop) → load once at start-up and reuse.
- **Oversized models**: a frontier model for classification/extraction that a small model, a rule or a regex handles → route by difficulty; measure quality before and after.
- **Unbounded context**: whole histories/documents sent each call → retrieve relevant chunks, summarise, cap tokens, use prompt caching where the provider offers it.
- **Batching**: batch embedding/inference calls instead of one call per item (same "calls in loops" logic as network.md).
- **Measure**: count calls and tokens (instrumented → `GREENSKILL_METRICS_FILE`). Energy/CO₂ of remote inference can only be *estimated* (e.g. EcoLogits model, MPL-2.0): label it `estimated`, state model and version, never mix it with measured local figures.

## CI/CD
- Pipelines running on documentation-only changes → path filters (`paths-ignore`).
- No dependency/build cache → cache package managers and Docker layers.
- Full test matrix on every push → fail fast (lint/unit first), run expensive suites on merge.
- Scheduled jobs that no longer serve anyone, or polling schedules that are too frequent → remove or lengthen.
- Re-downloading large images/artifacts each job → pin and cache.

## Containers and hosting
Multi-stage builds with slim base images; right-size CPU/memory requests from measured usage; scale idle workers to zero where cold-start latency is acceptable; avoid always-on resources for rare jobs.

## Evidence rules
Infrastructure savings are mostly *estimated* unless the platform reports measured usage (CI minutes, billed CPU-seconds). Report the source of every number.
