"""Randomized API stress evaluation. Labels are never sent in upload/injection requests."""
import os
import tempfile
import json
import random
import time
from pathlib import Path
os.environ['STARK_DATA']=tempfile.mkdtemp(prefix='stark-api-eval-')
os.environ.pop('DATABASE_URL',None)
os.environ.pop('AI_BASE_URL',None)
os.environ.pop('AI_MODEL',None)
from fastapi.testclient import TestClient
from backend.stark.main import app
from backend.stark.extraction import valid_citation

def main():
    rng=random.Random(1729);timings=[];rows=[];valid=total=0
    with TestClient(app) as client:
        for i in range(20):
            subject=f'NX-{rng.randrange(10000,99999)} courier'
            original_time=f'{rng.randrange(1,12):02d}:{rng.randrange(0,60):02d}'
            changed_time=f'{rng.randrange(13,23):02d}:{rng.randrange(0,60):02d}'
            number=rng.randrange(2,40)
            baseline=f'Incident date: 2026-09-19\nThe {subject} departed at {original_time} on 2026-09-19 from Cedar Gate.\nThe {subject} carried {number} sealed drums.'
            conflicting=i%2==0
            # Non-conflict controls are scheduled departures plus quantities in a different unit.
            synthetic=(f'Incident date: 2026-09-19\nThe {subject} departed at {changed_time} on 2026-09-19 from Alder Gate.\nThe {subject} carried {number+3} sealed drums.' if conflicting else
                f'Incident date: 2026-09-19\nThe {subject} was scheduled to depart at {changed_time} on 2026-09-19 from Alder Gate.\nThe {subject} carried {number+3} sample boxes.')
            case=client.post('/cases',json={'title':f'Randomized evaluation {i}'}).json()['id']
            start=time.perf_counter()
            upload=client.post(f'/cases/{case}/evidence',files={'file':('original.txt',baseline.encode(),'text/plain')})
            assert upload.status_code==201,upload.text
            lab=client.post(f'/cases/{case}/fork').json()['id']
            response=client.post(f'/cases/{lab}/inject',json={'name':'unseen.txt','text':synthetic})
            assert response.status_code==201,response.text
            result=response.json();timings.append((time.perf_counter()-start)*1000)
            state=client.get(f'/cases/{lab}').json()
            for d in state['documents']:
                total+=len(d['claims']);valid+=sum(valid_citation(c,d['pages']) for c in d['claims'])
            predicted=result['after']['contradictions']>0
            excluded=client.post(f'/cases/{lab}/exclusions',json={'document_ids':[result['document']['id']]}).json()
            assert excluded['stats']['contradictions']==0
            assert client.get(f'/cases/{case}').json()['stats']['documents']==1
            rows.append({'seed_index':i,'expected':conflicting,'predicted':predicted,'detected_pairs':result['after']['contradictions']})
        # Exercise the actual local image OCR adapter and image-reuse detector through multipart HTTP.
        image=Path('artifacts/gate-note.png')
        ocr=None
        if image.exists():
            case=client.post('/cases',json={'title':'OCR API evaluation'}).json()['id']
            start=time.perf_counter()
            r=client.post(f'/cases/{case}/evidence',files={'file':('gate-note.png',image.read_bytes(),'image/png')})
            assert r.status_code==201,r.text
            first=r.json();assert any(c['value']=='21:14' for c in first['claims'])
            latency=(time.perf_counter()-start)*1000
            second=client.post(f'/cases/{case}/evidence',files={'file':('gate-note-copy.png',image.read_bytes(),'image/png')})
            assert second.status_code==201
            state=client.get(f'/cases/{case}').json();assert state['echoes'] and state['stats']['source_clusters']==1
            ocr={'adapter':first['processing']['extractor'],'claims':len(first['claims']),'upload_latency_ms':round(latency,2),'image_reuse_detected':True}
    tp=sum(r['predicted'] and r['expected'] for r in rows);fp=sum(r['predicted'] and not r['expected'] for r in rows);fn=sum(not r['predicted'] and r['expected'] for r in rows)
    result={'seed':1729,'probes':len(rows),'scope':'generated English templates with fresh entities/times/counts, 10 injections and 10 context controls; not general-language accuracy',
        'tp':tp,'fp':fp,'fn':fn,'precision':tp/(tp+fp) if tp+fp else 0,'recall':tp/(tp+fn) if tp+fn else 0,
        'citation_validity':valid/total,'valid_citations':valid,'total_citations':total,
        'latency_ms':{'median':round(sorted(timings)[len(timings)//2],2),'p95':round(sorted(timings)[int(len(timings)*.95)],2)},
        'latency_scope':'TestClient upload + extraction + database commit + fork + injection + analysis; excludes TCP/network and provider calls',
        'ocr':ocr,'cases':rows}
    result['f1']=2*result['precision']*result['recall']/(result['precision']+result['recall']) if result['precision']+result['recall'] else 0
    Path(__file__).with_name('integration-results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='cases'},indent=2))
if __name__=='__main__':main()
