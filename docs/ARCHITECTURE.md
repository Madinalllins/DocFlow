# Architecture

DocFlow is a single-process local application. The upgrade retains its FastAPI / SQLite / thread-pool architecture and vanilla JavaScript interface.

```mermaid
flowchart TD
  UI[Browser section-mapping editor] --> API[FastAPI: validation and session ownership]
  API --> Storage[Storage coordinator]
  Storage --> SQLite[(SQLite WAL: metadata, jobs, vectors)]
  Storage --> Files[(Local DOCX and atomic outputs)]
  Storage --> Index[Serial indexing executor]
  Index --> Encoder[Cached pinned MiniLM encoder]
  Encoder --> Rank[Normalized heading similarity]
  Rank --> UI
  Storage --> Jobs[Bounded assembly jobs: thread pool]
  Jobs --> OOXML[OOXML object graph importer]
  Jobs --> Rewrite[Text transformation pipeline]
  Rewrite --> Provider[Configured HTTP provider]
  Rewrite --> Audit[Fragment SHA-256 audit]
  OOXML --> Files
```

## Rewriting

```mermaid
flowchart LR
  Input[Mapped section text] --> Batch[Paragraph-aware batches <= 6000 characters]
  Batch --> Generate[LLM candidate]
  Generate --> Clean[Normalize model markup]
  Clean --> Gate[Protected values and list count]
  Gate --> Review[Separate same-model semantic verdict]
  Review --> Decision{All checks pass?}
  Decision -->|yes| Assemble[Assemble complete DOCX]
  Decision -->|no| Stop[Fail job; no downloadable result]
  Assemble --> Publish[Temporary file + atomic replace]
```

The deterministic and semantic gates are now reusable functions shared by production and evaluation. The semantic gate rejects malformed JSON and negative verdicts without forwarding model-authored issue text to users/logs. Same-model review remains correlated evidence, not an independent correctness proof.

## Heading matching

```mermaid
flowchart LR
  Headers[Nonempty heading text] --> Tokenize[128-token limit]
  Tokenize --> Encode[ONNX CPU or Sentence Transformers CPU]
  Encode --> Pool[Attention-mask mean pooling]
  Pool --> Norm[L2 normalization]
  Norm --> Cache[(SQLite vectors + preprocessing version)]
  Cache --> Similarity[Dot product = cosine]
  Similarity --> Top[Top-3 in either mapping direction]
```

The index version includes pinned model revision, heading-only input policy, pooling, normalization and token limit. A regression test verifies cached reuse and invalidation when the version changes. Benchmarking compares backends rather than assuming ONNX is faster. Two ONNX intra-op threads and one inter-op thread are the default; `DOCFLOW_INFERENCE_THREADS` permits 1–8 intra-op threads.

## Lifecycle and resource limits

- One process, separate assembly and indexing executors, independent SQLite connections.
- Global limit: 64 pending/running assembly jobs by default; per-session limit: 8; document limit: 256 per session and 2,048 overall; indexing queue limit: 128. Oversubscription returns HTTP 429.
- Shutdown rejects new submissions and waits for accepted work; existing 660-second provider read timeouts can make shutdown slow. No forced cancellation is claimed.
- Interrupted jobs/indexes become explicit errors after restart. Retention skips active references.
- `/healthz` checks liveness; `/readyz` checks lifecycle and database reachability. Readiness does not require optional models or external AI availability.
- Every normal response receives a random `X-Request-ID`. Structured job events log random job IDs, state and exception class, never prompts or tokens.

## Transport and trust

Provider URLs must pass syntax and optional exact administrator allowlist checks. DNS destinations are screened for non-global addresses, except explicit local development endpoints. Redirects and environment proxies remain disabled. DNS is not pinned between resolution and connection, so an allowlist plus network egress policy is still required for shared deployment.

Retries handle temporary HTTP/network failures, bounded exponential backoff with jitter, and numeric/date `Retry-After` up to 30 seconds. No retry can undo a provider request that already incurred cost.

OOXML validation rejects archive traversal names, DTDs, external objects/templates and unsafe hyperlink schemes. No archive is extracted to user-controlled paths. Ordinary web hyperlinks remain, as do template metadata and parts that are not rewritten. See [SECURITY.md](../SECURITY.md).
