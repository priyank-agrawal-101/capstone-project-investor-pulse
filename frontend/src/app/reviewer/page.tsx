"use client";
import { useEffect, useState } from "react";
import { ActionReview } from "@/components/action-review";
import { ExplainerReview } from "@/components/explainer-review";
import { CorpusReview } from "@/components/corpus-review";
import { StagedImports } from "@/components/staged-imports";
import { Alert, PageIntro, SourceNote } from "@/components/ui";
import { api, useData, type Dashboard, type Knowledge, type Pulse, type Question, type Source } from "@/lib/api";
import type { components } from "@/contracts/api";
import { previousWeek } from '@/lib/ist-week';
type Reply = components["schemas"]["Reply"];
type ReviewEvidence = components["schemas"]["Review"];
type SourceView = components["schemas"]["KnowledgeReview"];
type DraftView = components["schemas"]["DraftReview"];
const message=(error:unknown)=>error instanceof Error ? error.message : "Operation unavailable.";

export default function Reviewer() {
  const [logged,setLogged]=useState<boolean|null>(null);
  const [username,setUsername]=useState("");const [password,setPassword]=useState("");const [error,setError]=useState("");
  useEffect(()=>{void api<{reviewer:boolean}>("reviewer/session").then(value=>setLogged(value.reviewer)).catch(()=>setLogged(false));},[]);
  async function login(event:React.FormEvent) {
    event.preventDefault();
    try {await api("reviewer/session","POST",{username,password});setPassword("");setLogged(true);setError("");}
    catch(error){setError(message(error));}
  }
  return <div className="page-shell"><PageIntro title="Reviewer Mode" text="Review sources, help with questions, and approve weekly reports."/>{logged===null ? <p>Checking your session…</p> : logged ? <Workspace logout={async()=>{await api("reviewer/session","DELETE");setLogged(false);}}/> : <form className="login-panel" onSubmit={login}><h2>Shared reviewer login</h2><label>Username<input className="field" autoComplete="username" value={username} onChange={event=>setUsername(event.target.value)} required/></label><label>Password<input className="field" type="password" autoComplete="current-password" value={password} onChange={event=>setPassword(event.target.value)} required/></label><Alert text={error}/><button className="button">Open Reviewer Mode</button><p className="input-hint">Use the configured project credentials. Investor access needs no login.</p></form>}</div>;
}

function Workspace({logout}:{logout:()=>Promise<void>}) {
  const dashboard=useData<Dashboard|null>("internal/dashboard",null);const [tab,setTab]=useState("Pulse");
  const data=dashboard.data;
  return <><div className="section-head"><span className="status-pill">Shared reviewer</span><button className="secondary" onClick={()=>void logout()}>Log out</button></div><div className="review-tabs" role="tablist" aria-label="Reviewer tools">{["Pulse","Question queue","Knowledge","Import","Actions"].map(label=><button className="tab-button" role="tab" aria-selected={tab===label} tabIndex={tab===label ? 0 : -1} key={label} onClick={()=>setTab(label)} onKeyDown={event=>{const labels=["Pulse","Question queue","Knowledge","Import","Actions"];const index=labels.indexOf(label);const next=event.key==="ArrowRight" ? (index+1)%labels.length : event.key==="ArrowLeft" ? (index+labels.length-1)%labels.length : event.key==="Home" ? 0 : event.key==="End" ? labels.length-1 : -1;if(next<0)return;event.preventDefault();setTab(labels[next]);(event.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>('[role="tab"]')[next])?.focus();}}>{label}</button>)}</div><Alert text={dashboard.error}/>{!data ? <p>Reading the workspace…</p> : <>{tab==="Pulse" && <PulseTools data={data} refresh={dashboard.refresh}/>} {tab==="Question queue" && <Queue data={data} refresh={dashboard.refresh}/>} {tab==="Knowledge" && <><CorpusReview refresh={dashboard.refresh}/><KnowledgeTools data={data} refresh={dashboard.refresh}/><ExplainerReview/></>} {tab==="Import" && <><StagedImports refresh={dashboard.refresh}/><ImportTools refresh={dashboard.refresh}/></>} {tab==="Actions" && <ActionReview pulses={data.pulses}/>}</>}</>;
}

function KnowledgeTools({data,refresh}:{data:Dashboard;refresh:()=>Promise<void>}) {
  const [view,setView]=useState<SourceView|null>(null);const [reviewed,setReviewed]=useState(false);
  const [query,setQuery]=useState("");const [error,setError]=useState("");
  async function select(id:string){setReviewed(false);setView(await api<SourceView>("internal/knowledge/"+id));setError("");}
  async function admit(){if(!view)return;try{await api("internal/knowledge/"+view.entry.id+"/admission","POST",{source_hash:view.source_hash,reviewed});await refresh();await select(view.entry.id);}catch(error){setError(message(error));}}
  return <><div className="filter-bar"><input aria-label="Find source entry" placeholder="Find a fund or support answer" value={query} onChange={event=>setQuery(event.target.value)}/></div><p className="input-hint">{data.knowledge.filter(item=>item.active).length} admitted entries. Candidates stay private until source review.</p><div className="review-layout" style={{marginTop:20}}><aside>{data.knowledge.filter(item=>item.title.toLowerCase().includes(query.toLowerCase())).map(item=><button className="review-item" aria-pressed={view?.entry.id===item.id} key={item.id} onClick={()=>void select(item.id).catch(error=>setError(message(error)))}>{item.title}<span className="small-label">{item.active?"Admitted":"Needs source review"}</span></button>)}</aside><section className="review-panel">{view ? <><h2>{view.entry.title}</h2><p className="preserve" style={{marginTop:20}}>{view.entry.text}</p>{Object.entries(view.entry.facts || {}).map(([key,value])=><p key={key}><strong>{key.toUpperCase()}:</strong> {value}</p>)}<SourceNote source={view.entry.source}/>{Object.values(view.entry.field_sources || {}).filter((source,index,all)=>all.findIndex(other=>other.id===source.id)===index).map(source=><div key={source.id}><p className="input-hint">{source.text}</p><SourceNote source={source}/></div>)}<label className="check-label"><input type="checkbox" checked={reviewed} onChange={event=>setReviewed(event.target.checked)}/><span>I reviewed the official source, dates, conditions and reuse scope.</span></label><button className="button" disabled={!reviewed || view.entry.active} onClick={()=>void admit()}>{view.entry.active?"Entry admitted":"Admit this entry"}</button></> : <p>Select an entry to inspect its captured evidence.</p>}<Alert text={error}/></section></div></>;
}

function Queue({data,refresh}:{data:Dashboard;refresh:()=>Promise<void>}) {
  const [filter,setFilter]=useState("Needs review");const [view,setView]=useState<DraftView|null>(null);
  const [text,setText]=useState("");const [sourceId,setSourceId]=useState("");const [verified,setVerified]=useState(false);const [error,setError]=useState("");
  const sources:Source[]=[];
  for(const item of data.knowledge.filter(item=>item.active && item.kind!=="video")) for(const source of [item.source,...Object.values(item.field_sources || {})]) if(!sources.some(s=>s.id===source.id)) sources.push(source);
  async function select(id:string){const value=await api<DraftView>("internal/drafts/"+id);setView(value);setText(value.pending?.text || value.question.reply?.text || "");setSourceId(value.pending?.source.id || value.question.reply?.source.id || sources[0]?.id || "");setVerified(false);setError("");}
  async function save(){if(!view)return;try{await api("internal/drafts/"+view.question.id,"PATCH",{version:view.question.version,text,source_id:sourceId,verified_claims:verified});await refresh();await select(view.question.id);}catch(error){setError(message(error));}}
  async function decide(decision:string){if(!view)return;try{await api("internal/drafts/"+view.question.id+"/decisions","POST",{version:view.question.version,decision});await refresh();await select(view.question.id);}catch(error){setError(message(error));}}
  const items=data.questions.filter(q=>filter==="Answered history"?Boolean(q.reply):q.status==="needs_review");
  const source=sources.find(s=>s.id===sourceId);
  return <><div className="review-tabs">{["Needs review","Answered history"].map(label=><button className="tab-button" key={label} aria-selected={filter===label} onClick={()=>setFilter(label)}>{label}</button>)}</div><div className="review-layout"><aside>{items.map(q=><button className="review-item" key={q.id} onClick={()=>void select(q.id).catch(error=>setError(message(error)))}>{q.text}<span className="small-label">{q.status.replaceAll("_"," ")}</span></button>)}{!items.length && <p className="empty">No questions in this view.</p>}</aside><section className="review-panel">{view ? <><h2>{view.question.text}</h2><p className="input-hint">Version {view.question.version}. A saved human edit needs its own publication decision.</p>{view.question.reply && <div className="question-bubble" style={{marginTop:20}}><span className="small-label">Existing published answer</span>{view.question.reply.text}</div>}<textarea className="field" aria-label="Human reply draft" rows={6} maxLength={700} value={text} onChange={event=>setText(event.target.value)}/><select className="field" aria-label="Official reply source" value={sourceId} onChange={event=>setSourceId(event.target.value)}>{sources.map(s=><option key={s.id} value={s.id}>{s.text.slice(0,85)}</option>)}</select>{source && <SourceNote source={source}/>}<label className="check-label"><input type="checkbox" checked={verified} onChange={event=>setVerified(event.target.checked)}/><span>I verified every factual claim and condition against the admitted source.</span></label><div className="button-row"><button className="button" disabled={!verified || !text || !sourceId} onClick={()=>void save()}>Save private edit</button><button className="secondary" disabled={!view.pending} onClick={()=>void decide("approve")}>Approve this version</button><button className="secondary" onClick={()=>void decide("reject")}>Reject this version</button></div></> : <p>Select an exception or answered question.</p>}<Alert text={error}/></section></div></>;
}

function PulseTools({data,refresh}:{data:Dashboard;refresh:()=>Promise<void>}) {
  const [week,setWeek]=useState(previousWeek);const [questionWeek,setQuestionWeek]=useState("");const [pulse,setPulse]=useState<Pulse|null>(null);
  const [evidence,setEvidence]=useState<ReviewEvidence[]>([]);
  async function inspect(value:Pulse){setPulse(value);setEvidence(await api<ReviewEvidence[]>("internal/weekly-runs/"+value.id+"/evidence"));setQuotes(false);setReuse(false);}
  const [quotes,setQuotes]=useState(false);const [reuse,setReuse]=useState(false);const [error,setError]=useState("");
  const [run,setRun]=useState<components["schemas"]["WeeklyRun"]|null>(null);
  const [mode,setMode]=useState("baseline");
  useEffect(()=>{
    if(!run)return;
    if(run.state==="completed"){
      if(run.pulse_id && pulse?.id!==run.pulse_id)void api<Pulse>("internal/pulses/"+run.pulse_id).then(inspect).catch(error=>setError(message(error)));
      return;
    }
    if(run.state!=="queued" && run.state!=="running")return;
    let cancelled=false;
    const timer=setTimeout(()=>{void api<components["schemas"]["WeeklyRun"]>("internal/weekly-runs/"+run.id).then(async value=>{
      if(cancelled)return;setRun(value);
      if(value.state==="completed"){
        if(value.pulse_id)await inspect(await api<Pulse>("internal/pulses/"+value.pulse_id));
        await refresh();
      }
    }).catch(error=>{if(!cancelled)setError(message(error));});},1000);
    return ()=>{cancelled=true;clearTimeout(timer);};
  },[run,refresh]);
  async function generate(){try{setRun(await api<components["schemas"]["WeeklyRun"]>("internal/weekly-runs","POST",{week,mode,question_week:questionWeek || undefined}));setError("");}catch(error){setError(message(error));}}
  async function preparePartial(){if(!run)return;try{setRun(await api<components["schemas"]["WeeklyRun"]>("internal/weekly-runs/"+run.id+"/reviewable-draft","POST",{}));setError("");await refresh();}catch(error){setError(message(error));}}
  async function publish(){if(!pulse)return;try{setPulse(await api<Pulse>("internal/pulses/"+pulse.id+"/publication","POST",{version:pulse.version,payload_hash:pulse.payload_hash,quotes_reviewed:quotes,public_reuse_reviewed:reuse}));setError("");await refresh();}catch(error){setError(message(error));}}
  return <><p className="input-hint">{data.review_count} privately imported review versions. Deterministic classification is a baseline; inspect the interpretation before publication.</p><div className="filter-bar" style={{marginTop:20}}><input aria-label="Week beginning Monday" type="date" value={week} onChange={event=>setWeek(event.target.value)}/><input aria-label="Question signal week (optional)" type="date" value={questionWeek} onChange={event=>setQuestionWeek(event.target.value)}/><select aria-label="Weekly analysis method" value={mode} onChange={event=>setMode(event.target.value)}><option value="baseline">Deterministic baseline</option><option value="model">Verified weekly model</option></select><button className="button" disabled={Boolean(run && ["queued","running"].includes(run.state))} onClick={()=>void generate()}>Generate weekly draft</button></div><Alert text={error}/>{run && <p role="status">Weekly run: {run.state}. {(run.pulse_findings || []).join(", ")} {(run.explainer_findings || []).join(", ")} {error && <button className="secondary" onClick={()=>{setError("");setRun({...run});}}>Refresh saved run</button>}{run.state==="completed" && !run.pulse_id && <button className="secondary" onClick={()=>void preparePartial()}>Prepare a source-backed partial draft</button>}</p>}<div className="review-layout"><aside>{data.pulses.map(item=><button className="review-item" key={item.id} onClick={()=>void inspect(item).catch(error=>setError(message(error)))}>{item.week}<span className="small-label">{item.status} · {item.total} reviews</span></button>)}</aside><section className="review-panel">{pulse ? <><span className="status-pill">{pulse.status}</span><h2 style={{marginTop:16}}>Exact public preview</h2><p className="preserve" style={{marginTop:20}}>{pulse.body}</p><details style={{marginTop:20}}><summary>Private evidence and quote context</summary>{evidence.map(review=><article className="knowledge-row" key={review.id}><span className="small-label">{review.theme} · Rating {review.rating} · {review.date.slice(0,10)}</span><p>{review.text}</p></article>)}</details>{pulse.signals.map(signal=><p key={signal.title}>{signal.origin==="reviewer_validation" ? "Validation submissions · " : ""}{signal.title}: {signal.count} support submissions{signal.week ? " · IST week "+signal.week : ""}</p>)}<p className="input-hint">{pulse.body.split(/\s+/).length} words · Version {pulse.version} · {pulse.partial?"Partial evidence":"Selected evidence available"}</p><label className="check-label"><input type="checkbox" checked={quotes} onChange={event=>setQuotes(event.target.checked)}/><span>I reviewed quote context, exact wording, theme interpretation and counts.</span></label><label className="check-label"><input type="checkbox" checked={reuse} onChange={event=>setReuse(event.target.checked)}/><span>The exact public output is cleared for reuse and contains no identifying information.</span></label><button className="button" disabled={!quotes || !reuse || pulse.status==="published"} onClick={()=>void publish()}>{pulse.status==="published"?"Public version published":"Approve & publish"}</button><p className="input-hint">This decision does not approve a Docs append or Gmail draft.</p></> : <p>Generate or select a draft. Public visitors see only published versions.</p>}</section></div></>;
}

function ImportTools({refresh}:{refresh:()=>Promise<void>}) {
  const [csv,setCsv]=useState("");const [privacy,setPrivacy]=useState(false);const [reuse,setReuse]=useState(false);const [notice,setNotice]=useState("");
  const [source,setSource]=useState("reviewer-upload");const [importWeek,setImportWeek]=useState(previousWeek);
  const [hash,setHash]=useState("");const [count,setCount]=useState("");
  async function submit(){try{const result=await api<{accepted:number;excluded:number}>("internal/review-imports","POST",{csv,privacy_reviewed:privacy,reuse_reviewed:reuse,source_ref:source,week:importWeek,expected_sha256:hash || undefined,expected_count:count ? Number(count) : undefined});setCsv("");setNotice(result.accepted+" new sanitized rows imported; "+result.excluded+" rows excluded.");await refresh();}catch(error){setNotice(message(error));}}
  return <section className="review-panel"><h2>Import reviewed feedback</h2><label>Anonymous source reference<input className="field" value={source} onChange={event=>setSource(event.target.value)}/></label><label>Reviewed week beginning Monday<input className="field" type="date" value={importWeek} onChange={event=>setImportWeek(event.target.value)}/></label><label>Manifest SHA-256 (optional)<input className="field" value={hash} onChange={event=>setHash(event.target.value)}/></label><label>Manifest row count (optional)<input className="field" type="number" min="0" max="5000" value={count} onChange={event=>setCount(event.target.value)}/></label><p>CSV columns: date, rating, text, and optional review_id. Remove identities before uploading.</p><input className="field" aria-label="Reviewed CSV file" type="file" accept=".csv,text/csv" onChange={event=>{const file=event.target.files?.[0];if(file && file.size<=1_000_000)void file.text().then(setCsv);else setNotice("Choose a CSV smaller than one megabyte.");}}/><p className="input-hint">{csv ? "Reviewed file loaded. Raw rows stay transient and are not displayed here." : "Choose a reviewed CSV file. Only sanitized records are retained."}</p><label className="check-label"><input type="checkbox" checked={privacy} onChange={event=>setPrivacy(event.target.checked)}/><span>Privacy and context review is complete.</span></label><label className="check-label"><input type="checkbox" checked={reuse} onChange={event=>setReuse(event.target.checked)}/><span>Source-use permissions have been reviewed.</span></label><button className="button" disabled={!csv || !privacy || !reuse} onClick={()=>void submit()}>Import sanitized records</button><Alert text={notice}/></section>;
}
