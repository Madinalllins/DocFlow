# Engineering quality upgrade

Baseline: `2350d80`; branch: `feature/engineering-quality-upgrade`. Baseline discovery: 53 Python tests, 52 passed, 1 optional model test skipped; existing JavaScript checks retained. Original runtime files are not used for experiments.

1. Audit and security: full-history Gitleaks, dependency advisory scan; strengthen OOXML, provider URL/error handling and resource limits with regression tests.
2. Evaluation: synthetic topic-separated development/test retrieval corpus, lexical baselines and real pinned MiniLM; explicit ranking/abstention metrics, reproducible measurements and artifacts.
3. Reliability: labelled fixed candidates, validator ablations and confusion matrices; report mock semantic-review results separately from model evidence. No paid API requests.
4. Operations: health/readiness, safe tracing, bounded jobs, container targets, locks, CI quality/security checks and manual CPU experiments.
5. Demonstration: fresh synthetic browser smoke test, screenshots/video where supported; no simulated AI success.
6. Documentation: measured findings, mathematical definitions, portfolio/interview material, final status report and an unmerged PR.

The owner withdrew permission for MIT before any LICENSE was created or published. No open-source license will be added. Repository visibility stays public; history will not be rewritten.

Resource policy: inspect model/download sizes first; CPU-only experiments, one pinned model in a shared ignored cache, no GPU packages or duplicate model snapshots. Failures on one track do not stop independent work.
