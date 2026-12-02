"""Binary relevance ranking metrics with explicit unanswerable-query handling."""
import math
import statistics


def query_metrics(ranked: list[str], relevant: set[str]) -> dict:
    if len(ranked) != len(set(ranked)):
        raise ValueError('Ranked IDs must be unique')
    out = {'answerable': bool(relevant), 'answered': bool(ranked)}
    for k in (1, 3, 5):
        hits = len(set(ranked[:k]) & relevant)
        out[f'precision@{k}'] = hits / k
        out[f'recall@{k}'] = hits / len(relevant) if relevant else None
    positions = [i for i, item in enumerate(ranked, 1) if item in relevant]
    out['mrr'] = 1 / positions[0] if positions else 0.
    out['map'] = sum((j / rank for j, rank in enumerate(positions, 1))) / len(relevant) if relevant else None
    out['hit@1'] = float(bool(ranked and ranked[0] in relevant))
    for k in (3, 5):
        dcg = sum(1 / math.log2(i + 1) for i in positions if i <= k)
        ideal = sum(1 / math.log2(i + 1) for i in range(1, min(k, len(relevant)) + 1))
        out[f'ndcg@{k}'] = dcg / ideal if ideal else None
    return out


def aggregate(rows: list[dict]) -> dict:
    """Quality on answerable queries; abstention on unanswerable separately."""
    answerable = [row for row in rows if row['answerable']]
    unknown = [row for row in rows if not row['answerable']]
    keys = [f'{metric}@{k}' for metric in ('precision', 'recall') for k in (1, 3, 5)]
    keys += ['mrr', 'map', 'ndcg@3', 'ndcg@5', 'hit@1']
    mean = lambda values: statistics.mean(values) if values else None
    return {
        'queries': len(rows), 'answerable': len(answerable), 'unanswerable': len(unknown),
        **{key: mean([r[key] for r in answerable]) for key in keys},
        'coverage': mean([float(r['answered']) for r in rows]),
        'unanswerable_abstention': mean([float(not r['answered']) for r in unknown]),
        'false_recommendation_rate': mean([float(r['answered']) for r in unknown]),
    }
