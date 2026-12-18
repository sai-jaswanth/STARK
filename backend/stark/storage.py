"""Immutable originals in PostgreSQL for serverless deployments; files for local use."""
import hashlib
import os
from pathlib import Path
from .db import Original, HOSTED

def database_archives(): return HOSTED or os.getenv('STARK_ORIGINAL_STORE') == 'database'

def preserve(session, evidence, raw):
    if not database_archives(): return
    if hashlib.sha256(raw).hexdigest() != evidence.sha256: raise ValueError('Original integrity validation failed')
    # Identical byte streams share an immutable archive; forks can share its hash reference.
    existing = session.get(Original,evidence.sha256)
    if existing is None: session.add(Original(sha256=evidence.sha256,content=raw))
    elif existing.content != raw: raise ValueError('Original archive integrity mismatch')
    temporary = Path(evidence.stored_path)
    evidence.stored_path = 'db:' + evidence.sha256
    temporary.unlink(missing_ok=True)

def read_original(session,evidence):
    if evidence.stored_path.startswith('db:'):
        archived = session.get(Original,evidence.sha256)
        if not archived: raise ValueError('Original archive is missing')
        content = archived.content
    else: content = Path(evidence.stored_path).read_bytes()
    if hashlib.sha256(content).hexdigest() != evidence.sha256: raise ValueError('Original archive failed SHA-256 verification')
    return content
