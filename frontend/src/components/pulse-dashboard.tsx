"use client";
import { useState } from "react";
import Link from "next/link";
import type { components } from "@/contracts/api";
import type { PublicPulse } from "@/lib/api";
import { PulseReport } from "@/components/pulse-report";

type Explainer=components["schemas"]["PublicExplainer"];
const GENERIC="Generic / unclassified";
const INCOMPLETE="Classification incomplete";
const format=(value:number)=>value.toLocaleString("en-IN");
const share=(count:number,total:number)=>total>0 ? (count/total*100).toFixed(1)+"%" : "—";

function Metric({label,value,note}:{label:string;value:string;note:string}) {
 return <section className="pulse-metric"><h3>{label}</h3><strong>{value}</strong><p>{note}</p></section>;
}

export function PulseDashboard({pulse,weeks,explainers}:{pulse:PublicPulse;weeks:PublicPulse[];explainers:Explainer[]}) {
 const [view,setView]=useState("Overview");
 const counts=pulse.counts||{};
 const entries=Object.entries(counts);
 const validCounts=entries.reduce((total,[,count])=>total+count,0)===pulse.total && (entries.length>0 || pulse.total===0);
 const topics=entries.filter(([name])=>name!==GENERIC && name!==INCOMPLETE).sort((a,b)=>b[1]-a[1] || a[0].localeCompare(b[0]));
 const topicTotal=topics.reduce((total,[,count])=>total+count,0);
 const generic=counts[GENERIC]||0;const incomplete=counts[INCOMPLETE]||0;
 const assigned=Number.isInteger(pulse.classified) && pulse.classified>=0 && pulse.classified<=pulse.total ? pulse.classified : null;
 const chronology=[...weeks].sort((a,b)=>a.week.localeCompare(b.week));
 const maximum=Math.max(1,...chronology.map(p=>p.total));
 const investor=pulse.signals.filter(s=>s.origin!=="reviewer_validation");
 const validation=pulse.signals.filter(s=>s.origin==="reviewer_validation");
 const tabs=["Overview","Weekly report","Trends"];
 return <div className="pulse-dashboard">
  <div className="pulse-dashboard-heading"><div><span className="small-label">Published report · Version {pulse.version}</span><h2>Week of {pulse.week}</h2><p>{pulse.week} to {pulse.end} · End exclusive · IST</p></div><span className="status-pill">{pulse.partial?"Partial report":"Published"}</span></div>
  <div className="pulse-views" role="tablist" aria-label="Pulse views">{tabs.map((label,index)=><button key={label} id={"pulse-tab-"+index} role="tab" className="secondary" tabIndex={view===label?0:-1} aria-selected={view===label} aria-controls="pulse-view" onClick={()=>setView(label)} onKeyDown={event=>{const next=event.key==="ArrowRight"?(index+1)%tabs.length:event.key==="ArrowLeft"?(index+tabs.length-1)%tabs.length:event.key==="Home"?0:event.key==="End"?tabs.length-1:-1;if(next<0)return;event.preventDefault();setView(tabs[next]);(event.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>('[role="tab"]')[next])?.focus();}}>{label}</button>)}</div>
  <section id="pulse-view" role="tabpanel" aria-labelledby={"pulse-tab-"+tabs.indexOf(view)}>
   {view==="Overview" && <>
    <div className="pulse-metrics"><Metric label="Reviews included" value={format(pulse.total)} note="Selected completed week; not unique users"/><Metric label="Reviews linked to topics" value={validCounts?format(topicTotal):"—"} note={validCounts?share(topicTotal,pulse.total)+" of included reviews":"Verified count breakdown unavailable"}/><Metric label="Primary labels assigned" value={assigned===null?"—":format(assigned)} note={assigned===null?"Assignment coverage unavailable":share(assigned,pulse.total)+" · includes generic labels"}/><Metric label="Reviewed quotes" value={format(pulse.quotes.length)} note="Exact excerpts in the published report"/></div>
    {pulse.partial && <p className="alert">This published report is partial. Assignment coverage and report completeness are different; see the reviewed summary for limitations.</p>}
    <div className="pulse-overview-grid"><section className="pulse-panel"><h3>Theme distribution</h3><p className="input-hint">Primary topics across all {format(pulse.total)} included reviews. One review contributes to one count.</p>{validCounts && topics.length ? <div className="pulse-bars">{topics.map(([name,count])=><div className="pulse-bar-row" key={name}><div><span>{name}</span><strong>{format(count)} <small>{share(count,pulse.total)}</small></strong></div><div className="pulse-bar-track" aria-hidden="true"><span style={{width:pulse.total>0?Math.min(100,count/pulse.total*100)+"%":"0%"}}/></div></div>)}</div> : <p className="pulse-note">{validCounts?"No reviews were assigned to a topic in this report.":"Verified count breakdown is not available for this report."}</p>}{validCounts && <dl className="pulse-count-notes"><div><dt>Generic / unclassified</dt><dd>{format(generic)} · {share(generic,pulse.total)}</dd></div>{incomplete>0 && <div><dt>Not assigned because classification was incomplete</dt><dd>{format(incomplete)} · {share(incomplete,pulse.total)}</dd></div>}</dl>}</section>
    <section className="pulse-panel"><h3>Suggested product actions</h3><p className="input-hint">These are the published inspection ideas, not accepted roadmap commitments.</p>{pulse.themes.length ? pulse.themes.map(theme=><div className="pulse-action" key={theme.name}><strong>{theme.name}</strong><p>{theme.action}</p></div>):<p className="pulse-note">No supported action ideas in this report.</p>}</section></div>
    {pulse.signals.length>0 && <section className="pulse-panel"><h3>Recurring question signals</h3><p className="input-hint">Shown recurring groups only; separate from app-review counts and unique investors.</p><div className="pulse-signal-totals"><span>{format(investor.reduce((n,s)=>n+s.count,0))} investor submissions in shown groups</span><span>{format(validation.reduce((n,s)=>n+s.count,0))} reviewer-validation submissions in shown groups</span></div>{pulse.signals.map(signal=><div className="signal-row" key={signal.origin+signal.title+signal.week}><strong>{signal.title}</strong><p>{signal.count} {signal.origin==="reviewer_validation"?"reviewer-validation":"investor"} submissions · {signal.week?"Question week "+signal.week+" (IST)":"Question week not recorded"}</p></div>)}</section>}
    <section className="pulse-panel"><h3>Current approved knowledge</h3><p className="input-hint">The active library today, not a historical metric for this review week.</p>{explainers.length ? explainers.map(item=><p className="pulse-library-entry" key={item.id}>{item.title}<span>Reviewed version {item.version}</span></p>):<p className="pulse-note">No active reviewed explainers are available.</p>}<Link className="text-link" href="/learn">Read the learning library ↗</Link></section>
   </>}
   {view==="Weekly report" && <PulseReport pulse={pulse}/>}
   {view==="Trends" && <section className="pulse-panel"><h3>Published weekly review totals</h3><p className="input-hint">Each total belongs to its own selected report sample. This is not store-wide activity or a change in app quality.</p>{chronology.length<2 && <p className="pulse-note">Only one published week is available. Another published week is needed for a volume comparison.</p>}<div className="pulse-bars">{chronology.map(item=><div className="pulse-bar-row" key={item.id}><div><span>{item.week}{item.id===pulse.id?" · selected":""}</span><strong>{format(item.total)} reviews</strong></div><div className="pulse-bar-track" aria-hidden="true"><span style={{width:item.total/maximum*100+"%"}}/></div></div>)}</div><p className="pulse-note">Theme or sentiment change claims need comparable reviewed source, taxonomy and sentiment data. They are not inferred from these totals.</p></section>}
  </section>
  <details className="pulse-panel pulse-methodology"><summary>How to read this dashboard</summary><ul><li>Counts and shares use the published review denominator. Generic labels are included in assignment coverage and kept separate from topic counts.</li><li>Assignment coverage is processing coverage, not a theme-accuracy score or proof of a complete report.</li><li>Sentiment, star-rating, feature-request and journey metrics are not present in these approved records; no values are inferred.</li><li>Only cleared published excerpts are shown. Full reviews, draft analyses and quote contexts stay in Reviewer Mode.</li><li>Question origins and question weeks remain separate from the headline review week. Current library entries do not prove organic demand or historic reuse.</li></ul></details>
 </div>;
}
