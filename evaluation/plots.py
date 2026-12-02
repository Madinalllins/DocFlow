"""Render result artifacts, without inventing absent model measurements."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def main():
    root = Path('evaluation/results')
    out = root / 'figures'
    out.mkdir(exist_ok=True)
    summaries = []
    for path in (root / 'retrieval').glob('*.json'):
        if path.name == 'results.json':
            summaries.extend(json.loads(path.read_text())['results'])
    if summaries:
        rows = [r for r in summaries if r['split'] == 'test' and r['policy'] == 'always_rank']
        fig, ax = plt.subplots(figsize=(8, 4), layout='constrained')
        x = np.arange(len(rows))
        for shift, metric in [(-.24, 'hit@1'), (0, 'recall@3'), (.24, 'mrr')]:
            ax.bar(x + shift, [r[metric] for r in rows], .24, label=metric)
        ax.set_xticks(x, [r['backend'] for r in rows])
        ax.set_ylim(0, 1)
        ax.set_ylabel('Answerable test-query macro score')
        ax.set_title('Synthetic heading retrieval: held-out topic families')
        ax.legend()
        fig.savefig(out / 'retrieval.png', dpi=160)
        plt.close(fig)
    path = root / 'reliability/results.json'
    if path.exists():
        rows = json.loads(path.read_text())['results']
        fig, axes = plt.subplots(1, 4, figsize=(12, 3.4), layout='constrained')
        for ax, row in zip(axes, rows):
            matrix = np.asarray([[row['true_accept'], row['false_reject']], [row['false_accept'], row['true_reject']]])
            ax.imshow(matrix, cmap='Blues', vmin=0, vmax=36)
            for (y, x), value in np.ndenumerate(matrix):
                ax.text(x, y, str(value), ha='center', va='center')
            ax.set_title(row['mode'])
            ax.set_xticks([0, 1], ['accept', 'reject'])
            ax.set_yticks([0, 1], ['valid', 'invalid'])
        fig.suptitle('Fixed-candidate validator ablation — scripted review, NOT live LLM performance')
        fig.savefig(out / 'reliability-confusion.png', dpi=160)
        plt.close(fig)
    path = root / 'performance/results.json'
    if path.exists():
        rows = json.loads(path.read_text())['measurements']
        fig, ax = plt.subplots(figsize=(7, 4), layout='constrained')
        for row in rows:
            ax.plot([r['batch_size'] for r in row['batches']], [r['documents_per_second'] for r in row['batches']], marker='o', label=row['backend'])
        ax.set_xlabel('Batch size')
        ax.set_ylabel('Headings / second')
        ax.set_title('CPU encoding throughput: 64 headings, median of 3')
        ax.legend()
        fig.savefig(out / 'cpu-throughput.png', dpi=160)
        plt.close(fig)


if __name__ == '__main__':
    main()
