"use client";
import { useState } from "react";
import type { components } from "@/contracts/api";
import { api, useData, type Pulse } from "@/lib/api";
import { Alert } from "@/components/ui";
type Effect=components["schemas"]["Effect"];
type Status={status:string;code?:string;document_configured:boolean;recipients_configured:boolean;live_effects_enabled:boolean;authorization?:{connected:boolean;dry_run:boolean;docs_append_enabled:boolean;gmail_draft_enabled:boolean;granted_scopes?:string[]}};
export function ActionReview({pulses}:{pulses:Pulse[]}) {
 const actions=useData<Effect[]>("internal/effects",[]);const workspace=useData<Status|null>("internal/workspace",null);
 const [selected,setSelected]=useState<Effect|null>(null);const [reviewed,setReviewed]=useState(false);const [busy,setBusy]=useState(false);const [error,setError]=useState("");
 const [pulseId,setPulseId]=useState("");const published=pulses.filter(p=>p.status==="published");const pulse=published.find(p=>p.id===pulseId)||published[0];
 async function prepare(kind:"docs_append"|"gmail_draft") {
  if(!pulse||busy)return;setBusy(true);
  try{setSelected(await api<Effect>("internal/effects","POST",{kind,artifact_kind:"pulse",artifact_id:pulse.id,artifact_version:pulse.version,separator:"blank_line"}));setReviewed(false);setError("");await actions.refresh();}
  catch(e){setError(e instanceof Error?e.message:"Preview unavailable.");}finally{setBusy(false);}
 }
 async function decide(decision:"approve"|"reject") {
  if(!selected||busy)return;setBusy(true);
  try{setSelected(await api<Effect>("internal/effects/"+selected.id+"/decisions","POST",{version:selected.version,payload_hash:selected.payload_hash,decision,exact_preview_reviewed:reviewed}));setError("");await actions.refresh();}
  catch(e){setError(e instanceof Error?e.message:"Decision unavailable.");}finally{setBusy(false);}
 }
 async function reconcile(){if(!selected)return;try{setSelected(await api<Effect>("internal/effects/"+selected.id+"/reconciliation","POST",{}));await actions.refresh();}catch(e){setError(e instanceof Error?e.message:"Reconciliation unavailable.");}}
 const status=workspace.data;const live=Boolean(status?.live_effects_enabled&&status.authorization?.connected&&!status.authorization?.dry_run&&status.authorization?.granted_scopes?.includes("https://www.googleapis.com/auth/"+(selected?.kind==="docs_append"?"documents":"gmail.compose"))&&(selected?.kind==="docs_append"?status.authorization?.docs_append_enabled:status.authorization?.gmail_draft_enabled));
 return <section className="review-panel"><h2>Independent external actions</h2><p>Prepare an exact no-effect preview from a published pulse. Each append or draft has its own approval; Gmail sending and document create/replace are unavailable.</p><Alert text={error||actions.error||workspace.error}/>
 <p role="status">{!status?"Checking Workspace connection…":status.status==="blocked"?"Workspace connection unavailable: "+status.code:status.authorization?.connected?"Google authorization validated.":"MCP connected; Google authorization is still needed."}</p>
 {status && <p className="input-hint">Document target: {status.document_configured?"configured":"needed"} · Draft recipients: {status.recipients_configured?"configured":"needed"} · Live dispatch: {status.live_effects_enabled?"enabled separately":"disabled"}</p>}
 {published.length>1 && <label>Published pulse<select className="field" value={pulse?.id} onChange={e=>setPulseId(e.target.value)}>{published.map(p=><option key={p.id} value={p.id}>{p.week} · Version {p.version}</option>)}</select></label>}
 <div className="button-row"><button className="secondary" disabled={!pulse||!status?.document_configured||busy} onClick={()=>void prepare("docs_append")}>Preview Docs append</button><button className="secondary" disabled={!pulse||!status?.recipients_configured||busy} onClick={()=>void prepare("gmail_draft")}>Preview Gmail draft</button></div>
 {actions.data.map(e=><button className="review-item" key={e.id} onClick={()=>{setSelected(e);setReviewed(false);}}>{e.kind==="docs_append"?"Docs append":"Gmail draft"} · Version {e.version} · {e.state}</button>)}
 {selected && <><h3>Exact action preview</h3><p>Source: {String(selected.artifact.kind)} · Version {String(selected.artifact.version)} · Action version {selected.version}</p><p>State: <strong>{selected.state}</strong></p>
 {selected.kind==="docs_append"?<><p>Document: {String(selected.payload.document_id)}{selected.payload.tab_id?" · Tab "+String(selected.payload.tab_id):""}</p><p>Separator: {String(selected.payload.separator)}</p><pre className="action-payload">{({none:"",newline:"\n",blank_line:"\n\n"}[String(selected.payload.separator) as "none"|"newline"|"blank_line"]||"")+String(selected.payload.text)}</pre></>:<><p>To: {Array.isArray(selected.payload.to)?selected.payload.to.join(", "):""}</p><p>Subject: {String(selected.payload.subject)}</p><pre className="action-payload">{String(selected.payload.body)}</pre></>}
 <p className="input-hint">Payload hash: {selected.payload_hash}. The preview did not access or change the Google target.</p><details><summary>Action identity and source version</summary><p className="input-hint">Action: {selected.id}<br/>Source: {String(selected.artifact.id)}<br/>Source hash: {String(selected.artifact.hash)}<br/>Renderer: {selected.renderer}<br/>Operation key: {selected.operation_key}</p></details>
 <label className="check-label"><input type="checkbox" checked={reviewed} onChange={e=>setReviewed(e.target.checked)}/><span>I reviewed this action’s exact destination, text, separator and source version.</span></label>
 <div className="button-row"><button className="button" disabled={!reviewed||!live||busy||selected.state!=="prepared"} onClick={()=>void decide("approve")}>Approve this action</button><button className="secondary" disabled={busy||!["prepared","approved"].includes(selected.state)} onClick={()=>void decide("reject")}>Reject this action</button><button className="secondary" onClick={()=>void api<Effect>("internal/effects/"+selected.id).then(setSelected)}>Refresh action</button>{["unknown","reconciliation_required"].includes(selected.state)&&<button className="secondary" onClick={()=>void reconcile()}>Reconcile without writing</button>}</div>
 {!live && <p className="input-hint">Approval is unavailable until Google authorization and the independent live gates are ready.</p>}
 {selected.outcome && <p className="input-hint">{selected.state==="confirmed" ? selected.kind==="gmail_draft"?"Draft creation confirmed; email not sent.":"Append confirmed; document layout and recipient access not verified.":"Uncertain or failed outcomes never trigger another write automatically."}</p>}
 </>}
 </section>;
}
