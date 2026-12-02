# Engineering quality upgrade: measured result summary

Evidence: [patched CPU and CI run](https://github.com/Madinalllins/DocFlow/actions/runs/46949671080). See the JSON/CSV for full metrics and exact environment. No paid LLM calls.

## Retrieval: held-out answerable queries, always-rank policy

100 answerable test queries, 10 no-match test queries, fixed collection of 100 headings. Answerable queries have two relevant candidates. Labels are synthetic and not independently expert-reviewed.

| Backend | Hit@1 | Recall@3 | MRR | Warm p50 | Warm p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| TF-IDF | 0.370 | 0.205 | 0.4131 | 0.311 ms | 0.325 ms |
| BM25 | 0.370 | 0.210 | 0.4161 | 0.129 ms | 0.154 ms |
| MiniLM ONNX | 0.670 | 0.670 | 0.7710 | 3.246 ms | 3.681 ms |

Always-rank never abstains: no-match false recommendation rate is 100%. The development-selected MiniLM cutoff abstains on 7/10 no-match test queries, but reduces test Hit@1 to 0.640 and Recall@3 to 0.570, with 90% overall coverage. That small sample does not justify deploying the threshold automatically. Production ranking is unchanged.

Full Precision/Recall@1/3/5, MAP, nDCG@3/5, coverage, throughput, peak RSS and thresholds are in [JSON](retrieval/results.json) and [CSV](retrieval/results.csv).

## Validator ablation: fixed fixtures, NOT live LLM quality

12 labelled-valid candidates and 36 labelled-invalid candidates; the same candidates in each condition. Semantic verdicts are deliberately imperfect scripted responses.

| Gate | Correct accepts | False accepts | False rejects | Correct rejects | Quality among accepted |
| --- | ---: | ---: | ---: | ---: | ---: |
| Raw | 12 | 36 | 0 | 0 | 25.0% |
| Deterministic | 12 | 23 | 0 | 13 | 34.3% |
| Semantic fixture | 10 | 19 | 2 | 17 | 34.5% |
| Full | 10 | 7 | 2 | 29 | 58.8% |

The full fixture pipeline still falsely accepts 7/36 invalid candidates and falsely rejects 2/12 valid ones. This demonstrates limits rather than guaranteeing reliability. [Definitions and constraints](../../docs/RELIABILITY.md).

## CPU and backend agreement

On the measured four-logical-CPU runner, batch-32 throughput was 528.1 headings/s for ONNX and 466.3 for Sentence Transformers. Peak process RSS: 874.2 / 1381.4 MiB. These figures are specific to 64 short headings and three warm passes. Minimum paired cosine: 0.9999998829; maximum coordinate difference: 1.79e-7.

## Verification

- Final ordinary local suite: 66 discovered, 64 passed, 2 optional model tests skipped; 7 JavaScript tests passed.
- Real-model CI: 65 Python tests passed, none skipped/failed, including forced fallback.
- Final local core statement coverage: 89.48% (local exact value in [verification.json](verification.json)); this is not proof of model quality.
- Full-history/source Gitleaks and runtime pip-audit passed. The patched CPU environment audit reported zero advisory entries across 93 installed packages; advisory status is time-dependent.
- Base Docker build/startup/DOCX smoke and current browser smoke passed in CI.
- Local HTTP smoke: 16/16 synthetic jobs; 4 clients; p95 1.004 s, no AI calls.
