"use client";
import { useRef, useState } from "react";
import { api, useData } from "@/lib/api";
import type { components } from "@/contracts/api";
import { Alert, SourceNote } from "@/components/ui";
import { failure, statusLabel } from "@/components/reviewer/shared";
type Explainer = components["schemas"]["Explainer"];
export function ExplainerReview() {
  const library = useData<Explainer[]>("internal/explainers", []);
  const [selected, setSelected] = useState<Explainer | null>(null);
  const [sources, setSources] = useState(false), [excerpt, setExcerpt] = useState(false), [busy, setBusy] = useState(false);
  const [error, setError] = useState(""), [notice, setNotice] = useState("");
  const working = useRef(false);
  function select(value: Explainer | null) { setSelected(value); setSources(false); setExcerpt(false); setError(""); setNotice(""); }
  async function activate() {
    if (!selected || !sources || !excerpt || working.current) return;
    working.current = true; setBusy(true);
    try {
      setSelected(await api<Explainer>("internal/explainers/" + selected.id + "/activation", "POST", { version: selected.version, artifact_hash: selected.artifact_hash, sources_reviewed: sources, excerpt_reviewed: excerpt }));
      await library.refresh(); setError(""); setNotice("This reviewed answer is active for later equivalent questions.");
    } catch (error) { setSources(false); setExcerpt(false); setError(failure(error) + " Reload the answer and review the current version."); }
    finally { working.current = false; setBusy(false); }
  }
  async function reload() {
    if (!selected || working.current) return;
    working.current = true; setBusy(true); setSources(false); setExcerpt(false);
    try { select(await api<Explainer>("internal/explainers/" + selected.id)); await library.refresh(); }
    catch (error) { setSelected(null); setError(failure(error)); }
    finally { working.current = false; setBusy(false); }
  }
  return <section className="review-panel"><h3>Review reusable answers</h3><p className="review-description">Check the official evidence and exact answer excerpt. Activation makes this version available for later equivalent questions.</p><Alert text={library.error || error || notice} />
    {library.data.map(item => <button className="review-item" key={item.id} aria-pressed={selected?.id === item.id} disabled={busy} onClick={() => select(item)}>{item.title} · Version {item.version} · {statusLabel(item.status)}</button>)}
    {!library.loading && !library.data.length && <p className="empty">No reusable answers are waiting here. Weekly analysis can propose one when supported recurring questions are found.</p>}
    {selected && <><h3>{selected.title}</h3><ul>{selected.bullets.map((text, index) => <li key={index}>{text}</li>)}</ul><h3>Official evidence</h3>{selected.sources.map(source => <div className="knowledge-row" key={source.id}><p>{source.text}</p><SourceNote source={source} /></div>)}
      <section className="review-saved"><h3>Exact reusable answer</h3><p className="preserve">{selected.excerpt}</p><p className="input-hint">Version {selected.version}. Review this exact text and citation before activating it.</p></section>
      <label className="check-label"><input type="checkbox" checked={sources} disabled={busy || selected.status === "active"} onChange={event => setSources(event.target.checked)} /><span>I verified every claim, date and condition against the two official sources.</span></label>
      <label className="check-label"><input type="checkbox" checked={excerpt} disabled={busy || selected.status === "active"} onChange={event => setExcerpt(event.target.checked)} /><span>I reviewed the exact excerpt and its single official citation for later equivalent questions.</span></label>
      <div className="button-row"><button className="button" disabled={busy || !sources || !excerpt || selected.status === "active"} onClick={() => void activate()}>{selected.status === "active" ? "Answer active in library" : "Activate reviewed answer"}</button><button className="secondary" disabled={busy} onClick={() => void reload()}>Reload answer</button></div>
      {selected.status !== "active" && (!sources || !excerpt) && <p className="input-hint">Complete both evidence and excerpt confirmations to activate.</p>}<p className="input-hint">This decision applies to the reusable answer. Weekly reports and Google actions have separate approvals.</p>
    </>}
  </section>;
}
