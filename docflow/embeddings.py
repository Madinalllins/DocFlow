"""Local, optional section embeddings and similarity ranking."""
import math
import os
import threading
import time
from pathlib import Path

MODEL = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
REVISION = 'e8f8c211226b894fcb81acc59f3b34ba3efd5f42'
MODEL_VERSION = MODEL + '@' + REVISION + ':heading-mean-l2-128:v2'
MAX_LENGTH = 128
_model = None
_lock = threading.Lock()

def load_onnx():
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer
    import onnxruntime as ort
    files = {name: hf_hub_download(MODEL, name, revision=REVISION, local_files_only=True)
             for name in ('tokenizer.json', 'onnx/model.onnx')}
    tokenizer = Tokenizer.from_file(files['tokenizer.json'])
    tokenizer.enable_truncation(max_length=MAX_LENGTH)
    tokenizer.enable_padding(pad_id=tokenizer.token_to_id('<pad>'), pad_token='<pad>')
    options = ort.SessionOptions()
    options.intra_op_num_threads = max(1, min(8, int(os.environ.get('DOCFLOW_INFERENCE_THREADS', '2'))))
    options.inter_op_num_threads = 1
    return tokenizer, ort.InferenceSession(files['onnx/model.onnx'], sess_options=options, providers=['CPUExecutionProvider'])

def load_sentence_transformer():
    from huggingface_hub import hf_hub_download
    from sentence_transformers import SentenceTransformer
    weights = hf_hub_download(MODEL, 'model.safetensors', revision=REVISION, local_files_only=True)
    encoder = SentenceTransformer(str(Path(weights).parent), local_files_only=True, device='cpu')
    encoder.max_seq_length = MAX_LENGTH
    return 'sentence-transformers', encoder

def model():
    global _model
    with _lock:
        if _model is None:
            try:
                _model = load_onnx()
            except Exception:
                try:
                    _model = load_sentence_transformer()
                except Exception as exc:
                    raise RuntimeError('Локальная модель не установлена. Следуйте инструкции в README.') from exc
        return _model

def encode_onnx(session, tokenizer, chunks):
    import numpy as np
    encoded = tokenizer.encode_batch(chunks)
    fields = {'input_ids': 'ids', 'attention_mask': 'attention_mask', 'token_type_ids': 'type_ids'}
    feeds = {entry.name: np.asarray([getattr(row, fields[entry.name]) for row in encoded], dtype=np.int64)
             for entry in session.get_inputs()}
    tokens = session.run(None, feeds)[0]
    mask = np.asarray([row.attention_mask for row in encoded], dtype=np.float32)[..., None]
    pooled = (tokens * mask).sum(axis=1) / np.maximum(mask.sum(axis=1), 1e-12)
    return pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)

def embed_document(doc, progress=None):
    def report(phase, done=0, total=0, eta_seconds=None):
        if progress:
            progress(dict(phase=phase, done=done, total=total, eta_seconds=eta_seconds))
    report('loading')
    backend = model()
    report('preparing')
    chunks, sections = [], []
    for index, heading in enumerate(doc.headers):
        title = heading['text'].strip()
        if title:
            chunks.append(title)
            sections.append(index)
    if not chunks:
        report('done')
        return []
    vectors = []
    report('encoding', 0, len(chunks))
    started = time.monotonic()
    for start in range(0, len(chunks), 32):
        current = chunks[start:start + 32]
        if backend[0] == 'sentence-transformers':
            batch = backend[1].encode(current, normalize_embeddings=True, convert_to_numpy=True)
        else:
            tokenizer, session = backend
            batch = encode_onnx(session, tokenizer, current)
        vectors.extend(batch)
        done = len(vectors)
        remaining = (time.monotonic() - started) / done * (len(chunks) - done)
        report('encoding', done, len(chunks), round(remaining))
    return [(section, [float(x) for x in vector]) for section, vector in zip(sections, vectors)]

def similarities(sources, target):
    """Calculate the best similarity for every source/template section pair."""
    grouped = {}
    for section, vector in target:
        grouped.setdefault(section, []).append(vector)
    scores = {}
    for source, sections in sources.items():
        for head, vector in sections:
            for target_head, vectors in grouped.items():
                if not vector or any(len(vector) != len(v) for v in vectors):
                    raise ValueError('Несовместимые эмбеддинги; повторите индексацию.')
                score = max(sum(a*b for a, b in zip(vector, v)) for v in vectors)
                if not math.isfinite(score):
                    raise ValueError('Некорректные эмбеддинги; повторите индексацию.')
                key = (target_head, source, head)
                scores[key] = max(score, scores.get(key, -1.0))
    return scores

def rank(sources, target, limit=3):
    """Rank source sections by the best chunk similarity for each target section."""
    scores = similarities(sources, target)
    result = []
    for target_head in sorted({key[0] for key in scores}):
        candidates = [(score, source, head) for (t, source, head), score in scores.items() if t == target_head]
        for score, source, head in sorted(candidates, key=lambda x: (-x[0], x[1], x[2]))[:limit]:
            result.append(dict(source=source, head=head, target=target_head, score=round(score, 4)))
    return result

def rank_sources(sources, target, limit=3):
    """Rank template sections by the best similarity for each source section."""
    scores = similarities(sources, target)
    result = []
    for source, head in sorted({(key[1], key[2]) for key in scores}):
        candidates = [(score, target_head) for (target_head, candidate_source, candidate_head), score in scores.items() if candidate_source == source and candidate_head == head]
        for score, target_head in sorted(candidates, key=lambda x: (-x[0], x[1]))[:limit]:
            result.append(dict(source=source, head=head, target=target_head, score=round(score, 4)))
    return result

def scores_for(sources, target, pairs):
    """Return similarities only for the links the caller already has."""
    targets, source_index = {}, {}
    for section, vector in target:
        targets.setdefault(section, []).append(vector)
    for source, sections in sources.items():
        for head, vector in sections:
            source_index.setdefault(source, {}).setdefault(head, []).append(vector)
    result = []
    for source, head, target_head in pairs:
        left, right = source_index.get(source, {}).get(head), targets.get(target_head)
        if not left or not right:
            continue
        if any(not a or not b or len(a) != len(b) for a in left for b in right):
            raise ValueError('Несовместимые эмбеддинги; повторите индексацию.')
        score = max(sum(a*b for a, b in zip(left_vector, right_vector)) for left_vector in left for right_vector in right)
        if not math.isfinite(score):
            raise ValueError('Некорректные эмбеддинги; повторите индексацию.')
        result.append(dict(source=source, head=head, target=target_head, score=round(score, 4)))
    return result
