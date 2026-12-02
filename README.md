# DocFlow

**AI-assisted assembly of technical DOCX documents with explicit section mapping and traceable text transformations.**

DocFlow is an independently developed Python application for turning sections from multiple source documents into a template-based deliverable. A Russian-language browser interface lets an editor map sections, retain tables and figures, choose editing rules, and download a DOCX together with a JSON audit report.

## Interface demo

[![DocFlow visual section mapping](docs/demo/section-mapping.png)](docs/demo/interface-demo.mp4)

**[Watch the 62-second interface walkthrough](docs/demo/interface-demo.mp4)** · [Screenshots and walkthrough notes](docs/demo/README.md)

The recording shows provider settings, visual section mapping, transfer rules, background-job progress and a DOCX download. It is in Russian and has no audio. It captures an earlier interface revision: in particular, the recorded semantic-review warning alongside a completed job differs from the current fail-closed pipeline. It illustrates the workflow, rather than validating the current build or measuring AI quality.

## Business problem

Technical documentation often reuses information spread across several Word documents. Manual copying, restructuring and rewriting makes it difficult to preserve embedded objects and trace where each passage came from. DocFlow combines explicit editorial control with optional semantic matching and reviewed LLM transformations.

## Features

- Upload DOCX sources and a DOCX template; inspect headings and bounded section previews.
- Create many-to-many section mappings in a visual editor; import/export reusable JSON schemes.
- Copy text directly, shorten it, expand it, or apply a custom editing instruction.
- Transfer tables and embedded figures with associated captions; enable each object type per link.
- Suggest mappings from multilingual heading embeddings, including empty template sections.
- Run assembly jobs in background threads with progress, history and downloadable results.
- Export fragment provenance: source/target headings, transformation rule, SHA-256 hashes, length ratios and checks applied.
- Use direct transfer without an AI service; run optional embeddings from a local model cache.

## Technology stack

| Layer | Implementation |
| --- | --- |
| Runtime | Python 3.10+ |
| HTTP backend | FastAPI, Uvicorn, Pydantic, python-multipart |
| Document engine | lxml, Python zipfile, direct OOXML package manipulation |
| Persistence/concurrency | SQLite WAL, ThreadPoolExecutor, threading |
| LLM integration | httpx client for Chat Completions-compatible HTTP services |
| Semantic matching | multilingual MiniLM, Hugging Face Hub, tokenizers, ONNX Runtime CPU; Sentence Transformers fallback |
| Numeric operations | NumPy for inference pooling and normalization |
| Frontend | HTML, CSS, vanilla JavaScript, SVG; no frontend build step |
| Verification | unittest, FastAPI TestClient, mocked services/local HTTP server, Node.js built-in test runner |

No vector database, OCR, PDF ingestion, model training, or agent framework is implemented. Matching embeds **heading text only**, not section bodies. This is document assembly with semantic suggestions, rather than a document question-answering system.

## Architecture

```mermaid
flowchart TD
    Editor[Browser editor: HTML / CSS / JS / SVG] --> API[FastAPI routes and session ownership]
    API --> Storage[Storage and job coordination]
    Storage --> DB[(SQLite WAL: metadata, jobs, vectors)]
    Storage --> Files[(Local data directory: DOCX and results)]
    Storage --> Index[Single-thread indexing executor]
    Index --> Embeddings[Cached multilingual MiniLM: ONNX CPU or Sentence Transformers]
    Embeddings --> Ranking[Normalized vector similarity and top-3 ranking]
    Ranking --> Editor
    Storage --> Workers[Assembly thread pool]
    Workers --> Word[OOXML parser and object importer]
    Workers --> Pipeline[Direct transfer or batched rewrite]
    Pipeline --> LLM[Configured Chat Completions service]
    LLM --> Checks[Protected tokens, list count, semantic review]
    Checks --> Result[DOCX and JSON provenance report]
    Word --> Result
```

`run.py` configures a single server process. Assembly uses a configurable thread pool; indexing has a separate executor with one worker. SQLite stores vectors as JSON, alongside document ownership and job state. Model loading is lazy and guarded by a lock.

## AI pipeline

### Local matching

1. Parse section headings from Word styles and inherited outline levels.
2. Encode nonempty headings in batches of 32 using `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, pinned to revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`.
3. Prefer the cached ONNX model on CPU. Apply attention-mask mean pooling and L2 normalization; tokenize with a 128-token limit. A cached Sentence Transformers model is the fallback.
4. Persist vectors and model version in SQLite. Rank source-to-template and template-to-source pairs by dot product of normalized vectors; return up to three candidates per section.
5. Let the editor inspect and accept mappings. Similarity scores are ranking signals, not calibrated confidence probabilities.

### Controlled rewriting

1. Select mapped text and split it into batches of at most 6,000 characters, preserving paragraph boundaries where possible. Tables and figures bypass the LLM.
2. Send the text and selected editing rule to the configured service.
3. Remove Markdown and explicitly marked reasoning blocks from the response.
4. Compare protected tokens, including numbers, selected units, identifiers and references; check the number of list items.
5. Ask the **same configured model** for a separate JSON semantic verdict. Reject the fragment unless the verdict is explicitly positive with no issues.
6. Record hashes and length ratios; treat length-band deviations as warnings. Publish the final file only after every fragment succeeds.

A successful rewritten batch normally uses two model calls. Transport retries selected temporary HTTP errors and network failures up to three attempts. These checks reduce some risks but do not prove factual or semantic equivalence; editorial review is required. Direct transfer makes no LLM calls, but normalizes paragraph formatting and list markers.

## Engineering decisions

- **OOXML object graph import:** remap relationships, package parts, content types, style IDs and drawing IDs when transferring embedded objects.
- **Template-aware insertion:** retain template content and place new content before trailing page/section boundaries.
- **Fail-closed assembly:** write to a temporary result and atomically replace it only after successful completion.
- **Provenance without full text:** record SHA-256 fingerprints for source and output fragments.
- **Recoverable job state:** mark interrupted work as failed on restart; retention cleanup skips files referenced by active work.
- **Optional AI:** separate the base application from model dependencies; inference reads local cached weights without automatic downloads.
- **Portable mapping schemes:** recover links using document names, heading text, numbering and position rather than session-specific IDs.

## Project structure

```text
DocFlow/
├── docflow/
│   ├── server.py          # API, storage, sessions, background jobs, indexing
│   ├── word.py            # OOXML parsing, formatting and object import
│   ├── pipeline.py        # Transformation planning and document assembly
│   ├── ai.py              # HTTP adapter, protected values and semantic review
│   ├── embeddings.py      # Local encoders and similarity ranking
│   └── static/            # Browser editor and scheme serialization
├── examples/              # Reviewed synthetic DOCX inputs and mapping schemes
├── tests/                 # Python and JavaScript checks
├── eval/cases.json        # Nine labelled Russian rewrite examples
├── test_cases/generate.py # Optional synthetic fixture generator
├── embedding_test_pack/   # Optional synthetic retrieval-pack generator
├── docs/                  # Audit and portfolio material
├── check_ai.py            # Provider connection diagnostic
├── evaluate.py            # External-model evaluation harness
├── run.py
└── requirements*.txt
```

Runtime data, model weights, local environments, unreviewed documents and generated output are excluded from Git. Three reviewed demonstration DOCX inputs and their expected output fixture are allowlisted.

## Installation and launch

Install Python 3.10+ and create a fresh environment in a cloned repository. Do not reuse an environment copied from another computer.

```sh
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Or on Linux/macOS:

```sh
. .venv/bin/activate
```

Then:

```sh
python -m pip install -r requirements.txt
python run.py --open
```

Open `http://127.0.0.1:8765`. The interface is in Russian. Direct transfer needs no model or API key. `start.cmd` and `start.sh` are convenience launchers; the Windows launcher may attempt a user-scope Python installation through winget when Python is missing.

### Optional local embeddings

Install the optional dependencies and explicitly download the pinned ONNX files once:

```sh
python -m pip install -r requirements-embeddings.txt
python -c "from huggingface_hub import hf_hub_download; from docflow.embeddings import MODEL, REVISION; [hf_hub_download(MODEL, f, revision=REVISION) for f in ('tokenizer.json', 'onnx/model.onnx')]"
```

This downloads model weights to the Hugging Face cache outside Git. For the Sentence Transformers fallback, download the complete pinned snapshot, including configuration and tokenizer files:

```sh
python -c "from huggingface_hub import snapshot_download; from docflow.embeddings import MODEL, REVISION; snapshot_download(MODEL, revision=REVISION, ignore_patterns=['onnx/*', 'openvino/*', '*.h5', '*.ot'])"
```

After caching the model, indexing runs locally. If weights are absent, suggestions report an indexing error while direct assembly remains available.

### Optional LLM service

In **Настройки ИИ**, enter the provider's base URL, actual model ID and token. A locally hosted compatible service can use a URL such as `http://127.0.0.1:8000/v1`.

```sh
python run.py --base http://127.0.0.1:8000/v1 --model your-model-id --workers 2 --days 30
```

The provider must implement `POST /chat/completions`; model listing uses `GET /models`. `--workers` controls assembly threads in one process, not Uvicorn worker processes. The `no_think` setting is currently accepted by the UI but does not alter request payloads.

`check_ai.py` reads `DOCFLOW_API_KEY` from the shell environment or prompts for a token. `.env.example` documents the variable; `.env` files are **not** loaded automatically. The browser application accepts its token separately through settings.

```sh
python check_ai.py --base http://127.0.0.1:8000/v1 --model your-model-id
```

## Usage examples

### Assemble the included demonstration

1. Click **Открыть пример** to load two synthetic sources, a template and their mappings.
2. Inspect the links and keep the direct-transfer rules.
3. Click **Сформировать документ** and wait for completion in the results panel.
4. Download the DOCX and audit JSON; inspect tables, the figure and section order.

### Apply reviewed AI editing

Configure a service, load the demonstration, then import `examples/схема_с_ИИ.json`. Review each rule before starting assembly. Any rejected fragment stops the whole job. To use your own files, upload heading-styled DOCX sources and a template, then connect source and target headings in the editor.

### Evaluate a configured model

```sh
python evaluate.py --base http://127.0.0.1:8000/v1 --model your-model-id --ask-key --out evaluation.json
```

The harness measures acceptance, specified anchor retention, length bands and elapsed time on nine synthetic cases. No benchmark scores or model-quality claims are reported for this repository without an actual evaluation run.

## Verification

```sh
python -m pip install -r requirements-dev.txt
python -m pip check
python -m unittest discover -s tests -v
node --test tests/test_scheme.cjs tests/test_suggestion_mapping.cjs
```

Node.js 18+ is needed only for JavaScript tests. `requirements-tested.txt` records the exact base/test packages resolved during the local Windows Python 3.10.8 audit; it is an environment snapshot, not a cross-platform lockfile. Optional inference and fixture-generation packages were not installed in that audit.

On 2 December 2026: **52 Python tests passed, one real-model test skipped; all 7 JavaScript tests passed; `pip check` passed.** Tests cover OOXML handling, local HTTP integration, job lifecycle, session isolation, rewrite rejection and mocked embedding behavior. Real local-model inference, external-provider quality and visual browser review were not verified. GitHub Actions also passed on Ubuntu with Python 3.12 and Node.js 22: [verified run](https://github.com/Madinalllins/DocFlow/actions/runs/46934450965). See [audit details](docs/AUDIT.md).

## Data handling and limitations

- Upload limit: 50 MiB per DOCX; expanded-package limit: 200 MiB and 10,000 ZIP entries. XML parsing disables entity resolution and network access.
- Data is stored locally; default retention is 30 days with cleanup on startup and every five minutes. Launching against an existing data directory may remove expired runtime files. Use a fresh directory for experiments.
- Session ownership uses an HttpOnly, SameSite cookie and owner-filtered queries. This is browser-session isolation, not account authentication. Keep the default loopback binding for personal use.
- LLM rewriting transmits selected text to the configured service. API tokens stay in job memory, unless the user explicitly chooses browser localStorage persistence.
- Network binding requires a provider allowlist; production authentication, HTTPS, resource quotas and deployment hardening are outside the current implementation.
- Word heading styles determine section boundaries; text before the first heading is not transferred. Rewritten/plain text receives fixed formatting. Table contents are copied rather than semantically rewritten, and the template's table of contents is not recalculated.
- Retained template package parts and transferred objects can contain metadata or external references. Inspect real input documents before distributing generated files.
