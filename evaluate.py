"""Run the labelled Russian corpus through the configured external model."""
import argparse
import getpass
import json
from pathlib import Path
from time import perf_counter
from docflow.ai import Service, reviewed

def main():
    parser = argparse.ArgumentParser(description='Оценка рерайта на девяти учебных фрагментах')
    parser.add_argument('--base', required=True)
    parser.add_argument('--model', required=True)
    parser.add_argument('--ask-key', action='store_true')
    parser.add_argument('--no-think', action='store_true')
    parser.add_argument('--out', type=Path, default=Path('evaluation.json'))
    args = parser.parse_args()
    svc = Service(args.base, args.model, getpass.getpass('Ключ доступа: ') if args.ask_key else '', args.no_think)
    cases = json.loads((Path(__file__).parent / 'eval' / 'cases.json').read_text(encoding='utf-8'))
    rows = []
    for case in cases:
        row = {'id': case['id'], 'rule': case['rule'], 'source': case['source']}
        start = perf_counter()
        try:
            result = reviewed(case['source'], case['rule'], case.get('instruction', ''), svc)
            missing = [s for s in case['anchors'] if s.casefold() not in result.casefold()]
            ratio = len(result) / len(case['source'])
            row.update(output=result, accepted=True, missing_anchors=missing, length_ratio=round(ratio, 3))
            if case['rule'] == 'shorten':
                row['in_length_band'] = 0.35 <= ratio <= 0.7
            if case['rule'] == 'expand':
                row['in_length_band'] = 1.5 <= ratio <= 2
        except ValueError as exc:
            row.update(accepted=False, error=str(exc))
        row['seconds'] = round(perf_counter() - start, 2)
        rows.append(row)
    accepted = [r for r in rows if r['accepted']]
    summary={'total':len(rows),'accepted':len(accepted),'accepted_with_all_anchors':sum(not r['missing_anchors'] for r in accepted),
             'length_tests':sum(c['rule'] in ('shorten','expand') for c in cases),'in_length_band':sum(r.get('in_length_band',False) for r in rows)}
    args.out.write_text(json.dumps({'model': args.model, 'summary': summary, 'cases': rows}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))
if __name__ == '__main__':
    main()
