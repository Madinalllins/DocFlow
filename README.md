# DocFlow

**AI-assisted technical DOCX assembly with visual section mapping, local semantic retrieval and fail-closed text rewriting.**

[![Tests](https://github.com/Madinalllins/DocFlow/actions/workflows/tests.yml/badge.svg)](https://github.com/Madinalllins/DocFlow/actions/workflows/tests.yml)

DocFlow is an independently developed Python application for assembling a deliverable from sections of multiple Word documents. Editors decide what goes where; optional AI suggests heading matches and rewrites selected text under explicit validation rules. The result is a DOCX plus fragment-level JSON provenance.

## Demonstration

[![Current DocFlow interface after a successful synthetic assembly](docs/demo/current/completed.png)](docs/demo/current/interface-current.webm)

[Current interface recording](docs/demo/current/interface-current.webm) · [Screenshots and scenario](docs/demo/README.md)

The current browser smoke test uses synthetic documents and real direct assembly/download. It also checks rule selection and a real unavailable-provider error. **It does not simulate AI success or demonstrate live LLM generation.** The earlier author-provided recording remains available with a version note.

## Problem and features

Technical information is often distributed across Word files. Repeated copying and rewriting can lose document objects, requirements and provenance. DocFlow provides:

- DOCX ingestion, style-aware headings and bounded section previews.
- Many-to-many source/template mapping through a JavaScript/SVG editor; reusable JSON schemes.
- Direct transfer, shortening, expansion and custom editing rules.
- Tables and embedded figures with associated captions and per-link transfer options.
- Local multilingual heading embeddings and top-three matching suggestions.
- Background jobs, progress/history, atomic output publication and downloadable audit JSON.
- SHA-256 source/output fingerprints, headings, rules, length ratios and validation records.

Matching uses **heading text only**. There is no OCR, PDF ingestion, model training, document Q&A, vector database or agent framework.

## Quick start

Base mode requires Python 3.10+; Python 3.12 is recommended for one environment covering base, evaluation and optional AI dependencies.

```sh
python -m venv .venv
```

Activate with `. .venv/bin/activate` on Linux/macOS or `.\.venv\Scripts\Activate.ps1` in Windows PowerShell, then:

```sh
python -m pip install -r requirements-base.lock
python run.py --open
```

Open `http://127.0.0.1:8765`. The interface is in Russian. Click **Открыть пример**, inspect the links, then **Сформировать документ** and download the DOCX/audit. Direct transfer needs no model or API key. Use a fresh `--data` directory for experiments: retention cleanup applies to the selected runtime directory.

## Docker

```sh
docker compose up --build
```

The base image runs as UID 10001, binds the host port to loopback and keeps runtime data and the model cache in separate named volumes. `/readyz` provides its health check. Model weights, secrets, local databases and environments are excluded from the image context. Base build, container startup and a synthetic DOCX assembly are checked in CI. Local Docker was unavailable during this upgrade; verification was performed on the GitHub-hosted Linux runner.

For the optional CPU encoder:

```sh
docker build --target embeddings -t docflow:embeddings .
```

Prepare the model cache separately before inference. Building an image never downloads weights. Do not run global Docker cleanup commands to reset this project.

## Optional AI

### Heading retrieval

Optional AI mode requires **Python 3.11+** because patched cache-locking/image dependencies no longer support Python 3.10.

```sh
python -m pip install -r requirements-embeddings.txt
python -m scripts.download_model
```

Use `HF_HUB_CACHE` to choose a cache outside Git. The pinned multilingual MiniLM revision is `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`. ONNX CPU inference uses a 128-token limit, attention-mask mean pooling and L2 normalization. Sentence Transformers is optional:

```sh
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-fallback.txt
python -m scripts.download_model --fallback
```

The two model representations together require approximately 950 MB plus dependency storage. Inference reads cached files only. Embeddings and their preprocessing version are persisted in SQLite. Suggestions are rankings, not calibrated confidence; the editor approves links.

### LLM rewriting

In **Настройки ИИ**, enter a Chat Completions-compatible base URL, actual model ID and token. The provider must implement `POST /chat/completions`; listing uses `GET /models`. Selected text is sent to that service. No paid API requests were made during this upgrade.

```sh
python run.py --base http://127.0.0.1:8000/v1 --model your-model-id --workers 2 --days 30
```

`--workers` controls assembly threads in one process. `.env.example` documents `DOCFLOW_API_KEY` for `check_ai.py`; it does not configure browser settings or automatically load `.env`. The UI's `no_think` field is retained for compatibility but currently does not change provider payloads.

## Architecture and AI pipelines

```mermaid
flowchart TD
  Browser[HTML / CSS / JavaScript / SVG editor] --> API[FastAPI / Pydantic / session ownership]
  API --> Coordinator[Storage and bounded jobs]
  Coordinator --> DB[(SQLite WAL: documents, jobs, vectors)]
  Coordinator --> Index[Serial indexing: pinned MiniLM on CPU]
  Index --> Suggestions[Heading similarity and top-3 suggestions]
  Suggestions --> Browser
  Coordinator --> Assembly[Thread pool: OOXML assembly]
  Assembly --> Rewrite[Optional batched LLM rewriting]
  Rewrite --> Deterministic[Protected values and list-item count]
  Deterministic --> Review[Separate same-model semantic verdict]
  Review --> Gate{All checks pass?}
  Gate -->|yes| Output[Atomic DOCX output + SHA-256 audit]
  Gate -->|no| Error[Failed job; no downloadable output]
```

Text batches are limited to 6,000 characters; tables/figures bypass the LLM. A successful rewrite normally needs two calls. Protected-token checks and same-model review cannot prove equivalence; output still needs editorial review. Direct transfer normalizes ordinary paragraph formatting rather than preserving every text style.

[Architecture and separate pipeline diagrams](docs/ARCHITECTURE.md)

## Measured evaluation

Retrieval uses 220 synthetic queries, 100 bilingual candidate headings and disjoint dev/test topic families. Two relevant candidates exist per answerable query; 20 queries intentionally have no safe match. TF-IDF, BM25 and real pinned MiniLM are compared on the same CPU runner. Thresholds are selected on dev only; production ranking remains unchanged.

See [evaluation methodology and actual JSON/CSV predictions](docs/EVALUATION.md), [CPU benchmarks](docs/BENCHMARKS.md) and [the result summary](evaluation/results/SUMMARY.md). Synthetic labels are author-assigned and not independently reviewed industrial ground truth.

The reliability study uses 48 fixed candidates and deliberately imperfect scripted review verdicts. It compares raw, deterministic-only, semantic-only and full gates, reporting false accept/reject rates and quality among accepted outputs. **Those numbers measure validator behavior on constructed fixtures, not a real LLM's quality.** [Reliability study and confusion matrices](docs/RELIABILITY.md).

```sh
python -m pip install -r requirements-evaluation.txt
python -m evaluation.retrieval --backend lexical
python -m evaluation.reliability
# With both cached model backends:
python -m evaluation.retrieval --backend all
python -m evaluation.performance
python -m evaluation.plots
```

Heavy CPU experiments run only through manual workflows. The existing `evaluate.py` remains available for nine real-provider rewrite cases; it requires a configured provider and separate permission to spend credits.

## Stack and engineering decisions

| Area | Actual implementation |
| --- | --- |
| Backend | Python, FastAPI, Uvicorn, Pydantic, httpx, python-multipart |
| Documents | lxml, zipfile, direct OOXML graph import; python-docx only for optional fixture generators |
| Persistence/jobs | SQLite WAL, ThreadPoolExecutor, threading, atomic `os.replace`, hashlib |
| AI | multilingual MiniLM, ONNX Runtime CPU, tokenizers, Hugging Face Hub; optional Sentence Transformers/PyTorch CPU |
| Frontend | HTML, CSS, vanilla JavaScript, SVG, Fetch/localStorage; no frontend build dependencies |
| Evaluation | NumPy, custom TF-IDF/BM25 and metrics, psutil, matplotlib |
| Quality | unittest, mocks/local HTTP, coverage, Ruff, Playwright, Gitleaks, pip-audit, Docker, GitHub Actions |

OOXML import remaps package relationships, content types, styles and drawing IDs. Template insertion handles page/section boundaries. Interrupted work is marked failed after restart. Versioned indices reuse cached vectors; changed preprocessing invalidates them. Resource caps reject excess work with HTTP 429. Health/readiness and content-free structured job events support diagnosis.

## Tests and CI

```sh
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m coverage run -m unittest discover -s tests -v
python -m coverage report
node --test tests/test_scheme.cjs tests/test_suggestion_mapping.cjs
```

Ordinary CI excludes real-model tests. The opt-in CPU workflow enables them, verifies ONNX/fallback agreement and stores experiment/environment artifacts. CI also runs full-history/source secret scans, runtime vulnerability scans, a real Chromium smoke test and Docker build/API checks. The core coverage floor is 75%; measured results and exact run links are recorded in [the audit](docs/AUDIT.md).

## Security, limitations and ownership

[Security policy](SECURITY.md) · [Technical audit](docs/AUDIT.md) · [Russian portfolio/interview material](docs/PORTFOLIO_RU.md)

- Browser cookies isolate sessions; they are not account authentication. Keep loopback binding for personal use.
- Network exposure requires an administrator provider allowlist, HTTPS/authentication and egress/resource controls. DNS screening is not complete SSRF prevention.
- DOCX limits: 50 MiB compressed upload, 200 MiB expanded and 10,000 entries. Unsafe archive paths, DTDs and external objects/templates are rejected; normal web hyperlinks and some template metadata remain.
- Default retention is 30 days. Inputs used by active jobs are retained; downloaded copies are outside application control.
- Heading-only retrieval misses meaning in body text. No threshold is deployed as an automatic correctness decision.
- Same-model review can share generator errors. Protected-value sets miss context swaps and do not verify list order. No production-ready or independent factual-verification claim is made.
- A pre-Git credential was removed before publication; revocation remains the owner's responsibility. Instructions are in SECURITY.md.
- **No open-source license is granted for DocFlow source.** Third-party components/models retain their own licenses. Model weights are not redistributed.

## Roadmap

Independently review the synthetic labels; evaluate permitted real-world headings; assess body-aware/hybrid retrieval against these baselines; run approved real-provider reliability studies with independent review; add authenticated shared deployment only when needed.
