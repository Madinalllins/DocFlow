# Technical audit — engineering quality upgrade

Audit date: 2 December 2026; publication update: 3 December 2026. Baseline: `2350d80`, preserved as `v1.0.0`. The upgrade was developed in `feature/engineering-quality-upgrade` and merged through PR #1 with owner authorization; public visibility is unchanged. No history rewrite or force push was performed. No open-source LICENSE was created or published; the owner's MIT selection was withdrawn before any license addition.

## Baseline and scope

The initial code implemented FastAPI/Pydantic, a vanilla JavaScript/SVG mapping editor, direct OOXML assembly, SQLite WAL, background jobs, local heading embeddings and a two-call LLM rewrite/review gate. Baseline tests: 53 discovered, 52 passed, one optional real-model test skipped; 7 JavaScript tests passed. The original copied `.venv`, runtime data and source documents were preserved. All experiments used synthetic inputs and temporary runtime directories.

## Confirmed improvements

| Area | Change and verification |
| --- | --- |
| DOCX security | Reject unsafe ZIP names, package traversal, DTDs including UTF-16, external objects/templates and non-HTTP(S) external hyperlinks; regression tests |
| OOXML integrity | Preserve existing importer/formatting semantics; guard a missing paragraph-properties node when handling numbering |
| Provider safety | Token excluded from repr; configured-token redaction on job failures; semantic issue text no longer forwarded; blocked non-global destinations except explicit loopback |
| Retry | Bounded exponential backoff/jitter and numeric/date Retry-After up to 30 seconds |
| Resources | 64 assembly jobs globally, 8 per session, 256 documents/session, 2,048 globally, 128 index jobs; backpressure tests |
| Operations | Liveness/readiness, random response request IDs, content-free structured job lifecycle events |
| Embeddings | Separate loaders, explicit CPU threads and 128-token preprocessing version; model cache reuse/invalidation tests |
| Evaluation | 220 retrieval queries, 100 headings, topic-separated dev/test, TF-IDF/BM25/real MiniLM, explicit metrics and abstention policies |
| Reliability | 48 labelled fixed candidates, four validator conditions, confusion matrices and false accept/reject analysis; no live-LLM claims |
| Reproducibility | Runtime lock, optional pinned CPU stack, environment snapshot, datasets/hashes, JSON/CSV predictions and figures |
| Containers | Non-root base image, optional inference target, Compose volumes and readiness health check |
| CI | Ruff, coverage, Python/JS tests, full-history/source Gitleaks, runtime pip-audit, browser and base Docker smoke checks, manual CPU workflow |
| Demo | Fresh real-browser screenshots/video of direct assembly/download, rule changes and a real unavailable-provider error |

## Verified experiments

Authoritative patched CPU/CI run: [46949671080](https://github.com/Madinalllins/DocFlow/actions/runs/46949671080), source `e20038c`. All five jobs passed: quality, security, browser, docker and cpu. The ordinary suite at that revision discovered 65 tests, passed 63 and skipped two model tests. The CPU suite passed all 65, including real ONNX, forced Sentence Transformers fallback and index integration. Seven JavaScript tests passed. Additional final backpressure regression coverage is recorded in the final report and latest PR checks.

Final local core statement coverage is 89.48%; exact totals are in [verification.json](../evaluation/results/verification.json). No inference/model-quality guarantee is inferred from that coverage.

- [Retrieval](EVALUATION.md): test MiniLM Hit@1 0.670, Recall@3 0.670, MRR 0.7710; TF-IDF/BM25 Hit@1 0.370. Labels are synthetic and not independently reviewed. Threshold selection uses dev only and is not deployed.
- [CPU performance](BENCHMARKS.md): ONNX/Sentence Transformers batch-32 528.1/466.3 headings/s on the measured four-logical-CPU runner. Minimum shared-heading cosine 0.9999998829; dimensionality 384 and unit norms checked. No universal speedup claim.
- [Reliability](RELIABILITY.md): full fixture pipeline still falsely accepts 7/36 invalid candidates and falsely rejects 2/12 valid candidates. Scripted review results are not real LLM quality.
- Local HTTP smoke: 16/16 synthetic direct-transfer jobs, four concurrent sessions, p95 1.004 seconds; ZIP integrity and cross-session denial verified. No maximum capacity claim.
- Docker: both base and optional ONNX images built, ran non-root and assembled valid DOCX through HTTP in [run 46952667960](https://github.com/Madinalllins/DocFlow/actions/runs/46952667960). Optional libraries imported successfully. Docker was absent locally; real model-weight inference inside a container was not separately measured.

## Security evidence and remaining action

Gitleaks 8.30.1, downloaded from the official release with SHA-256 verification, scanned all available Git history and current source with redacted output. No findings were reported. The earlier credential had been removed before the repository's first commit, so no public-history rewrite was needed. Binary media were also reviewed visually; text scanners do not establish their complete safety.

Runtime lock audit reported zero known advisories. An initial full research-environment scan found 92 advisory entries (including repeated IDs) in six packages, including old ML and packaging dependencies. The optional stack was upgraded rather than hiding findings. The subsequent Python 3.12 CPU environment scan reported **zero advisory entries in 93 installed packages**, preserved in [dependency-audit.json](../evaluation/results/dependency-audit.json). Advisory status changes over time. The old ignored local Python 3.10 research environment was not certified clean and is not the supported optional-AI environment; use the patched Python 3.11+ requirements. It is not published or included in images.

Revocation of the pre-Git credential cannot be verified from this workspace. The diagnostic script used Google's compatible endpoint; revocation where it was actually issued remains a security recommendation. On 3 December 2026 the owner explicitly removed revocation as a prerequisite for merging. See [SECURITY.md](../SECURITY.md). The old credential was not tested with real API requests, and no paid API calls were made.

## Limitations

- Same-model review can share generator errors; protected sets miss actor/value swaps and list reordering. Live generator/reviewer and independent-model quality remain unevaluated.
- Heading-only matching ignores document bodies. The dataset is small, synthetic and bilingual; it is not independent real-world validation.
- DNS screening is not connection-time pinning. Shared deployment still needs provider allowlists, egress controls, authentication and HTTPS.
- Cookie ownership is not account authentication. Per-session limits do not prevent a determined client creating many sessions; a global disk quota and reverse-proxy chunked-body limits are deployment responsibilities.
- Ordinary hyperlinks and template metadata remain; no antivirus or sandboxed office rendering is supplied.
- Shutdown waits for accepted work and long provider timeouts; multi-process distributed workers are not implemented.
- `no_think` is still accepted by the UI but does not alter provider payloads; this is documented rather than claimed functional.
- Model-weight inference inside the optional container, independent label review, provider credential revocation and approved real-LLM evaluation remain outstanding.

[Artifact provenance and dependency ownership](THIRD_PARTY.md). Historical initial-audit text remains available in Git history; it is superseded by this report for current status.
