"""Local CPU transformer embeddings. No remote inference or evidence transmission."""
from functools import lru_cache
from pathlib import Path
import os
from threading import Lock
from .db import DATA

MODEL=Path(os.getenv('STARK_MODEL_DIR',str(DATA/'models'/'minilm')))
_lock=Lock()

def available():return (MODEL/'model.onnx').exists() and (MODEL/'tokenizer.json').exists()

@lru_cache(maxsize=1)
def runtime():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    options=ort.SessionOptions();options.intra_op_num_threads=2
    session=ort.InferenceSession(str(MODEL/'model.onnx'),sess_options=options,providers=['CPUExecutionProvider'])
    tokenizer=Tokenizer.from_file(str(MODEL/'tokenizer.json'))
    tokenizer.enable_truncation(max_length=256);tokenizer.enable_padding(pad_id=0,pad_token='[PAD]')
    return session,tokenizer

@lru_cache(maxsize=4096)
def vector(text):
    import numpy as np
    with _lock:
        session,tokenizer=runtime();encoding=tokenizer.encode(text)
    values={'input_ids':np.array([encoding.ids],dtype=np.int64),'attention_mask':np.array([encoding.attention_mask],dtype=np.int64),
        'token_type_ids':np.array([encoding.type_ids],dtype=np.int64)}
    output=session.run(None,{i.name:values[i.name] for i in session.get_inputs()})[0]
    mask=values['attention_mask'][...,None]
    pooled=(output*mask).sum(axis=1)/np.maximum(mask.sum(axis=1),1)
    result=pooled[0]/max(float(np.linalg.norm(pooled[0])),1e-9)
    return tuple(float(x) for x in result)

def similarity(a,b):
    va,vb=vector(a),vector(b)
    return sum(x*y for x,y in zip(va,vb))
