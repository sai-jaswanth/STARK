"""Bounded, local cross-encoder inference. Relation scores are NOT truth probabilities."""
import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path
from threading import Lock
from .db import DATA

MODEL = Path(os.getenv('STARK_NLI_DIR', str(DATA / 'models' / 'nli')))
THRESHOLD = .85
MAX_PAIRS = 96
MODEL_ID = 'cross-encoder/nli-MiniLM2-L6-H768'
REVISION = 'b95119ce93d3e065de6214e38cd4a97b0f2f2c6d'
_lock = Lock()

def available():
    return os.getenv('STARK_NLI_ENABLED', '1') != '0' and all((MODEL / f).is_file() for f in ('model.onnx', 'tokenizer.json', 'config.json', 'manifest.json'))

@lru_cache(maxsize=1)
def runtime():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    manifest = json.loads((MODEL / 'manifest.json').read_text())
    if manifest['repository'] != MODEL_ID or manifest['revision'] != REVISION: raise ValueError('Unsupported NLI revision')
    for name, digest in manifest['files'].items():
        if name not in {'model.onnx', 'tokenizer.json', 'config.json'}: raise ValueError('Invalid NLI manifest')
        if hashlib.sha256((MODEL / name).read_bytes()).hexdigest() != digest: raise ValueError('NLI checksum mismatch')
    config = json.loads((MODEL / 'config.json').read_text())
    labels = {int(k): v for k, v in config['id2label'].items()}
    if set(labels.values()) != {'contradiction', 'entailment', 'neutral'}: raise ValueError('Unsupported NLI labels')
    options = ort.SessionOptions(); options.intra_op_num_threads = 2
    session = ort.InferenceSession(str(MODEL / 'model.onnx'), sess_options=options, providers=['CPUExecutionProvider'])
    tokenizer = Tokenizer.from_file(str(MODEL / 'tokenizer.json'))
    tokenizer.no_truncation()
    tokenizer.enable_padding(pad_id=config['pad_token_id'], pad_token='<pad>')
    return session, tokenizer, labels

@lru_cache(maxsize=4096)
def _pair(left, right):
    import numpy as np
    session, tokenizer, labels = runtime()
    with _lock:
        encodings = tokenizer.encode_batch([(left, right), (right, left)])
    if any(len(e.ids) > 512 for e in encodings): raise ValueError('NLI token budget exceeded; no truncated verdict issued')
    values = {'input_ids': np.array([e.ids for e in encodings], dtype=np.int64),
        'attention_mask': np.array([e.attention_mask for e in encodings], dtype=np.int64),
        'token_type_ids': np.array([e.type_ids for e in encodings], dtype=np.int64)}
    logits = session.run(None, {i.name: values[i.name] for i in session.get_inputs()})[0]
    if logits.shape != (2, 3) or not np.isfinite(logits).all(): raise ValueError('Invalid NLI logits')
    weights = np.exp(logits - logits.max(axis=1, keepdims=True))
    probabilities = weights / weights.sum(axis=1, keepdims=True)
    return tuple({labels[i]: round(float(row[i]), 6) for i in range(3)} for row in probabilities)

def classify(premise, hypothesis):
    if not available(): raise RuntimeError('NLI model is not installed or enabled')
    if not premise.strip() or not hypothesis.strip() or max(len(premise), len(hypothesis)) > 1800:
        raise ValueError('NLI text budget exceeded')
    left, right = sorted((premise, hypothesis))
    forward, reverse = _pair(left, right)
    if premise != left: forward, reverse = reverse, forward
    return {'forward': forward, 'reverse': reverse, 'contradiction_score': min(forward['contradiction'], reverse['contradiction']),
        'model': MODEL_ID, 'revision': REVISION, 'threshold': THRESHOLD}

def status():
    return {'available': available(), 'model': MODEL_ID, 'revision': REVISION, 'threshold': THRESHOLD,
        'max_pairs': MAX_PAIRS, 'score_meaning': 'uncalibrated NLI relation score, not truth probability'}
