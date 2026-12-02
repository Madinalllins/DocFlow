# Third-party components and artifact provenance

DocFlow source has **no open-source license**, at the owner's explicit request. No LICENSE file was created or published during the upgrade, and Git history was not rewritten. Dependency licenses do not automatically license this repository's original code.

## Model

The separately downloaded `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` is declared Apache-2.0 in its [official model card](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42). The exact revision is pinned in code. Weights are not committed or packaged into the application image; the owner/operator downloads them from the official repository and must retain the applicable upstream license/notice when redistributing them. No model training or authorship claim is made.

## Libraries and tools

Runtime and optional dependency names/versions are declared in `requirements*.txt`, `requirements-base.lock` and the measured environment snapshot. FastAPI, Uvicorn, Pydantic, httpx, lxml, ONNX Runtime, tokenizers, Hugging Face Hub, Sentence Transformers, PyTorch and the other dependencies are third-party components, not original DocFlow implementations. Their upstream license metadata/notices govern their distribution. Gitleaks is downloaded separately from its official release with SHA-256 verification; it is not vendored. Containers install dependencies from their registries and retain package metadata.

This inventory is not a complete legal clearance or guarantee of all transitive redistribution obligations. A source-only portfolio publication and model downloads differ from distributing a combined binary/model product. Review notices before distributing such a product.

## Documents, datasets and media

- Four allowlisted DOCX fixtures describe document assembly, contain generic synthetic content and identify python-docx as creator. They were inspected in the initial audit; no company documents are included.
- The retrieval and reliability datasets were authored specifically for this upgrade and have author-assigned synthetic labels, not expert-reviewed corporate ground truth. Generator source and exact JSON are included.
- Current screenshots/video come from the real synthetic browser smoke test. No external LLM success is simulated.
- The earlier interface video was provided by the project owner. The original remains untouched outside Git. Its published copy preserves video content, omits a silent audio stream and includes a version caveat.
- Runtime uploads, model weights, local databases, environments and the original project report remain outside publication.
