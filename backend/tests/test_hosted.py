import hashlib
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from backend.stark.main import app
from backend.stark.db import Session, Original

def test_public_workspace_needs_no_password_or_cookie(monkeypatch):
    # A leftover configuration value must never restore the removed gate.
    monkeypatch.setenv('STARK_ACCESS_PASSWORD','obsolete-test-value')
    with TestClient(app) as client:
        assert client.get('/health').json()['auth_required'] is False
        assert client.get('/cases').status_code==200
        response=client.post('/cases',json={'title':'Public access verification'})
        assert response.status_code==201 and not client.cookies
        assert client.get('/cases/'+response.json()['id']).status_code==200
        assert client.post('/session',json={'password':'obsolete-test-value'}).status_code==404

def test_database_original_survives_fork_and_tamper_is_detected(monkeypatch):
    monkeypatch.setenv('STARK_ORIGINAL_STORE','database')
    raw=b'The Helix courier departed at 19:35 on 2026-12-18 from Cedar Gate.'
    with TestClient(app) as client:
        cid=client.post('/cases',json={'title':'Hosted archive test'}).json()['id']
        response=client.post(f'/cases/{cid}/evidence',files={'file':('original.txt',raw,'text/plain')});assert response.status_code==201
        doc=response.json()
        downloaded=client.get(f'/cases/{cid}/evidence/{doc["id"]}/original');assert downloaded.content==raw
        assert hashlib.sha256(downloaded.content).hexdigest()==doc['sha256']
        lab=client.post(f'/cases/{cid}/fork').json()['id']
        copied=client.get(f'/cases/{lab}').json()['documents'][0]
        assert client.get(f'/cases/{lab}/evidence/{copied["id"]}/original').content==raw
        with Session() as session:
            archived=session.get(Original,doc['sha256']);archived.content=b'corrupted';session.commit()
        assert client.get(f'/cases/{cid}/evidence/{doc["id"]}/original').status_code==409

@pytest.mark.skipif(__import__('importlib').util.find_spec('rapidocr_onnxruntime') is None,reason='Portable OCR package not installed')
def test_actual_portable_onnx_ocr(monkeypatch):
    from pathlib import Path
    from backend.stark.processing import process
    monkeypatch.setenv('STARK_OCR_ENGINE','onnx')
    image=Path(__file__).resolve().parents[2]/'artifacts'/'gate-note.png'
    evidence=process('ocr-hosted-test','note.png',image.read_bytes())
    assert evidence.processing['extractor']=='rapidocr-onnx'
    assert any(c['value']=='21:14' for c in evidence.claims)
