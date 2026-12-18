import pytest
from fastapi.testclient import TestClient
from backend.stark.main import app
from backend.stark import nli
from backend.stark.analysis import detect
from backend.stark.extraction import extract, valid_citation

def pair(a,b): return extract([{'number':1,'text':a}],'a') + extract([{'number':1,'text':b}],'b')

@pytest.mark.skipif(not nli.available(),reason='Run python -m scripts.setup_nli for actual NLI inference')
@pytest.mark.parametrize('a,b',[
    ('The pilot was Nira Solan.','The pilot was Arjun Vale.'),
    ('No vehicle crossed the bridge that night.','A truck crossed the bridge that night.'),
])
def test_real_model_finds_previously_missed_conflicts(a,b):
    claims=pair(a,b);conflicts,_,diagnostics=detect(claims)
    assert len(conflicts)==1 and conflicts[0]['method']=='nli'
    assert diagnostics['evaluated_pairs']==1
    assert conflicts[0]['nli']['contradiction_score']>=.85
    assert all(valid_citation(c,[{'number':1,'text':a if c['document_id']=='a' else b}]) for c in claims)

@pytest.mark.skipif(not nli.available(),reason='NLI model absent')
def test_real_model_entailment_and_asymmetric_abstention():
    result=nli.classify('The alarm was activated by smoke.','Smoke triggered the alarm.')
    assert result['forward']['entailment']>.85
    conflicts,ambiguities,_=detect(pair('All of the crates were sealed.','One of the crates was unsealed.'))
    assert not conflicts and any('directions disagree' in a['reason'] for a in ambiguities)

@pytest.mark.parametrize('a,b',[
    ('Some workers wore helmets.','Some workers did not wear helmets.'),
    ('Mara Voss visited the archive.','Elias Reed never visited the archive.'),
    ('The courier delivered the envelope on 2026-04-01.','The courier never delivered the envelope on 2026-04-02.'),
    ('The courier may have delivered the envelope.','The courier never delivered the envelope.'),
])
def test_context_and_quantifier_controls(a,b): assert not detect(pair(a,b))[0]

def test_model_absence_and_failure_are_explicit(monkeypatch):
    claims=pair('The pilot was Nira Solan.','The pilot was Arjun Vale.')
    monkeypatch.setattr(nli,'available',lambda:False)
    assert not detect(claims)[0] and not detect(claims)[2]['enabled']
    monkeypatch.setattr(nli,'available',lambda:True)
    def failed(*args):raise RuntimeError('simulated engine failure')
    monkeypatch.setattr(nli,'classify',failed)
    conflicts,_,status=detect(claims)
    assert not conflicts and status['errors']==['RuntimeError']
    rules=pair('The depot was open.','The depot was closed.')
    assert detect(rules)[0][0]['method']=='normalized-property-rule'

@pytest.mark.skipif(not nli.available(),reason='NLI model absent')
def test_candidate_budget_is_visible(monkeypatch):
    monkeypatch.setattr(nli,'MAX_PAIRS',1)
    claims=[c for i,t in enumerate(['The pilot was Nira Solan.','The pilot was Arjun Vale.','The pilot was Elias Reed.']) for c in extract([{'number':1,'text':t}],str(i))]
    _,_,status=detect(claims)
    assert status['candidate_pairs']==3 and status['evaluated_pairs']==1 and status['truncated']

@pytest.mark.skipif(not nli.available(),reason='NLI model absent')
def test_persistent_hypothesis_cluster_counts_exclusions_fork_and_report():
    with TestClient(app) as client:
        cid=client.post('/cases',json={'title':'Hypothesis API integration'}).json()['id']
        def add(name,text,source):
            r=client.post(f'/cases/{cid}/evidence',files={'file':(name,text.encode(),'text/plain')},data={'source':source});assert r.status_code==201;return r.json()
        add('sensor.txt','The alarm was activated by smoke.','Sensor A')
        add('copied.txt','The alarm was activated by smoke.','Sensor A')
        opposing=add('opposing.txt','Smoke did not trigger the alarm.','Sensor B')
        response=client.post(f'/cases/{cid}/hypotheses',json={'title':'Smoke account','statement':'Smoke triggered the alarm.'})
        assert response.status_code==201,response.text
        state=response.json();hyp=next(h for h in state['hypotheses'] if h['origin']=='investigator')
        assert hyp['supporting_clusters']==1 and hyp['challenging_clusters']==1 and hyp['assessment']=='contested'
        assert any(r['method']=='nli' and r['relation']=='supports' for r in hyp['relations'])
        by_id={c['id']:c for c in state['claims']}
        for r in hyp['relations']:
            claim=by_id[r['claim_id']];doc=next(d for d in state['documents'] if d['id']==claim['document_id'])
            assert valid_citation(claim,doc['pages'])
        state=client.post(f'/cases/{cid}/exclusions',json={'document_ids':[opposing['id']]}).json()
        hyp=next(h for h in state['hypotheses'] if h['id']==hyp['id'])
        assert hyp['challenging_clusters']==0 and hyp['supporting_clusters']==1
        assert next(h for h in state['counterfactual']['hypotheses'] if h['id']==hyp['id'])['challenging_clusters']==1
        assert '## Competing hypotheses' in client.get(f'/cases/{cid}/report').text
        lab=client.post(f'/cases/{cid}/fork').json()['id']
        fork=client.get(f'/cases/{lab}').json()
        assert any(h['statement']=='Smoke triggered the alarm.' and h['origin']=='investigator' for h in fork['hypotheses'])
        assert client.post('/cases/absent/hypotheses',json={'title':'x','statement':'Smoke triggered the alarm.'}).status_code==404
        assert client.post(f'/cases/{cid}/hypotheses',json={'title':' ','statement':'Smoke triggered the alarm.'}).status_code==422

def test_legacy_unparsed_evidence_gets_grounded_supplement():
    from types import SimpleNamespace
    from backend.stark.analysis import analyze
    from hashlib import sha256
    text='No vehicle crossed the bridge that night.'
    doc=SimpleNamespace(id='legacy',claims=[],pages=[{'number':1,'text':text}],source='Legacy',sha256=sha256(text.encode()).hexdigest(),processing={})
    state=analyze([doc]);assert state['claims'] and valid_citation(state['claims'][0],doc.pages)
