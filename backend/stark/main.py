import json
import time
from urllib.parse import quote
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from .db import Session, Investigation, Evidence, Audit, Hypothesis, init_db, uid
from .processing import process, MAX_BYTES
from .analysis import analyze, retrieve
from .provider import configuration
from .demo import DEMO
from . import semantic, nli
from .extraction import complete_claims
from . import storage

@asynccontextmanager
async def lifespan(app):
    init_db()
    yield

app=FastAPI(title='STARK Investigation API', version='1.3.0', lifespan=lifespan)

class CaseInput(BaseModel):
    title: str = Field(min_length=1,max_length=160)
    description: str = Field(default='',max_length=2000)
class Exclusions(BaseModel):
    document_ids: list[str] = Field(max_length=300)
class Question(BaseModel):
    question: str = Field(min_length=2,max_length=1000)
class Injection(BaseModel):
    name: str = Field(min_length=1,max_length=220)
    text: str = Field(min_length=12,max_length=100000)
    source: str = Field(default='Laboratory submission',max_length=200)

class HypothesisInput(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    statement: str = Field(min_length=12, max_length=1000)

def get_case(s, cid):
    case=s.get(Investigation,cid)
    if not case: raise HTTPException(404,'Investigation not found')
    return case
def documents(s,cid): return list(s.scalars(select(Evidence).where(Evidence.case_id==cid).order_by(Evidence.created_at)))
def hypotheses(s,cid): return list(s.scalars(select(Hypothesis).where(Hypothesis.case_id==cid).order_by(Hypothesis.created_at, Hypothesis.id)))
def case_json(c): return {'id':c.id,'title':c.title,'description':c.description,'kind':c.kind,'parent_id':c.parent_id,'excluded':c.excluded,'created_at':c.created_at.isoformat()}
def doc_json(d,excluded):
    return {'id':d.id,'name':d.name,'source':d.source,'sha256':d.sha256,'media_type':d.media_type,
        'pages':d.pages,'claims':complete_claims(d.pages,d.id,d.claims),'processing':d.processing,'excluded':d.id in excluded,'created_at':d.created_at.isoformat()}
def log(s,cid,action,detail): s.add(Audit(case_id=cid,action=action,detail=detail))

@app.get('/health')
def health(): return {'status':'ok','provider':configuration(),'extraction':'model' if configuration()['configured'] else 'local-rules','semantic_search':semantic.available(),'nli':nli.status(),'max_upload_bytes':MAX_BYTES,'auth_required':False,'version':'1.3.0'}

@app.get('/cases')
def cases():
    with Session() as s: return [case_json(c) for c in s.scalars(select(Investigation).order_by(Investigation.created_at))]

@app.post('/cases',status_code=201)
def create_case(body:CaseInput):
    if not body.title.strip(): raise HTTPException(422,'A title is required')
    with Session() as s:
        c=Investigation(title=body.title.strip(),description=body.description); s.add(c); s.flush()
        log(s,c.id,'case.created',{});s.commit();return case_json(c)

@app.post('/cases/demo')
def seed():
    with Session() as s:
        existing=s.scalar(select(Investigation).where(Investigation.title=='The Aster-9 Incident',Investigation.kind=='case'))
        if existing:return case_json(existing)
        c=Investigation(title='The Aster-9 Incident',description='A missing convoy. Two departure accounts. One chain of evidence. Fictional demonstration case.');s.add(c);s.flush()
        for name,source,text in DEMO:
            raw=text.encode();d=process(c.id,name,raw,source);storage.preserve(s,d,raw);s.add(d)
        log(s,c.id,'demo.loaded',{'documents':len(DEMO)});s.commit();return case_json(c)

@app.get('/cases/{cid}')
def overview(cid:str):
    with Session() as s:
        c=get_case(s,cid);docs=documents(s,cid)
        saved=hypotheses(s,cid)
        result=analyze(docs,c.excluded,saved)
        result.update(case=case_json(c),documents=[doc_json(d,c.excluded) for d in docs],provider={**configuration(),'semantic':semantic.available()},max_upload_bytes=MAX_BYTES,
            audit=[{'action':a.action,'detail':a.detail,'created_at':a.created_at.isoformat()} for a in s.scalars(select(Audit).where(Audit.case_id==cid).order_by(Audit.created_at.desc()).limit(30))])
        if c.excluded:
            baseline=analyze(docs,saved_hypotheses=saved)
            original={f['id'] for f in baseline['findings']}; current={f['id'] for f in result['findings']}
            result['counterfactual']={'baseline':baseline['stats'],'current':result['stats'], 'removed_findings':len(original-current),
                'surviving_properties':sum(any(f['subject']==g['subject'] and f['predicate']==g['predicate'] and f['value']==g['value'] for g in baseline['findings']) for f in result['findings']),
                'hypotheses':[{'id':h['id'],'statement':h['statement'],'supporting_clusters':h['supporting_clusters'],
                    'challenging_clusters':h['challenging_clusters'],'assessment':h['assessment']} for h in baseline['hypotheses']]}
        return result

@app.post('/cases/{cid}/hypotheses',status_code=201)
def add_hypothesis(cid:str,body:HypothesisInput):
    if not body.title.strip() or len(body.statement.strip())<12: raise HTTPException(422,'A title and substantive hypothesis are required')
    with Session() as s:
        get_case(s,cid)
        if len(hypotheses(s,cid)) >= 12: raise HTTPException(422,'At most 12 investigator hypotheses per case')
        h=Hypothesis(case_id=cid,title=body.title.strip(),statement=body.statement.strip());s.add(h);s.flush()
        log(s,cid,'hypothesis.created',{'hypothesis_id':h.id});s.commit()
    return overview(cid)

@app.post('/cases/{cid}/evidence',status_code=201)
def upload(cid:str,file:UploadFile=File(...),source:str=Form(default='')):
    with Session() as s:
        get_case(s,cid)
        raw=file.file.read(MAX_BYTES+1)
        try: d=process(cid,file.filename or 'evidence.txt',raw,source)
        except (ValueError,TimeoutError) as e: raise HTTPException(422,str(e))
        storage.preserve(s,d,raw);s.add(d);log(s,cid,'evidence.ingested',{'document_id':d.id,'sha256':d.sha256,'engine':d.processing['engine']});s.commit()
        return doc_json(d,[])

@app.get('/cases/{cid}/evidence/{did}/original')
def original(cid:str,did:str):
    with Session() as s:
        get_case(s,cid);d=s.get(Evidence,did)
        if not d or d.case_id!=cid:raise HTTPException(404,'Evidence not found')
        try:content=storage.read_original(s,d)
        except (ValueError,OSError):raise HTTPException(409,'The original failed integrity verification or is unavailable')
        return Response(content,media_type=d.media_type,headers={'Content-Disposition':"attachment; filename*=UTF-8''"+quote(d.name,safe=''),'X-Content-Type-Options':'nosniff'})

@app.post('/cases/{cid}/exclusions')
def exclude(cid:str,body:Exclusions):
    with Session() as s:
        c=get_case(s,cid);ids={d.id for d in documents(s,cid)}
        if set(body.document_ids)-ids: raise HTTPException(422,'Exclusions must belong to this investigation')
        c.excluded=list(dict.fromkeys(body.document_ids));log(s,cid,'counterfactual.recomputed',{'excluded':c.excluded});s.commit()
    return overview(cid)

@app.post('/cases/{cid}/fork',status_code=201)
def fork(cid:str):
    with Session() as s:
        parent=get_case(s,cid)
        c=Investigation(title=parent.title+' / Lab',description='Isolated adversarial evidence laboratory',kind='sandbox',parent_id=cid);s.add(c);s.flush()
        id_map={}
        for d in documents(s,cid):
            new_id=uid();id_map[d.id]=new_id
            # Independent row and claim identities; immutable original bytes can safely be shared.
            claims=json.loads(json.dumps(d.claims))
            for claim in claims: claim.update(document_id=new_id,id=uid()[:16])
            s.add(Evidence(id=new_id,case_id=c.id,name=d.name,source=d.source,sha256=d.sha256,stored_path=d.stored_path,
                media_type=d.media_type,pages=d.pages,claims=claims,processing=d.processing))
        c.excluded=[id_map[x] for x in parent.excluded if x in id_map]
        for h in hypotheses(s,cid):s.add(Hypothesis(case_id=c.id,title=h.title,statement=h.statement))
        log(s,c.id,'laboratory.forked',{'parent_id':cid});s.commit();return case_json(c)

@app.post('/cases/{cid}/inject',status_code=201)
def inject(cid:str,body:Injection):
    with Session() as s:
        c=get_case(s,cid)
        if c.kind!='sandbox':raise HTTPException(409,'Fork a laboratory before injecting synthetic evidence')
        before=analyze(documents(s,cid),c.excluded)
        name=body.name if body.name.lower().endswith(('.txt','.md','.csv')) else body.name+'.txt'
        try:d=process(cid,name,body.text.encode(),body.source)
        except ValueError as e:raise HTTPException(422,str(e))
        storage.preserve(s,d,body.text.encode());s.add(d);s.flush();after=analyze(documents(s,cid),c.excluded)
        delta={k:after['stats'][k]-before['stats'][k] for k in after['stats']}
        log(s,cid,'laboratory.injected',{'document_id':d.id,'delta':delta});s.commit()
        return {'document':doc_json(d,[]),'before':before['stats'],'after':after['stats'],'delta':delta}

@app.post('/cases/{cid}/ask')
def ask(cid:str,body:Question):
    with Session() as s:
        c=get_case(s,cid);docs=[d for d in documents(s,cid) if d.id not in c.excluded]
        result=analyze(docs)
        hits=retrieve(body.question,docs,result['claims'])
        hit_docs={x['document_id'] for x in hits}
        relevant={x['id'] for x in result['claims'] if x['document_id'] in hit_docs}
        conflicts=[x for x in result['contradictions'] if x['a'] in relevant or x['b'] in relevant]
        return {'mode':'hybrid-neural-retrieval' if semantic.available() else 'grounded-retrieval', 'answer':('The following source passages are relevant to your question. They are reported claims, not verified facts. '
            + (f'{len(conflicts)} conflicting claim pairs occur in these sources; inspect both accounts before drawing a conclusion.' if conflicts else 'No explicit property conflict was detected in these sources; this does not establish truth.')) if hits else 'No relevant source passage was found. The evidence does not support an answer.',
            'citations':hits,'contradiction_ids':[x['id'] for x in conflicts]}

@app.get('/cases/{cid}/report')
def report(cid:str):
    state=overview(cid);c=state['case'];docs={d['id']:d for d in state['documents']};claims={x['id']:x for x in state['claims']}
    lines=[f'# STARK / {c["title"]}',f'Generated: {datetime.now(timezone.utc).isoformat()}',
        '## Scope','This report records extracted claims, rule/NLI-detected inconsistencies and competing candidate accounts. Consistency is not proof of truth.',
        f'Active evidence: {state["stats"]["active_documents"]}; excluded: {len(c["excluded"])}; claims: {len(claims)}.',
        '## Conflicting claims']
    for x in state['contradictions']:
        lines += [f'### {x["subject"]} / {x["predicate"]}', x['reason'], f'Detection method: {x["method"]}.']
        for k in ('a','b'):
            q=claims[x[k]];d=docs[q['document_id']]
            lines += [f'- {d["name"]}, page {q["page"]}, characters {q["start"]}:{q["end"]}: "{q["quote"]}" (SHA-256: {d["sha256"]})']
    if not state['contradictions']:lines.append('No explicit property conflict detected by the current engine.')
    lines += ['## Competing hypotheses','Candidate accounts are evidence relations, not truth verdicts. Supporting and challenging source clusters may overlap.']
    for h in state['hypotheses']:
        lines += [f'### {h["title"]}',h['statement'],f'Origin: {h["origin"]}; assessment: {h["assessment"]}; supporting clusters: {h["supporting_clusters"]}; challenging clusters: {h["challenging_clusters"]}; mixed clusters: {h["mixed_clusters"]}.',
            f'Coverage: {h["coverage"]["evaluated_passages"]}/{h["coverage"]["eligible_passages"]} eligible passages; capped: {h["coverage"]["truncated"]}.']
        for r in h['relations']:
            q=claims[r['claim_id']];d=docs[q['document_id']]
            lines.append(f'- {r["relation"]} ({r["method"]}): {d["name"]}, page {q["page"]}, chars {q["start"]}:{q["end"]}; claim {q["id"]}; "{q["quote"]}"')
        lines.append(h['unresolved_question'])
    lines += ['## Analysis coverage',json.dumps(state['nli']),json.dumps(state['hypothesis_diagnostics']),'## Claim register']
    for q in claims.values():
        d=docs[q['document_id']]
        lines += [f'- [{q["id"]}] {q["subject"]} / {q["predicate"]}: {q["value"]} ({q["scope"]}; {q["engine"]}). Source: {d["name"]}, p.{q["page"]}, chars {q["start"]}:{q["end"]}. Quote: "{q["quote"]}"']
    lines += ['## Source dependencies']
    for x in state['echoes']:lines.append(f'- {docs[x["a"]]["name"]} ↔ {docs[x["b"]]["name"]}: {", ".join(x["reasons"])}.')
    lines += ['## Evidence manifest']
    for d in docs.values():lines.append(f'- {d["name"]} | {d["sha256"]} | {"excluded" if d["excluded"] else "active"} | {d["processing"]["extractor"]} / {d["processing"]["engine"]}')
    lines += ['## Limitations',*state['limitations'],'## Unresolved questions','- Which independent original record can resolve each competing account?',
        '- Do declared source identities reflect actual provenance?','- What evidence is missing from the case?']
    return Response('\n\n'.join(lines),media_type='text/markdown',headers={'Content-Disposition':'attachment; filename="stark-investigation.md"'})
