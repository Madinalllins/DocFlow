# Retrieval evaluation

## Data and provenance

`evaluation/data/retrieval.json` contains **220 queries and 100 candidate headings**: 50 topic families, two equivalent candidate headings per family (Russian and English), four distinct paraphrase/terminology queries per family, and 20 no-match/ambiguous/hard-negative queries. The corpus is generated deterministically from an explicitly authored table in `evaluation/build_dataset.py`, not by downloading company documents.

The examples and relevance labels were authored during this AI-assisted upgrade. They have **not been independently reviewed by domain experts** and should be treated as synthetic reference labels, not a validated industrial gold standard. The dataset is intentionally modest; its templated structure and bilingual duplicate candidates make some cases easier than real documentation. No measured result establishes production accuracy.

Development: 25 topic families and 10 no-match queries (110 total). Held-out test: 25 different families and 10 no-match queries (110 total). Closely related paraphrases of a family remain together; no family or identical query occurs in both splits. The fixed candidate collection contains headings for both splits, as a retrieval collection normally does; **test queries and labels are never used to fit lexical weights or choose thresholds**. Lexical weights are fitted only to candidate headings. Family/domain similarities across splits may still remain.

Cases include synonymy, Russian/English terminology, actor-specific technical wording, confusing uses of reserve/key/route/release, multiple relevant candidates, and underspecified headings. Every answerable query has two binary-relevant candidates; no-match queries have an empty relevance set.

## Systems

- TF-IDF: Unicode word tokens, case folding; raw term frequency; smoothed `idf = ln((1+N)/(1+df))+1`; cosine similarity. No stemming, translation or language-specific tuning.
- BM25: same tokens; `k1=1.5`, `b=0.75`; positive Robertson IDF. No stemming.
- MiniLM: the production heading encoder, exact model revision and 128-token preprocessing. Candidate vectors computed once; exhaustive normalized dot products for each query.

The baselines are deliberately simple and reproducible, not highly tuned lexical systems. A hybrid is not integrated without evidence. Production ranking still returns nearest candidates without a rejection threshold.

## Metrics and abstention

Ranking quality is macro-averaged over **answerable queries only**, including answerable queries where a threshold produces no recommendation (those score zero). No-match queries are reported separately.

For relevant set R and unique ranked list L:

- Precision@k = number of relevant IDs in L[:k] / k. An abstention or list shorter than k still uses denominator k.
- Recall@k = hits / |R|. Reported as null for empty R and excluded from ranking averages.
- Hit@1 / Accuracy@1 = whether the top result is relevant; it equals Precision@1 under binary relevance.
- MRR = reciprocal rank of the first relevant candidate, or zero.
- AP = sum of precision at each relevant result's rank / |R| over the full returned ranking; MAP averages AP. Missing relevant IDs contribute zero.
- nDCG@k = binary-relevance discounted cumulative gain / ideal gain; discounts use `1/log2(rank+1)`.
- Coverage = fraction of all queries receiving at least one recommendation.
- No-match abstention = fraction of empty-relevance queries receiving no result; its complement is false recommendation rate.

Always-rank and dev-threshold policies are both reported. The threshold maximizes balanced answerability classification accuracy on dev (ties choose the larger threshold), then is frozen for test. This is an exploratory score cutoff, not calibrated confidence. A system that always abstains has low coverage and zero answerable recall; both must be examined together.

Latency p50/p95 includes single-query encoding/scoring and deterministic sorting, after one warmup. Throughput is sequential query count divided by summed query times; it is not concurrent HTTP throughput. Cold initialization includes model loading and corpus indexing; downloads are excluded. Sampled peak RSS is full-process RAM, not marginal model memory. Seed, model/preprocessing version, dataset hash and hardware are in JSON. Metrics have hand-computed and zero-denominator regression tests.

## Reproduction

```sh
python -m pip install -r requirements-evaluation.txt
python -m evaluation.build_dataset
python -m evaluation.retrieval --backend lexical
# After optional dependencies and the pinned cache are ready:
python -m evaluation.retrieval --backend all
python -m evaluation.plots
```

Use `HF_HUB_CACHE` for a shared local cache and `python -m scripts.download_model --fallback` for explicit preparation. No external LLM is used. `--backend all` is authoritative for a single-machine comparison; do not combine timings from unrelated machines.

## Artifacts and analysis

- [Summary JSON](../evaluation/results/retrieval/results.json), [CSV](../evaluation/results/retrieval/results.csv).
- [Per-query predictions](../evaluation/results/retrieval/predictions.json), including split, category, top-five IDs and relevant IDs.
- [Comparison figure](../evaluation/results/figures/retrieval.png).

Inspect failures by family and language, not just the aggregate. Word-only lexical baselines miss Russian inflection and synonyms; bilingual candidate headings make English matches possible without translation. Ambiguous no-match labels reflect the dataset policy, not proof that a nearest heading is meaningless. Thresholds may reject valid paraphrases or accept plausible but wrong topics. Generalization requires independently labelled real-world documents with permission to use them.

Observed MiniLM top-one errors in the held-out predictions include:

| Query | Labelled target | Retrieved target |
| --- | --- | --- |
| «Вибрационный контроль опорного узла» | Bearing vibration diagnostics | Lubricating moving mechanisms |
| «Нанесение смазочного материала на узлы» | Lubricating moving mechanisms | Electronic component disposal |
| «Защита от пуска во время ремонта» | Energy isolation before maintenance | Operator personal protective equipment |

Related maintenance/safety topics can compete, and some short phrases lose the specific operation being requested. These examples motivate body-aware context and an independent review of relevance granularity; the measured scores alone do not prove the model's internal reason for an error. Related but differently scoped topics are labelled nonrelevant under this dataset's policy.
