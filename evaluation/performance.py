"""CPU backend comparison in separate child processes; no model downloads."""
import argparse
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time

import numpy as np

from .retrieval import PeakMemory


def child(backend):
    import psutil
    from docflow.embeddings import load_onnx, load_sentence_transformer, encode_onnx, MODEL_VERSION
    data = json.loads((Path(__file__).parent / 'data/retrieval.json').read_text(encoding='utf-8'))
    texts = [d['text'] for d in data['documents']][:64]
    with PeakMemory() as memory:
        start = time.perf_counter()
        if backend == 'onnx':
            tokenizer, session = load_onnx()
            encode = lambda batch: encode_onnx(session, tokenizer, batch)
        else:
            import torch
            torch.set_num_threads(2)
            model = load_sentence_transformer()[1]
            encode = lambda batch: model.encode(batch, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
        load_seconds = time.perf_counter() - start
        start = time.perf_counter()
        first = encode(texts[:1])
        first_seconds = time.perf_counter() - start
        results = []
        for size in (1, 8, 32):
            timings = []
            with PeakMemory() as batch_memory:
                for _ in range(3):
                    start = time.perf_counter()
                    vectors = np.vstack([encode(texts[i:i + size]) for i in range(0, len(texts), size)])
                    timings.append(time.perf_counter() - start)
            results.append({'batch_size': size, 'documents': len(texts),
                            'median_seconds': statistics.median(timings),
                            'peak_process_rss_mb': batch_memory.peak / 1024 ** 2,
                            'documents_per_second': len(texts) / statistics.median(timings)})
        long = encode(['заголовок ' * 300])
        assert vectors.shape == (64, 384)
        assert np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)
        assert np.isfinite(long).all()
    return {'backend': backend, 'model': MODEL_VERSION, 'threads': 2,
            'load_seconds': load_seconds, 'first_inference_seconds': first_seconds,
            'cold_process_note': 'OS filesystem cache not flushed; includes local model loading, excludes downloads',
            'peak_process_rss_mb': memory.peak / 1024 ** 2, 'batches': results,
            'logical_cpus': psutil.cpu_count(), 'vectors': vectors.tolist(), 'probe': first.tolist()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--child', choices=['onnx', 'sentence-transformers'])
    args = parser.parse_args()
    if args.child:
        print(json.dumps(child(args.child)))
        return
    result = []
    for backend in ('onnx', 'sentence-transformers'):
        p = subprocess.run([sys.executable, '-m', 'evaluation.performance', '--child', backend], capture_output=True, text=True, encoding='utf-8')
        if p.returncode:
            raise RuntimeError(f'{backend} benchmark failed; inspect local stderr: {p.stderr[-1500:]}')
        result.append(json.loads(p.stdout.strip().splitlines()[-1]))
    left, right = [np.asarray(row.pop('vectors')) for row in result]
    for row in result:
        row.pop('probe')
    comparison = {'max_absolute_difference': float(np.abs(left - right).max()),
                  'min_pairwise_cosine': float((left * right).sum(axis=1).min()),
                  'tolerance': 'cosine >= 0.999 and max_abs <= 0.001',
                  'passed': bool(np.all((left * right).sum(axis=1) >= .999) and np.abs(left - right).max() <= .001)}
    out = Path('evaluation/results/performance')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'results.json').write_text(json.dumps({'measurements': result, 'backend_equivalence': comparison}, indent=2), encoding='utf-8')
    print(json.dumps({'measurements': result, 'backend_equivalence': comparison}, indent=2))


if __name__ == '__main__':
    main()
