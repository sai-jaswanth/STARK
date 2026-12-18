import hashlib
import math
import re
from collections import defaultdict, Counter
from itertools import combinations
from .extraction import norm, tokens, sentences, complete_claims
from . import semantic, nli
from .reasoning import context_matches, relevance
from .hypotheses import evaluate_hypotheses

def key(c): return (c['subject'],c['predicate'],c.get('event_date'),c.get('context_time',''),c.get('scope','reported'))
def stable(*args): return hashlib.sha256('|'.join(str(x) for x in args).encode()).hexdigest()[:16]

def compare_rules(claims):
    buckets = defaultdict(list)
    for c in claims: buckets[key(c)].append(c)
    conflicts, ambiguities = [], []
    for group in buckets.values():
        for a,b in combinations(group,2):
            if a['document_id'] == b['document_id'] or a['value'] == b['value']: continue
            # General language assertions are not automatically labeled contradictions.
            if a['kind'] == 'assertion' or b['kind'] == 'assertion': continue
            if a.get('uncertain') or b.get('uncertain'):
                ambiguities.append({'id':stable(a['id'],b['id']), 'a':a['id'],'b':b['id'],'reason':'Qualified or approximate language requires human review.'})
                continue
            conflicts.append({'id':stable(a['id'],b['id']), 'a':a['id'],'b':b['id'], 'kind':a['kind'],
                'subject':a['subject'], 'predicate':a['predicate'], 'severity':'high' if a['kind'] in {'time','location'} else 'medium',
                'reason':f"Same {a['subject']} / {a['predicate'].replace('_',' ')} in the same date and scope; incompatible reported values: {a['value']} ↔ {b['value']}.",
                'method':'normalized-property-rule', 'verdict':'Conflicting claims; neither source is established as true.'})
    return conflicts, ambiguities

def detect(claims, use_nli=True):
    conflicts, ambiguities = compare_rules(claims)
    diagnostics = {**nli.status(), 'enabled': use_nli and nli.available(), 'candidate_pairs': 0, 'evaluated_pairs': 0,
        'truncated': False, 'errors': [], 'method': 'rules+nli' if use_nli and nli.available() else 'rules'}
    if not diagnostics['enabled']: return conflicts, ambiguities, diagnostics
    passages = defaultdict(list)
    for c in claims: passages[c['quote']].append(c)
    by_id = {c['id']: c for c in claims}
    ruled = {frozenset((by_id[p['a']]['quote'], by_id[p['b']]['quote'])) for p in conflicts}
    candidates = []
    for (qa, ga), (qb, gb) in combinations(passages.items(), 2):
        if frozenset((qa, qb)) in ruled: continue
        if not any(c['kind'] == 'assertion' or re.match(r'^(no|all|none|every|one of)\b', c['subject']) for c in ga + gb): continue
        pairs = [(a, b) for a in ga for b in gb if a['document_id'] != b['document_id'] and context_matches(a, b)]
        if not pairs: continue
        score = relevance(qa, qb)
        if score < .25: continue
        candidates.append((score, qa, qb, pairs))
    candidates.sort(key=lambda row: (-row[0], row[1], row[2]))
    diagnostics.update(candidate_pairs=len(candidates), truncated=len(candidates) > nli.MAX_PAIRS)
    for _, qa, qb, pairs in candidates[:nli.MAX_PAIRS]:
        qualified = [(a, b) for a, b in pairs if a.get('uncertain') or b.get('uncertain')]
        pairs = [(a, b) for a, b in pairs if not a.get('uncertain') and not b.get('uncertain')]
        if not pairs:
            for a, b in qualified:
                ambiguities.append({'id': stable(a['id'], b['id']), 'a': a['id'], 'b': b['id'], 'reason': 'Qualified language is not promoted to an NLI contradiction.'})
            continue
        try:
            result = nli.classify(qa, qb); diagnostics['evaluated_pairs'] += 1
        except Exception as exc:
            name = type(exc).__name__
            if name not in diagnostics['errors']: diagnostics['errors'].append(name)
            if not isinstance(exc, ValueError): break
            continue
        if result['contradiction_score'] < nli.THRESHOLD:
            if max(result['forward']['contradiction'],result['reverse']['contradiction']) >= nli.THRESHOLD:
                a,b=pairs[0]
                ambiguities.append({'id':stable(a['id'],b['id'],'directional'), 'a':a['id'],'b':b['id'],
                    'reason':'NLI directions disagree; no automatic contradiction verdict was issued.', 'nli':result})
            continue
        for a, b in pairs:
            conflicts.append({'id': stable(a['id'], b['id'], 'nli'), 'a': a['id'], 'b': b['id'], 'kind': 'semantic',
                'subject': a['subject'] if a['subject'] == b['subject'] else 'competing source accounts', 'predicate': 'semantic_incompatibility',
                'severity': 'medium', 'method': 'nli', 'nli': result,
                'reason': f"The local NLI model classifies these source statements as contradictory in both directions (minimum relation score {result['contradiction_score']:.3f}; threshold {nli.THRESHOLD}).",
                'verdict': 'Model-detected incompatibility requires source review. NLI scores are not truth probabilities.'})
    return conflicts, ambiguities, diagnostics

def compare(claims, use_nli=True):
    conflicts, ambiguities, _ = detect(claims, use_nli=use_nli)
    return conflicts, ambiguities

def provenance(docs):
    edges=[]
    parents={d.id:d.id for d in docs}
    def root(x):
        while parents[x]!=x: x=parents[x]
        return x
    for a,b in combinations(docs,2):
        reasons=[]
        if a.sha256 == b.sha256: reasons.append('Identical original bytes')
        if norm(a.source) == norm(b.source) and norm(a.source) != 'unattributed': reasons.append('Same declared source')
        sa=[q for p in a.pages for q,_,_ in sentences(p['text']) if len(tokens(q))>=7]
        sb=[q for p in b.pages for q,_,_ in sentences(p['text']) if len(tokens(q))>=7]
        best = max((len(tokens(x)&tokens(y))/max(len(tokens(x)|tokens(y)),1) for x in sa for y in sb), default=0)
        if best >= .84: reasons.append('Repeated narrative' if best < 1 else 'Exact repeated passage')
        ha,hb=a.processing.get('image_hash'),b.processing.get('image_hash')
        if ha and hb and (int(ha,16)^int(hb,16)).bit_count()<=5: reasons.append('Perceptually similar image (review required)')
        if reasons:
            edges.append({'a':a.id,'b':b.id,'reasons':reasons,'similarity':round(best,3)})
            parents[root(b.id)]=root(a.id)
    groups=defaultdict(list)
    for d in docs: groups[root(d.id)].append(d.id)
    clusters=[{'id':stable(*sorted(ids)), 'document_ids':ids, 'dependent':len(ids)>1} for ids in groups.values()]
    return edges,clusters

def analyze(docs, excluded=None, saved_hypotheses=()):
    excluded=set(excluded or [])
    active=[d for d in docs if d.id not in excluded]
    claims=[c for d in active for c in complete_claims(d.pages, d.id, d.claims)]
    conflicts,ambiguities,diagnostics=detect(claims)
    echoes,clusters=provenance(active)
    cluster_for={doc:c['id'] for c in clusters for doc in c['document_ids']}
    hypotheses,hypothesis_diagnostics=evaluate_hypotheses(claims,conflicts,clusters,saved_hypotheses)
    groups=defaultdict(list)
    for c in claims: groups[key(c)+(c['value'],)].append(c)
    findings=[]
    conflict_claims={x[k] for x in conflicts for k in ('a','b')}
    for group in groups.values():
        c=group[0]
        sources={cluster_for[x['document_id']] for x in group}
        findings.append({'id':stable(*sorted(x['id'] for x in group)), 'subject':c['subject'],'predicate':c['predicate'], 'value':c['value'],
            'claim_ids':[x['id'] for x in group], 'document_count':len(set(x['document_id'] for x in group)),
            'source_clusters':len(sources), 'status':'contested' if any(x['id'] in conflict_claims for x in group) else 'qualified' if c.get('uncertain') else 'uncontested',
            'fragile':len(sources)==1, 'scope':c.get('scope','reported')})
    timeline=sorted([{'claim_id':c['id'],'document_id':c['document_id'],'date':c.get('event_date'),
        'time':c['value'] if c['kind']=='time' else c.get('context_time',''),'subject':c['subject'], 'label':c['predicate'].replace('_',' '),
        'value':c['value'], 'contested':c['id'] in conflict_claims, 'scope':c.get('scope','reported')}
        for c in claims if c.get('event_date') or c['kind']=='time'],key=lambda x:(x['date'] or '9999',x['time'] or '99:99',x['subject']))
    return {'claims':claims,'contradictions':conflicts,'ambiguities':ambiguities,'echoes':echoes,'clusters':clusters,'findings':findings,'timeline':timeline,
        'nli':diagnostics,'hypotheses':hypotheses,'hypothesis_diagnostics':hypothesis_diagnostics,
        'stats':{'documents':len(docs),'active_documents':len(active),'claims':len(claims),'contradictions':len(conflicts),
            'source_clusters':len(clusters),'dependent_documents':sum(len(c['document_ids'])-1 for c in clusters),'fragile_findings':sum(f['fragile'] for f in findings)},
        'limitations':['Consistency is not proof of truth. All extracted statements are claims.',
            'Rules and local NLI can miss or misclassify contradictions. NLI relation scores are not calibrated truth probabilities.',
            'Hypotheses are candidate accounts, not conclusions. Candidate and passage budgets may limit coverage.',
            'Source clusters indicate possible dependence, not proven authorship.']}

def retrieve(question, docs, claims, limit=6):
    """BM25 plus character-trigram similarity; scores are retrieval relevance, not confidence."""
    query=tokens(question)
    passages=[(d,p,q,s,e) for d in docs for p in d.pages for q,s,e in sentences(p['text'])]
    N=len(passages)
    df=Counter(w for _,_,q,_,_ in passages for w in tokens(q))
    avg=sum(len(tokens(q)) for _,_,q,_,_ in passages)/max(N,1)
    def grams(s):
        s=norm(s); return {s[i:i+3] for i in range(max(0,len(s)-2))}
    qgrams=grams(question)
    hits=[]
    for d,p,q,s,e in passages:
        words=tokens(q)
        bm=sum(math.log(1+(N-df[w]+.5)/(df[w]+.5))*2.2/(1+1.2*(.25+.75*len(words)/max(avg,1))) for w in query&words)
        sim=len(qgrams&grams(q))/max(len(qgrams|grams(q)),1)
        neural=semantic.similarity(question,q) if semantic.available() else None
        score=bm+.3*sim+(max(neural,0)*2 if neural is not None else 0)
        if query&words or (neural is not None and neural >= .4):
            hits.append({'document_id':d.id,'name':d.name,'page':p['number'],'start':s,'end':e,'quote':q,'score':round(score,4)})
    return sorted(hits,key=lambda x:-x['score'])[:limit]
