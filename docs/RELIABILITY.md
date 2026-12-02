# LLM reliability: controlled validator experiment

## Evidence boundary

This study uses **48 fixed, labelled candidate pairs and deliberately scripted semantic-review responses**, from 12 technical sources. It does not call a real generator/reviewer and does not measure any provider's factual accuracy. No paid credits were used. The fixtures contain intentionally correlated review failures, false rejections and a malformed verdict so that same-model review is never portrayed as an oracle.

Synthetic sources cover numbers/units, identifiers, a standards reference, actor–value associations, prerequisites, exclusions, negation, modality, operation/list order and cross-references. Each source has one acceptable paraphrase and three unacceptable candidates. Ground truth is separate from `mock_review`. These author-assigned labels also lack independent expert review.

## Ablation

All four conditions evaluate the **same candidates** through production gate functions:

| Condition | Decision rule |
| --- | --- |
| A: raw | Accept the fixed candidate without validation |
| B: deterministic | Protected-value sets and list-item count |
| C: semantic | Parse the scripted review verdict strictly |
| D: full | B followed by C; reject on either failure |

`FixedService` supplies a candidate and a scripted verdict through the same chat interface used by `reviewed()`. Call counts are **mock provider calls**, not billed LLM calls. Wall times measure fixture execution on the test machine, not network/model latency. Token usage and cost are null because no provider telemetry exists.

## Definitions

- Valid/invalid: dataset label for factual/requirement equivalence, not the reviewer's decision.
- False acceptance rate = invalid candidates accepted / all invalid candidates.
- False rejection rate = valid candidates rejected / all valid candidates.
- Acceptance rate = accepted / all candidates; it is not a quality score.
- Quality among accepted = labelled-valid accepted / all accepted (null if none accepted).
- Detected corruption = invalid rejected / all invalid.
- Protected value retention = preserved protected-set members / source protected-set members, macro-averaged among accepted outputs.
- Unsupported value introduction = added protected-set members / candidate protected-set members, macro-averaged among accepted outputs.
- List preservation checks item **count**, not semantic order; report scope includes only accepted outputs whose sources contain lists.
- Labelled semantic consistency uses the ground-truth acceptable label among accepted outputs. It is not an independent LLM measurement.

The categories are value addition, actor/value swap, identifier/reference context swap, condition reversal, exception loss, negation, modality strengthening, list merge/order, and unsupported assertion. A changed token is not automatically described as a hallucination.

## Findings and limitations

The fixed ablation demonstrates complementary gates and their limits. Set retention can remain perfect while numbers exchange actors. List counts can survive reordered safety operations. Semantic review may miss those changes; deliberate mistakes in its scripted responses remain false acceptances in the full pipeline. Added unnumbered claims can pass protected-value checks. A correct paraphrase can be falsely rejected by the reviewer.

The full gate improves rejection on this **constructed fixture mix**, but its scores must not be generalized to live generation. No new contextual heuristic was integrated on this evidence alone: simple negation/word-order checks could falsely reject acceptable paraphrases. A separate real-provider evaluation needs approved credentials/budget, recorded model/settings, fixed candidates, independent labels, usage telemetry, and preferably a second reviewer model. Current `evaluate.py` can still run nine basic generation cases; it is not this ablation and does not provide independent semantic truth.

## Reproduce

```sh
python -m evaluation.build_reliability
python -m evaluation.reliability
python -m evaluation.plots
```

[Dataset](../evaluation/data/reliability.json), [summary JSON](../evaluation/results/reliability/results.json), [CSV](../evaluation/results/reliability/results.csv), [decisions](../evaluation/results/reliability/decisions.json), [confusion matrices](../evaluation/results/figures/reliability-confusion.png).
