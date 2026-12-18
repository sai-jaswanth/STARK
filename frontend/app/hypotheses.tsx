'use client';
import {useState} from 'react';
import {ArrowUpRight,BookOpen,GitBranch,Plus,ShieldCheck,TriangleAlert} from 'lucide-react';
import type {Hypothesis} from './reasoning-types';

export default function HypothesisWorkspace({items,docs,busy,onSave,onCitation,baseline,truncated}:{items:Hypothesis[];docs:Record<string,{name:string}>;busy:boolean;onSave:(title:string,statement:string)=>Promise<void>;onCitation:(id:string)=>void;baseline?:{id:string;supporting_clusters:number;challenging_clusters:number}[];truncated:boolean}){
 const [title,setTitle]=useState(''),[statement,setStatement]=useState('');
 const families=new Map([...new Set(items.filter(h=>h.origin==='evidence-derived').map(h=>h.family_id))].map((id,i)=>[id,i+1]));
 async function submit(e:React.FormEvent){e.preventDefault();await onSave(title,statement);}
 return <div className="hypothesis-workspace">
  <div className="notice"><GitBranch size={17}/>Compare competing candidate accounts. Support and challenge counts refer to source clusters, not truth probabilities. No winning account is chosen automatically.</div>
  <section className="panel hypothesis-form"><div><span className="eyebrow">INVESTIGATOR HYPOTHESIS</span><h3>Put an account to the test.</h3><p>Test a specific statement against the active evidence. Saved hypotheses persist through exclusions and laboratory forks.</p></div><form onSubmit={submit}><label>Hypothesis title<input value={title} onChange={e=>setTitle(e.target.value)} required maxLength={120} placeholder="A competing account"/></label><label>Hypothesis statement<textarea value={statement} onChange={e=>setStatement(e.target.value)} required minLength={12} maxLength={1000} rows={3} placeholder="For example: Smoke triggered the alarm."/></label><button className="button primary" disabled={busy||!title.trim()||statement.trim().length<12}><Plus size={15}/>Test hypothesis</button></form></section>
  {truncated&&<div className="notice"><TriangleAlert size={16}/>The candidate limit was reached. Only the first 12 evidence-derived accounts are shown; add a specific investigator hypothesis to test another account.</div>}
  <div className="hypothesis-grid">{[...items].sort((a,b)=>(a.origin==='investigator'?-1:0)-(b.origin==='investigator'?-1:0)).map(h=>{
   const before=baseline?.find(x=>x.id===h.id);
   return <article className="panel hypothesis-card" key={h.id} data-origin={h.origin}>
    <div className="hypothesis-card-heading"><span className={'badge '+(h.origin==='investigator'?'cyan':'muted')}>{h.origin==='investigator'?'INVESTIGATOR':'EVIDENCE-DERIVED'}</span><span className={'badge '+(h.assessment==='contested'||h.assessment==='challenged'?'coral':'muted')}>{h.assessment.replaceAll('-',' ').toUpperCase()}</span></div>
    <h3>{h.title}</h3>{h.origin==='evidence-derived'&&<small className="hypothesis-family">ALTERNATIVE SET {families.get(h.family_id)}</small>}<blockquote>{h.statement}</blockquote>
    <div className="hypothesis-counts"><div><b className="cyan">{h.supporting_clusters}</b><span>Supporting clusters</span></div><div><b className="coral">{h.challenging_clusters}</b><span>Challenging clusters</span></div><div><b className="purple">{h.mixed_clusters}</b><span>Mixed clusters</span></div></div>
    {before&&<p className="hypothesis-baseline">Before exclusions: {before.supporting_clusters} supporting / {before.challenging_clusters} challenging clusters.</p>}
    <p className="hypothesis-fragility"><ShieldCheck size={13}/>{h.fragile?'Support relies on at most one source cluster.':'Support spans multiple possible source clusters.'}</p>
    <details className="hypothesis-relations"><summary><BookOpen size={14}/>{h.relations.length} cited evidence relations<span>{h.coverage.evaluated_passages}/{h.coverage.eligible_passages} passages</span></summary><div>{h.relations.map((r,i)=><button key={r.claim_id+i} onClick={()=>onCitation(r.claim_id)} className={'hypothesis-relation '+r.relation}><span className={'badge '+(r.relation==='supports'?'green':r.relation==='challenges'?'coral':'muted')}>{r.relation.toUpperCase()}</span><div><b>{docs[r.document_id]?.name}</b><small>{r.method}{r.scores?` · entail ${r.scores.entailment.toFixed(3)} / contradict ${r.scores.contradiction.toFixed(3)} / neutral ${r.scores.neutral.toFixed(3)}`:''}</small></div><ArrowUpRight size={13}/></button>)}</div></details>
    {h.coverage.truncated&&<p className="hypothesis-limit">Passage budget reached; some eligible evidence remains unassessed.</p>}
    <p className="hypothesis-question">{h.unresolved_question}</p>
    {h.origin==='evidence-derived'&&<button className="text-button" disabled={busy} onClick={()=>void onSave('Test: '+h.statement.slice(0,90),h.statement)}>Keep for exclusion testing<ArrowUpRight size={12}/></button>}
   </article>;
  })}</div>
  {!items.length&&<div className="empty"><GitBranch size={25}/><p>No competing accounts have been derived yet. Add evidence or test an investigator hypothesis above.</p></div>}
 </div>;
}
