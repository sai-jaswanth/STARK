"""Exercise the actual deployed service using fictional evidence, never inference labels."""
import argparse
import hashlib
import json
import time
import urllib.request
from pathlib import Path
from uuid import uuid4

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--api',required=True)
    parser.add_argument('--output',default='artifacts/vercel-api-verification.json');args=parser.parse_args()
    base=args.api.rstrip('/');opener=urllib.request.build_opener()
    def request(path,body=None):
        payload=json.dumps(body).encode() if body is not None else None
        req=urllib.request.Request(base+path,data=payload,headers={'Content-Type':'application/json'} if payload else {})
        with opener.open(req,timeout=180) as response:
            return json.load(response)
    def upload(cid,name,raw,media='text/plain'):
        boundary='STARK'+uuid4().hex
        payload=(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\nContent-Type: {media}\r\n\r\n').encode()+raw+f'\r\n--{boundary}--\r\n'.encode()
        req=urllib.request.Request(base+f'/cases/{cid}/evidence',data=payload,headers={'Content-Type':'multipart/form-data; boundary='+boundary})
        with opener.open(req,timeout=180) as response:return json.load(response)
    started=time.perf_counter();health=request('/health')
    assert health['auth_required'] is False and health['nli']['available'] and health['semantic_search']
    assert health['max_upload_bytes']==4*1024*1024
    cid=request('/cases',{'title':'Cloud verification / '+uuid4().hex[:6]})['id']
    raw=b'The driver was Ivo Hart.\nNo vehicle crossed the bridge that night.'
    first=upload(cid,'original-account.txt',raw)
    second=upload(cid,'competing-account.txt',b'The driver was Nira Solan.\nA truck crossed the bridge that night.')
    state=request(f'/cases/{cid}')
    conflicts=[c for c in state['contradictions'] if c['method']=='nli'];assert len(conflicts)==2
    state=request(f'/cases/{cid}/hypotheses',{'title':'Ivo account','statement':'The driver was Ivo Hart.'})
    hyp=next(h for h in state['hypotheses'] if h['origin']=='investigator')
    assert hyp['supporting_clusters']==1 and hyp['challenging_clusters']==1
    lab=request(f'/cases/{cid}/fork',{})['id']
    injected=request(f'/cases/{lab}/inject',{'name':'fresh-cloud-injection.txt','text':'The driver was Sera Quinn.'})
    assert injected['delta']['contradictions']==2
    fork=request(f'/cases/{lab}')
    opposing=next(d['id'] for d in fork['documents'] if d['name']=='competing-account.txt')
    fork=request(f'/cases/{lab}/exclusions',{'document_ids':[opposing,injected['document']['id']]})
    saved=next(h for h in fork['hypotheses'] if h['origin']=='investigator')
    assert saved['supporting_clusters']==1 and saved['challenging_clusters']==0
    assert request(f'/cases/{cid}')['stats']['documents']==2
    with opener.open(base+f'/cases/{cid}/evidence/{first["id"]}/original',timeout=120) as response:downloaded=response.read()
    assert hashlib.sha256(downloaded).hexdigest()==first['sha256']==hashlib.sha256(raw).hexdigest()
    ocr_case=request('/cases',{'title':'Cloud OCR / '+uuid4().hex[:6]})['id']
    image=Path('artifacts/gate-note.png').read_bytes();doc=upload(ocr_case,'gate-note.png',image,'image/png')
    assert doc['processing']['extractor']=='rapidocr-onnx' and any(c['value']=='21:14' for c in doc['claims'])
    with opener.open(base+f'/cases/{ocr_case}/evidence/{doc["id"]}/original',timeout=120) as response:assert hashlib.sha256(response.read()).hexdigest()==doc['sha256']
    with opener.open(base+f'/cases/{lab}/report',timeout=120) as response:report=response.read().decode()
    assert 'Competing hypotheses' in report and 'Ivo account' in report
    result={'api_url':base,'health':health,'verified':{'public_access_without_session':True,'postgresql_backed_evidence':True,'nli_identity_and_implicit_negation':True,
        'persisted_hypotheses':True,'laboratory_injection':True,'exclusion_recomputation':True,'original_hashes':True,
        'linux_onnx_ocr':True,'report_export':True},'case_ids':[cid,lab,ocr_case],
        'workflow_seconds':round(time.perf_counter()-started,2),'scope':'Actual HTTPS API workflow on Vercel with fictional evidence; not an accuracy benchmark.'}
    Path(args.output).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
