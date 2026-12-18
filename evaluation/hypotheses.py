"""Actual model/API hypothesis evaluation, with labels isolated from inference."""
import os
import json
import tempfile
import time
from pathlib import Path
os.environ.setdefault('STARK_NLI_DIR',str(Path(__file__).resolve().parents[1]/'data'/'models'/'nli'))
os.environ['STARK_DATA']=tempfile.mkdtemp(prefix='stark-hypothesis-eval-')
os.environ.pop('DATABASE_URL',None)
os.environ.pop('AI_BASE_URL',None)
os.environ.pop('AI_MODEL',None)
from fastapi.testclient import TestClient
from backend.stark.main import app
from backend.stark import nli
from backend.stark.extraction import valid_citation

def main():
    if not nli.available():raise SystemExit('Run python -m scripts.setup_nli before hypothesis evaluation')
    labels=json.loads(Path(__file__).with_name('hypothesis-fixtures.json').read_text());rows=[];valid=total=0
    with TestClient(app) as client:
        for f in labels:
            cid=client.post('/cases',json={'title':'Hypothesis evaluation / '+f['id']}).json()['id']
            response=client.post(f'/cases/{cid}/evidence',files={'file':('evidence.txt',f['evidence'].encode(),'text/plain')});assert response.status_code==201
            start=time.perf_counter()
            response=client.post(f'/cases/{cid}/hypotheses',json={'title':'Account under test','statement':f['hypothesis']});assert response.status_code==201,response.text
            elapsed=(time.perf_counter()-start)*1000
            state=response.json();h=next(h for h in state['hypotheses'] if h['origin']=='investigator')
            relations=h['relations'];predicted=relations[0]['relation'] if relations else 'unresolved'
            by_id={c['id']:c for c in state['claims']}
            for relation in relations:
                c=by_id[relation['claim_id']];d=next(d for d in state['documents'] if d['id']==c['document_id'])
                total+=1;valid+=valid_citation(c,d['pages'])
            rows.append({'id':f['id'],'expected':f['relation'],'predicted':predicted,'methods':sorted({r['method'] for r in relations}),'latency_ms':round(elapsed,2)})
    classes=['supports','challenges','neutral','context-different','unresolved'];metrics={}
    for label in classes:
        tp=sum(r['expected']==label and r['predicted']==label for r in rows);fp=sum(r['expected']!=label and r['predicted']==label for r in rows);fn=sum(r['expected']==label and r['predicted']!=label for r in rows)
        precision=tp/(tp+fp) if tp+fp else 0;recall=tp/(tp+fn) if tp+fn else 0
        metrics[label]={'tp':tp,'fp':fp,'fn':fn,'precision':round(precision,4),'recall':round(recall,4),'f1':round(2*precision*recall/(precision+recall),4) if precision+recall else 0}
    result={'model':nli.status(),'fixtures':len(rows),'accuracy':sum(r['expected']==r['predicted'] for r in rows)/len(rows),
        'metrics':metrics,'valid_citations':valid,'total_citations':total,'citation_validity':valid/total if total else 0,
        'limitations':['Small development set; not general causal reasoning or independent validation.','Unretrieved or qualified evidence remains unresolved.'],'cases':rows}
    Path(__file__).with_name('hypothesis-results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
