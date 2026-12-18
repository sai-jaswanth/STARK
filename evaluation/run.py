"""Independent labels are loaded here only. The inference engine receives text, never labels."""
import json
import statistics
import time
from pathlib import Path
from backend.stark.extraction import extract, valid_citation
from backend.stark.analysis import detect
from backend.stark import nli

def metrics(rows,field='predicted'):
    tp=sum(r[field] and r['expected'] for r in rows);fp=sum(r[field] and not r['expected'] for r in rows)
    fn=sum(not r[field] and r['expected'] for r in rows);tn=sum(not r[field] and not r['expected'] for r in rows)
    p=tp/(tp+fp) if tp+fp else 0;r=tp/(tp+fn) if tp+fn else 0
    return {'tp':tp,'fp':fp,'fn':fn,'tn':tn,'precision':round(p,4),'recall':round(r,4),'f1':round(2*p*r/(p+r),4) if p+r else 0}

def main():
    if not nli.available():raise SystemExit('Install the actual NLI model: python -m scripts.setup_nli')
    fixtures=json.loads(Path(__file__).with_name('fixtures.json').read_text())
    fixtures+=json.loads(Path(__file__).with_name('nli-fixtures.json').read_text())
    start=time.perf_counter();nli.runtime();load_ms=(time.perf_counter()-start)*1000;nli._pair.cache_clear()
    rows=[];latencies=[];valid=total=0
    for f in fixtures:
        start=time.perf_counter()
        pages_a=[{'number':1,'text':f['a']}];pages_b=[{'number':1,'text':f['b']}]
        a=extract(pages_a,'source-a');b=extract(pages_b,'source-b')
        conflicts,ambiguities,status=detect(a+b)
        predicted=bool(conflicts)
        elapsed=(time.perf_counter()-start)*1000;latencies.append(elapsed)
        valid+=sum(valid_citation(c,pages_a) for c in a)+sum(valid_citation(c,pages_b) for c in b);total+=len(a+b)
        baseline=bool(detect(a+b,use_nli=False)[0])
        rows.append({'id':f['id'],'expected':f['contradiction'],'predicted':predicted,'rules_predicted':baseline,'claims':len(a+b),'latency_ms':round(elapsed,3),
            'methods':sorted({c['method'] for c in conflicts}),'unresolved_differences':len(ambiguities),'nli_pairs':status['evaluated_pairs'],'nli_errors':status['errors']})
    tp=sum(r['predicted'] and r['expected'] for r in rows);fp=sum(r['predicted'] and not r['expected'] for r in rows)
    fn=sum(not r['predicted'] and r['expected'] for r in rows);tn=sum(not r['predicted'] and not r['expected'] for r in rows)
    p=tp/(tp+fp) if tp+fp else 0;r=tp/(tp+fn) if tp+fn else 0
    result={'engine':'rules+nli','model':nli.status(),'model_load_ms':round(load_ms,2),'dataset':'44 original English text pairs: original 24 development pairs plus 20 NLI challenges; not independent generalization validation',
        'unit':'pair-level detection of a property conflict or guarded bidirectional NLI contradiction', 'tp':tp,'fp':fp,'fn':fn,'tn':tn,
        'precision':round(p,4),'recall':round(r,4),'f1':round(2*p*r/(p+r),4) if p+r else 0,
        'citation_validity':valid/total if total else 0,'valid_citations':valid,'total_citations':total,
        'latency_ms':{'median':round(statistics.median(latencies),3),'p95':round(sorted(latencies)[int(len(latencies)*.95)],3)},
        'latency_scope':'in-process extraction + comparison, cold pair caches with model load measured separately; excludes HTTP, DB, OCR and hypotheses',
        'original_hybrid':metrics(rows[:24]),'original_rules':metrics(rows[:24],'rules_predicted'),
        'challenge_hybrid':metrics(rows[24:]),'challenge_rules':metrics(rows[24:],'rules_predicted'),
        'limitations':['Development fixtures; context guards were improved after inspecting challenge failures. Not a blind external evaluation.',
            'Exact citation validity does not measure interpretation correctness.','NLI scores are uncalibrated relation scores, not truth probabilities.'], 'cases':rows}
    path=Path(__file__).with_name('results.json');path.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='cases'},indent=2))
if __name__=='__main__':main()
