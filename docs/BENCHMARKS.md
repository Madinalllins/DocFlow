# Benchmarks and reproducibility

## Measurement environments

The authoritative retrieval/backend comparison is the successful [patched CPU run 46949671080](https://github.com/Madinalllins/DocFlow/actions/runs/46949671080): Linux, Python 3.12.16, Intel Xeon Platinum 8573C, 4 logical CPUs, approximately 15.61 GiB RAM. ONNX uses two intra-op threads and one inter-op thread; PyTorch uses two CPU threads. Pinned model revision and package versions are in the JSON and [environment snapshot](../evaluation/results/environment.txt).

The local HTTP load/browser checks ran on Windows with Python 3.10.11, AMD Ryzen 5 5600G, 12 logical CPUs and approximately 15.35 GiB RAM. These are distinct experiments; their timing numbers must not be combined into a single speedup claim.

## CPU encoding: measured, not assumed

64 synthetic headings, batch sizes 1/8/32, three warm passes per configuration. Each backend starts in a separate process. Filesystem caches were not flushed, and download time is excluded. Cold loading includes backend imports/model initialization; first inference is timed separately. Full-process RSS is sampled every 10 ms and is not incremental model memory.

| Backend | Model load | First inference | Headings/s, batch 1 | Batch 8 | Batch 32 | Peak process RSS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ONNX CPU | 1.248 s | 4.69 ms | 338.3 | 486.8 | 528.1 | 874.2 MiB |
| Sentence Transformers CPU | 4.740 s | 12.84 ms | 127.8 | 364.0 | 466.3 | 1381.4 MiB |

ONNX was faster in this particular small CPU experiment. Different text lengths, hardware, versions or batch sizes may change that comparison. This is not a load/capacity guarantee. Detailed batch-level RSS and timings are in [performance/results.json](../evaluation/results/performance/results.json).

On 64 shared headings the minimum paired embedding cosine was **0.9999998829**, with maximum absolute coordinate difference **1.79e-7**; the predefined tolerance passed. The opt-in real test also forces ONNX loading to fail and verifies actual Sentence Transformers fallback on Russian, English and long truncated headings. Normalization, dimension 384 and finite vectors are asserted.

## Query ranking

[Retrieval JSON/CSV](../evaluation/results/retrieval/results.json) contains cold model+corpus time, warm score-and-sort p50/p95, throughput and process RSS for each backend. MiniLM held-out warm query p50/p95: **3.25 / 3.68 ms** in this run. This is a single sequential pass over a small collection; no network, HTTP concurrency or database I/O is inside the timed query region.

SQLite cache reuse and preprocessing-version invalidation are verified by regression tests. No cache speedup ratio is asserted because this upgrade did not measure a controlled cached/uncached HTTP timing comparison.

## Local HTTP smoke load

16 real direct-transfer jobs, four concurrent client sessions, two assembly workers. Each client loads synthetic examples, submits a job, polls, downloads a valid ZIP/DOCX and verifies that another session cannot download it.

- Total elapsed: **2.819 s**.
- Throughput: **5.676 complete jobs/s**.
- End-to-end p50/p95: **0.617 / 1.004 s**.
- Completed successfully: **16/16**; no LLM calls.

These figures include setup/polling overhead and use tiny demonstration documents. They are a smoke load test, not a maximum-throughput benchmark. [Raw load result](../evaluation/results/load.json).

## Reproduce

```sh
python -m scripts.load_smoke
# Python 3.11+, both pinned model representations already cached:
python -m evaluation.performance
python -m evaluation.retrieval --backend all
python -m evaluation.plots
```

Use a fresh runtime directory. The manual CPU workflows download roughly 950 MB of one model in two formats; they never call a paid LLM. Local Docker was unavailable. Both base and optional ONNX image builds, library imports, non-root startup, readiness, HTTP assembly and ZIP integrity passed in [Docker verification run 46952667960](https://github.com/Madinalllins/DocFlow/actions/runs/46952667960). Model-weight inference was verified in the CPU job outside containers; cached-model inference inside the optional container is not separately measured.
