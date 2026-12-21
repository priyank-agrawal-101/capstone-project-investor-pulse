"use client";
import { useState } from "react";
import { api, useData } from "@/lib/api";
import type { components } from "@/contracts/api";
import { Alert, SourceNote } from "@/components/ui";
type Explainer = components["schemas"]["Explainer"];
export function ExplainerReview() {
  const library = useData<Explainer[]>("internal/explainers", []);
  const [selected, setSelected] = useState<Explainer|null>(null);
  const [sources, setSources] = useState(false); const [excerpt, setExcerpt] = useState(false);
  const [error, setError] = useState("");
  async function activate() {
    if (!selected) return;
    try {
      setSelected(await api<Explainer>("internal/explainers/"+selected.id+"/activation", "POST", {
        version:selected.version, artifact_hash:selected.artifact_hash, sources_reviewed:sources, excerpt_reviewed:excerpt,
      })); await library.refresh(); setError("");
    } catch (error) {setError(error instanceof Error ? error.message : "Activation unavailable.");}
  }
  return <section className="review-panel"><h2>Reusable explainers</h2><p>Weekly recurrence can propose an explanation. Activation requires its own review of official claims and the exact reply excerpt.</p><Alert text={library.error || error}/>{library.data.map(item=><button className="review-item" key={item.id} onClick={()=>{setSelected(item);setSources(false);setExcerpt(false);}}>{item.title} · Version {item.version} · {item.status}</button>)}{!library.data.length && <p>No supported two-source candidate yet. Inspect the weekly run’s evidence gaps.</p>}{selected && <><h3>{selected.title}</h3><ul>{selected.bullets.map((text,index)=><li key={index}>{text}</li>)}</ul>{selected.sources.map(source=><div key={source.id}><p>{source.text}</p><SourceNote source={source}/></div>)}<h3>Exact reusable reply</h3><p>{selected.excerpt}</p><label className="check-label"><input type="checkbox" checked={sources} onChange={event=>setSources(event.target.checked)}/><span>I verified every claim, date and condition against the two official sources.</span></label><label className="check-label"><input type="checkbox" checked={excerpt} onChange={event=>setExcerpt(event.target.checked)}/><span>I reviewed the exact excerpt and its single official citation for later equivalent questions.</span></label><button className="button" disabled={!sources || !excerpt || selected.status==="active"} onClick={()=>void activate()}>Activate this version</button><p className="input-hint">Activation does not approve a pulse or external action.</p></>}</section>;
}
