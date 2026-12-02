"""TF-IDF, BM25 and pinned production-encoder evaluation.

Run: python -m evaluation.retrieval --backend all --out evaluation/results/retrieval
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
import platform
import re
import statistics
from importlib import metadata as package_metadata
import threading
import time
from pathlib import Path

import numpy as np
import psutil

from .metrics import aggregate, query_metrics

DATA = Path(__file__).parent / 'data' / 'retrieval.json'


def tokens(text):
    return re.findall(r'\w+', text.casefold())


class Lexical:
    def __init__(self, documents, method):
        self.method = method
        self.docs = [Counter(tokens(d)) for d in documents]
        self.df = Counter(word for doc in self.docs for word in doc)
        self.n = len(documents)
        self.lengths = [sum(doc.values()) for doc in self.docs]
        self.avg = statistics.mean(self.lengths)
        self.idf = {word: math.log((1 + self.n) / (1 + df)) + 1 for word, df in self.df.items()}
        self.norms = [math.sqrt(sum((tf * self.idf[w]) ** 2 for w, tf in doc.items())) for doc in self.docs]

    def scores(self, query):
        q = Counter(tokens(query))
        if self.method == 'bm25':
            k1, b = 1.5, .75
            return np.asarray([sum(math.log(1 + (self.n - self.df[w] + .5) / (self.df[w] + .5)) *
                                   doc[w] * (k1 + 1) / (doc[w] + k1 * (1 - b + b * length / self.avg))
                                   for w in q if doc[w]) for doc, length in zip(self.docs, self.lengths)])
        qnorm = math.sqrt(sum((tf * self.idf.get(w, 0)) ** 2 for w, tf in q.items()))
        return np.asarray([sum(tf * q[w] * self.idf[w] ** 2 for w, tf in doc.items()) / max(norm * qnorm, 1e-12)
                           for doc, norm in zip(self.docs, self.norms)])


class Semantic:
    def __init__(self, documents):
        from docflow import embeddings
        self.backend = embeddings.model()
        self.vectors = self.encode(documents)

    def encode(self, texts, batch_size=32):
        from docflow.embeddings import encode_onnx
        if self.backend[0] == 'sentence-transformers':
            return self.backend[1].encode(texts, batch_size=batch_size, normalize_embeddings=True, convert_to_numpy=True)
        return np.vstack([encode_onnx(self.backend[1], self.backend[0], texts[i:i + batch_size]) for i in range(0, len(texts), batch_size)])

    def scores(self, query):
        return self.vectors @ self.encode([query])[0]


class PeakMemory:
    def __enter__(self):
        self.peak = 0
        self.stop = threading.Event()
        def sample():
            while not self.stop.wait(.01):
                self.peak = max(self.peak, psutil.Process().memory_info().rss)
        self.thread = threading.Thread(target=sample, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.peak = max(self.peak, psutil.Process().memory_info().rss)
        self.stop.set()
        self.thread.join()


def ranked_ids(scores, ids, threshold):
    order = sorted(range(len(ids)), key=lambda i: (-float(scores[i]), ids[i]))
    return [ids[i] for i in order if float(scores[i]) >= threshold]


def choose_threshold(results):
    # Development-only decision: best balanced answerability accuracy.
    candidates = sorted({float(max(r['scores'])) for r in results})
    candidates += [float('-inf'), max(candidates) + 1e-6]
    def accuracy(t):
        yes = [max(r['scores']) >= t for r in results if r['relevant']]
        no = [max(r['scores']) < t for r in results if not r['relevant']]
        return (statistics.mean(yes) + statistics.mean(no)) / 2
    return max(candidates, key=lambda t: (accuracy(t), t))


def run(backend, data):
    ids = [d['id'] for d in data['documents']]
    texts = [d['text'] for d in data['documents']]
    with PeakMemory() as memory:
        start = time.perf_counter()
        retriever = Semantic(texts) if backend == 'minilm' else Lexical(texts, backend)
        cold = time.perf_counter() - start
        # Warmup excluded from latency; lexical fit and all corpus encoding in cold time.
        retriever.scores(data['queries'][0]['text'])
        measurements = []
        for query in data['queries']:
            start = time.perf_counter()
            scores = retriever.scores(query['text'])
            ranked_ids(scores, ids, float('-inf'))
            elapsed = time.perf_counter() - start
            measurements.append({**query, 'scores': scores.tolist(), 'seconds': elapsed})
        threshold = choose_threshold([r for r in measurements if r['split'] == 'dev'])
    report, predictions = [], []
    for split in ('dev', 'test'):
        selected = [r for r in measurements if r['split'] == split]
        for policy, cutoff in [('always_rank', float('-inf')), ('dev_threshold', threshold)]:
            rows = []
            for row in selected:
                ranking = ranked_ids(row['scores'], ids, cutoff)
                rows.append(query_metrics(ranking, set(row['relevant'])))
                predictions.append({'id': row['id'], 'backend': backend, 'split': split, 'policy': policy,
                                    'ranked': ranking[:5], 'relevant': row['relevant'], 'category': row['category'],
                                    'top_score': max(row['scores']), 'latency_ms': row['seconds'] * 1000})
            latencies = [r['seconds'] * 1000 for r in selected]
            report.append({'backend': backend, 'split': split, 'policy': policy,
                           'threshold': None if policy == 'always_rank' else threshold,
                           **aggregate(rows), 'latency_p50_ms': float(np.percentile(latencies, 50)),
                           'latency_p95_ms': float(np.percentile(latencies, 95)),
                           'throughput_qps': len(selected) / sum(r['seconds'] for r in selected),
                           'cold_model_and_corpus_seconds': cold, 'process_peak_rss_mb': memory.peak / 1024 ** 2})
    return report, predictions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--backend', choices=['all', 'lexical', 'minilm'], default='lexical')
    parser.add_argument('--out', type=Path, default=Path('evaluation/results/retrieval'))
    args = parser.parse_args()
    data = json.loads(DATA.read_text(encoding='utf-8'))
    results, predictions = [], []
    for backend in (['tfidf', 'bm25', 'minilm'] if args.backend == 'all' else ['tfidf', 'bm25'] if args.backend == 'lexical' else ['minilm']):
        summary, rows = run(backend, data)
        results.extend(summary)
        predictions.extend(rows)
    from docflow.embeddings import MODEL_VERSION
    canonical = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
    metadata = {'seed': 17, 'dataset_sha256': hashlib.sha256(canonical).hexdigest(),
                'model': MODEL_VERSION, 'platform': platform.system(), 'python': platform.python_version(),
                'cpu': platform.processor(), 'logical_cpus': psutil.cpu_count(), 'ram_gb': psutil.virtual_memory().total / 1024 ** 3,
                'timing': 'Sequential warm score+sort queries; full-process sampled RSS, not incremental RAM; no network in timed region',
                'versions': {name: package_metadata.version(name) for name in ('numpy', 'psutil')},
                'sample_protocol': '220 fixed queries, one warmup, one sequential timed pass; inference is deterministic; no test-set tuning'}
    for name in ('onnxruntime', 'tokenizers', 'huggingface-hub', 'sentence-transformers', 'transformers', 'torch'):
        try:
            metadata['versions'][name] = package_metadata.version(name)
        except package_metadata.PackageNotFoundError:
            pass
    if not metadata['cpu'] and Path('/proc/cpuinfo').exists():
        metadata['cpu'] = next((line.split(':', 1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines()
                                if line.startswith('model name')), 'unreported')
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'results.json').write_text(json.dumps({'metadata': metadata, 'results': results}, indent=2), encoding='utf-8')
    (args.out / 'predictions.json').write_text(json.dumps(predictions, ensure_ascii=False, indent=2), encoding='utf-8')
    with (args.out / 'results.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
