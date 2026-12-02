# Technical and publication audit

Audit date: 2 December 2026. Scope: source code, dependency manifests, available tests, publication candidates and local Git state.

## Confirmed implementation

- Python FastAPI backend with Pydantic request validation, browser-session ownership checks and static asset serving.
- Vanilla JavaScript/SVG mapping editor; no npm application dependencies or build system.
- DOCX-only ingestion using zipfile and lxml. Heading-style inheritance, numbering, captions, tables, drawings and package relationships are handled explicitly.
- Background assembly jobs and a separate serialized embedding queue; SQLite WAL stores job state, document metadata, model version and vectors.
- Optional cached multilingual MiniLM inference through ONNX CPU or Sentence Transformers; headings only; normalized vector ranking in both mapping directions.
- Direct transfer plus three LLM rewrite modes. Protected-token/list checks and a second request to the same model gate acceptance.
- Atomic result replacement, SHA-256 provenance, retention cleanup and interrupted-job recovery.

## Changes made

1. Replaced a hardcoded provider credential in `check_ai.py` with `DOCFLOW_API_KEY`. No live request was made with that credential. The account owner must revoke/rotate it at the provider; removal from source does not revoke it.
2. Added publication exclusions, environment documentation, line-ending rules, development dependencies and a CI workflow.
3. Made the JavaScript mapping test independent of the current working directory.
4. Updated the stale progress test to use 70 headings. The old test expected body chunking, contradicting the current heading-only implementation and its other tests. The replacement still verifies three batches and measured ETA.
5. Enabled the existing 128-token bound in the ONNX tokenizer to bound long headings.
6. Replaced the README with an implementation-based English guide and created portfolio notes.

## Verification evidence

A copied `.venv` referred to another computer and could not run. It was preserved. A separate ignored `.audit-venv` was created with the available Python 3.10.8 runtime. Runtime requirements plus NumPy were installed from PyPI. Original runtime `data/` was never opened by the application during this audit: tests used temporary directories.

| Check | Result |
| --- | --- |
| Python unittest discovery | 53 discovered: 52 passed, 1 skipped |
| Real local model integration | Skipped: weights and optional inference packages not installed |
| JavaScript tests | 7 passed |
| Dependency consistency (`pip check`) | Passed |
| Live HTTP integration | Passed against test-controlled local server |
| External LLM quality evaluation | Not run; no provider credentials used |
| Real ONNX/Sentence Transformers inference | Not run |
| Browser visual inspection | Not performed |
| Remote CI | Prepared, not executed at audit time |

The resolved environment emits a Starlette warning that its httpx-based TestClient is deprecated. Existing tests pass; the project retains its current httpx adapter. Dependency ranges are broad. `requirements-tested.txt` captures the installed base/test versions; future dependency upgrades should be validated in CI. Optional dependency resolution was not tested and package vulnerability/advisory databases were not checked.

## Confidentiality and Git

There was no `.git` directory in the project or its workspace parent at the start, so no existing local commit history was available to scan. A new history is prepared only after sanitization; this does not establish whether copies exist elsewhere.

Publication uses an explicit candidate list and default exclusion of DOCX/PDF/archives. `data/`, the copied environment, model files, caches, duplicate `static/ui-copy`, local planning notes and `Project_Report.pdf` are excluded. Exclusion leaves original files on disk. Unreviewed runtime/corporate materials are not certified safe and are not published.

Three synthetic demo DOCX inputs and one expected-output fixture are allowlisted. Their body text and core metadata were inspected: they describe document assembly, contain no named people, and identify python-docx as creator. Their XML parts and relationships are scanned before commit. Example JSON schemes and synthetic evaluation data are included. Other generated DOCX files and ZIP packs remain local. Original README is preserved outside the publication repository as `README.original.ru.md`.

Heuristic credential and personal-data scans cannot establish absence of all confidential information. Tests include explicit fake tokens to validate redaction; these are not operational credentials. No claim is made about the safety of excluded private documents.

Git is installed. The connected GitHub profile resolves to Madinalllins. The connector exposes no repository-creation tool; GitHub CLI was absent and Git Credential Manager returned no noninteractive GitHub credential. No repository is represented as uploaded until private visibility and push are actually verified.

## Remaining limitations

- Same-model semantic review can share generator errors. Regex anchor checks are incomplete and set-based, so they do not prove quantities occur in the correct context.
- Heading matching ignores body meaning and uses exhaustive in-memory scoring rather than a vector index. No measured retrieval-quality result is available.
- `no_think` is accepted and stored in configuration but is not applied to chat requests; the README documents this accurately.
- Sessions are not user accounts; public/shared deployment needs authentication, transport security and resource controls.
- Archive limits help bound DOCX ingestion, but do not provide full sandboxing or complete hostile-document defenses.
- Output packages may retain metadata, template parts and external non-image relationships. Generated documents need review before distribution.
- The architecture remains a single-process local application. No load or concurrency benchmark was performed.

## Author-provided interface recording

A [62-second interface recording and two extracted screenshots](demo/README.md) were subsequently added as portfolio demonstration material. Sampled frames and metadata were reviewed; no readable token or personal document content was observed in the reviewed frames. The source file was preserved, and the published copy uses the original video stream with its silent audio track removed. This is an earlier UI revision: the recording's semantic-review warning alongside job completion differs from the current fail-closed implementation. The footage does not replace current-build browser testing or model-quality evaluation.

## Publication verification

On 2 December 2026, after browser authorization completed, `Madinalllins/DocFlow` was created and verified as PRIVATE before upload. Both audited commits were pushed to `main`; the remote source commit matched local `16d841b1c231e893df56d58e521a6bbb1fedc007`. The description and all 12 Topics were verified. The repository contains 43 reviewed files before this documentation update, totaling approximately 436 KB of content. No runtime data or model weights were uploaded.

[GitHub Actions run 46934450965](https://github.com/Madinalllins/DocFlow/actions/runs/46934450965) passed on Ubuntu with Python 3.12 and Node.js 22, including dependency installation, `pip check`, Python unittest discovery and JavaScript tests. The optional real-model test remains skipped. The runner reported a non-failing deprecation notice for the internal Node runtime of the pinned Actions versions. This publication record supersedes the earlier authorization and remote-CI status recorded at initial audit time. The repository was private at this stage; public publication required separate user confirmation.

## Public portfolio publication

The owner subsequently explicitly requested public visibility for resume and portfolio use. Before changing visibility, the current 47-file publication set and all four existing commits were rescanned for credential patterns, email addresses, local user paths and forbidden runtime/document paths; no findings were reported. This heuristic scan supplements the earlier document and sampled-video review and does not constitute an absolute confidentiality guarantee. GitHub then confirmed `Madinalllins/DocFlow` as PUBLIC. Local runtime documents, the SQLite database, virtual environments and model weights remain excluded.
