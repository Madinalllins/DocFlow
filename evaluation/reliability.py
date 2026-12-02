"""Controlled validator ablation on labelled fixed candidates, NOT model quality.

No external API is contacted. Scripted review outputs intentionally contain
false acceptances, false rejections and malformed verdicts. Ground truth is
stored separately from review responses; no reviewer is treated as an oracle.
"""
import csv
import json
import time
from pathlib import Path

import numpy as np

from docflow.ai import plain, protected, reviewed, semantic_verdict, validate_candidate

DATA = Path(__file__).parent / 'data' / 'reliability.json'


class FixedService:
    def __init__(self, candidate, review):
        self.outputs = iter([candidate, review])
        self.calls = 0

    def chat(self, system, content):
        self.calls += 1
        return next(self.outputs)


def judge(row, mode):
    service = FixedService(row['candidate'], row['mock_review'])
    started = time.perf_counter()
    try:
        if mode == 'full':
            reviewed(row['source'], 'custom', 'Сохрани требования.', service)
        else:
            candidate = plain(service.chat('', ''))
            if mode == 'deterministic':
                validate_candidate(row['source'], candidate)
            elif mode == 'semantic':
                semantic_verdict(service.chat('', ''))
        accepted = True
    except ValueError:
        accepted = False
    return accepted, time.perf_counter() - started, service.calls


def confusion(truth, accepted):
    return {key: sum(int(t == tval and a == aval) for t, a in zip(truth, accepted))
            for key, tval, aval in [('true_accept', True, True), ('false_accept', False, True),
                                   ('false_reject', True, False), ('true_reject', False, False)]}


def evaluate(data):
    results, details = [], []
    for mode in ('raw', 'deterministic', 'semantic', 'full'):
        accepted, seconds, calls = [], [], []
        for row in data:
            ok, elapsed, count = judge(row, mode)
            accepted.append(ok)
            seconds.append(elapsed)
            calls.append(count)
            details.append({'id': row['id'], 'mode': mode, 'accepted': ok, 'acceptable': row['acceptable'],
                            'category': row['category'], 'mock_provider_calls': count})
        counts = confusion([r['acceptable'] for r in data], accepted)
        good = counts['true_accept'] + counts['false_reject']
        bad = counts['false_accept'] + counts['true_reject']
        total_accepted = sum(accepted)
        selected = [r for r, ok in zip(data, accepted) if ok]
        ratio = lambda a, b: a / b if b else None
        retained = [ratio(len(protected(r['source']) & protected(r['candidate'])), len(protected(r['source']))) for r in selected]
        introduced = [ratio(len(protected(r['candidate']) - protected(r['source'])), len(protected(r['candidate']))) for r in selected]
        mean = lambda rows: float(np.mean([r for r in rows if r is not None])) if any(r is not None for r in rows) else None
        lists = [r for r in selected if any(line.startswith('– ') for line in r['source'].splitlines())]
        list_count = lambda text: sum(line.startswith('– ') for line in text.splitlines())
        results.append({'mode': mode, **counts, 'acceptance_rate': total_accepted / len(data),
                        'false_acceptance_rate': ratio(counts['false_accept'], bad),
                        'false_rejection_rate': ratio(counts['false_reject'], good),
                        'quality_among_accepted': ratio(counts['true_accept'], total_accepted),
                        'detected_corruption_rate': ratio(counts['true_reject'], bad),
                        'protected_value_retention_among_accepted': mean(retained),
                        'unsupported_value_introduction_among_accepted': mean(introduced),
                        'list_structure_preservation_among_accepted': mean([list_count(r['source']) == list_count(r['candidate']) for r in lists]),
                        'labelled_semantic_consistency_among_accepted': ratio(counts['true_accept'], total_accepted),
                        'fixture_latency_p50_ms': float(np.percentile(seconds, 50) * 1000),
                        'fixture_latency_p95_ms': float(np.percentile(seconds, 95) * 1000),
                        'mock_provider_calls': sum(calls), 'real_llm_calls': 0, 'token_usage': None, 'cost': None})
    return results, details


def main():
    data = json.loads(DATA.read_text(encoding='utf-8'))
    results, details = evaluate(data)
    out = Path('evaluation/results/reliability')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'results.json').write_text(json.dumps({'evidence_type': 'fixed_candidates_and_scripted_reviews',
                                                'model': None, 'paid_api_calls': 0, 'results': results}, indent=2), encoding='utf-8')
    (out / 'decisions.json').write_text(json.dumps(details, indent=2), encoding='utf-8')
    with (out / 'results.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
