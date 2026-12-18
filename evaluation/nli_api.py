"""Fresh seeded NLI stress probes through normal upload/fork/injection/exclusion APIs."""
import os
import json
import random
import tempfile
import time
from pathlib import Path
os.environ.setdefault('STARK_NLI_DIR',str(Path(__file__).resolve().parents[1]/'data'/'models'/'nli'))
os.environ['STARK_DATA']=tempfile.mkdtemp(prefix='stark-nli-api-')
os.environ.pop('DATABASE_URL',None)
os.environ.pop('AI_BASE_URL',None)
os.environ.pop('AI_MODEL',None)
from fastapi.testclient import TestClient
from backend.stark.main import app
from backend.stark import nli
from backend.stark.extraction import valid_citation

def main():
    if not nli.available():raise SystemExit('Run python -m scripts.setup_nli')
    rng=random.Random(4027);rows=[];valid=total=0;latencies=[]
    with TestClient(app) as client:
        for i in range(12):
            location='Dock '+str(rng.randrange(1000,9999))
            positive=i%2==0
            if i%4 in (0,1):
                baseline=f'No courier entered {location} that night.'
                added=f'A courier entered {location} that night.' if positive else f'A courier may have entered {location} that night.'
            else:
                baseline=f'The courier delivered parcel {rng.randrange(10000,99999)} on 2026-10-12.'
                added=baseline.replace('delivered','never delivered')
                if not positive:added=added.replace('2026-10-12','2026-10-13')
            cid=client.post('/cases',json={'title':f'NLI API probe {i}'}).json()['id']
            response=client.post(f'/cases/{cid}/evidence',files={'file':('original.txt',baseline.encode(),'text/plain')});assert response.status_code==201
            lab=client.post(f'/cases/{cid}/fork').json()['id']
            start=time.perf_counter()
            response=client.post(f'/cases/{lab}/inject',json={'name':'unseen-nli.txt','text':added});assert response.status_code==201,response.text
            latencies.append((time.perf_counter()-start)*1000);injected=response.json()['document']['id']
            response=client.post(f'/cases/{lab}/hypotheses',json={'title':'Original account','statement':baseline});assert response.status_code==201
            state=response.json();hyp=next(h for h in state['hypotheses'] if h['origin']=='investigator')
            for d in state['documents']:
                for c in d['claims']:total+=1;valid+=valid_citation(c,d['pages'])
            detected=any(c['method']=='nli' for c in state['contradictions'])
            excluded=client.post(f'/cases/{lab}/exclusions',json={'document_ids':[injected]}).json()
            remaining=next(h for h in excluded['hypotheses'] if h['id']==hyp['id'])
            assert remaining['challenging_clusters']==0 and remaining['supporting_clusters']==1
            assert client.get(f'/cases/{cid}').json()['stats']['documents']==1
            rows.append({'index':i,'expected':positive,'predicted':detected,'supporting_clusters':hyp['supporting_clusters'],
                'challenging_clusters':hyp['challenging_clusters'],'exclusion_recomputed':True})
    tp=sum(r['predicted'] and r['expected'] for r in rows);fp=sum(r['predicted'] and not r['expected'] for r in rows);fn=sum(not r['predicted'] and r['expected'] for r in rows)
    p=tp/(tp+fp) if tp+fp else 0;r=tp/(tp+fn) if tp+fn else 0
    result={'seed':4027,'probes':12,'tp':tp,'fp':fp,'fn':fn,'precision':p,'recall':r,'f1':2*p*r/(p+r) if p+r else 0,
        'valid_citations':valid,'total_citations':total,'citation_validity':valid/total,
        'injection_latency_ms':{'median':round(sorted(latencies)[6],2),'p95':round(sorted(latencies)[11],2)},
        'scope':'TestClient injection includes database, local NLI and hypothesis generation. First probe includes cold model loading; not TCP/network latency.',
        'limitations':['Generated templates with fresh dock and parcel identifiers; not broad-language accuracy.','Evaluator annotations are not sent to the detector.'],
        'cases':rows}
    Path(__file__).with_name('nli-api-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
