"use client";
import { useEffect, useRef, useState } from "react";
import { api, ApiError, type Dashboard, type Source } from "@/lib/api";
import type { components } from "@/contracts/api";
import { Alert, SourceNote } from "@/components/ui";
import { failure, ReviewSteps } from "./shared";
type Draft = components["schemas"]["DraftReview"];

export function QuestionReview({ data, refresh, openLibrary }: { data: Dashboard; refresh: () => Promise<void>; openLibrary: () => void }) {
  const [filter, setFilter] = useState("Needs review");
  const [view, setView] = useState<Draft | null>(null);
  const [text, setText] = useState(""), [sourceId, setSourceId] = useState("");
  const [verified, setVerified] = useState(false), [savedReviewed, setSavedReviewed] = useState(false);
  const [error, setError] = useState(""), [notice, setNotice] = useState(""), [busy, setBusy] = useState(false), [loading, setLoading] = useState(false);
  const request = useRef(0), working = useRef(false);
  useEffect(() => () => { ++request.current; }, []);
  const sources: Source[] = [];
  for (const item of data.knowledge.filter(item => item.active && item.kind !== "video")) for (const source of [item.source, ...Object.values(item.field_sources || {})]) if (!sources.some(other => other.id === source.id)) sources.push(source);
  function load(value: Draft) {
    setView(value); setText(value.pending?.text || value.question.reply?.text || "");
    setSourceId(value.pending?.source.id || value.question.reply?.source.id || sources[0]?.id || "");
    setVerified(false); setSavedReviewed(false);
  }
  async function select(id: string, keepNotice = false) {
    const token = ++request.current;
    setLoading(true); setView(null); setVerified(false); setSavedReviewed(false); setError(""); if (!keepNotice) setNotice("");
    try { const value = await api<Draft>("internal/drafts/" + id); if (token === request.current) load(value); }
    catch (error) { if (token === request.current) setError(failure(error)); }
    finally { if (token === request.current) setLoading(false); }
  }
  const original = view?.pending || view?.question.reply;
  const dirty = text !== (original?.text || "") || sourceId !== (original?.source.id || sources[0]?.id || "");
  async function mutate(decision?: "approve" | "reject") {
    if (!view || working.current || loading) return;
    if (decision === "approve" && (!view.pending || dirty || !savedReviewed)) return;
    if (!decision && (!verified || !text.trim() || !sourceId)) return;
    const id = view.question.id;
    working.current = true; setBusy(true); setError("");
    try {
      if (decision) await api("internal/drafts/" + id + "/decisions", "POST", { version: view.question.version, decision });
      else await api("internal/drafts/" + id, "PATCH", { version: view.question.version, text, source_id: sourceId, verified_claims: verified });
      setNotice(decision === "approve" ? "The saved answer was published. Check the status below for any remaining questions." : decision === "reject" ? "The saved draft was rejected. Any prior published answer remains available." : "Draft saved privately. Review the saved preview below before publishing.");
      await refresh(); await select(id, true);
    } catch (error) {
      setVerified(false); setSavedReviewed(false); setNotice("");
      if (error instanceof ApiError && error.status === 409) { await select(id, true); setError("This question changed. Review the refreshed version before saving or publishing."); }
      else setError(failure(error));
    } finally { working.current = false; setBusy(false); }
  }
  const items = data.questions.filter(item => filter === "Answered history" ? Boolean(item.reply) : item.status === "needs_review");
  const source = sources.find(item => item.id === sourceId);
  return <><h2>Review questions</h2><p className="review-description">Check the question and its official evidence, save a private draft, then publish the saved answer.</p>
    <div className="review-tabs" role="group" aria-label="Question views">{["Needs review", "Answered history"].map(label => <button className="tab-button" key={label} aria-pressed={filter === label} disabled={busy} onClick={() => { setFilter(label); ++request.current; setView(null); setLoading(false); setError(""); setNotice(""); }}>{label}</button>)}</div>
    <div className="review-layout"><aside aria-label="Recent questions">{items.map(item => <button className="review-item" key={item.id} aria-pressed={view?.question.id === item.id} disabled={busy} onClick={() => void select(item.id)}>{item.text}<span className="small-label">{item.status === "needs_review" ? "Needs review" : "Answered"}</span></button>)}{!items.length && <p className="empty">{filter === "Needs review" ? "No recent questions need review. You can check answered history." : "No recent answered questions."}</p>}</aside>
      <section className="review-panel" aria-busy={busy || loading}>{loading ? <p role="status">Loading the saved question…</p> : view ? <>
        <h3>{view.question.text}</h3>{view.question.notice && <p className="review-next">{view.question.notice}</p>}
        {(view.question.unresolved_scopes?.length || 0) > 0 && <p className="input-hint">Still unresolved: {view.question.unresolved_scopes?.join(", ")}</p>}
        {view.question.reply && <div className="question-bubble"><strong className="small-label">Existing published answer</strong><p className="preserve">{view.question.reply.text}</p><SourceNote source={view.question.reply.source} /></div>}
        {(view.question.evidence || []).length > 0 && <details className="review-details"><summary>Official evidence for this question</summary>{(view.question.evidence || []).map(item => <article className="knowledge-row" key={item.id}><p className="preserve">{item.text}</p><SourceNote source={item} /></article>)}</details>}
        <ReviewSteps labels={["Edit answer", "Save draft", "Review & publish"]} current={view.pending && !dirty ? 2 : 0} />
        {!sources.length ? <div className="empty"><p>An approved official source is needed before you can save an answer.</p><button className="secondary" onClick={openLibrary}>Review official sources</button></div> : <>
          <label>Answer draft<textarea aria-label="Answer draft" className="field" rows={6} maxLength={700} value={text} disabled={busy} onChange={event => { setText(event.target.value); setVerified(false); setSavedReviewed(false); }} /></label>
          <label>Official source<select className="field" value={sourceId} disabled={busy} onChange={event => { setSourceId(event.target.value); setVerified(false); setSavedReviewed(false); }}>{!sources.some(item => item.id === sourceId) && <option value={sourceId}>Select a current approved source</option>}{sources.map(item => <option key={item.id} value={item.id}>{item.text.slice(0, 85)}</option>)}</select></label>
          {source && <div className="review-saved"><h3>Selected official evidence</h3><p className="preserve">{source.text}</p><SourceNote source={source} /></div>}
          <label className="check-label"><input type="checkbox" checked={verified} disabled={busy} onChange={event => setVerified(event.target.checked)} /><span>I verified every factual claim and condition against the admitted source.</span></label>
          <div className="button-row"><button className="button" disabled={busy || !verified || !text.trim() || !source} onClick={() => void mutate()}>Save draft</button>{dirty && <button className="secondary" disabled={busy} onClick={() => load(view)}>Discard unsaved changes</button>}</div>
          {(!verified || !text.trim() || !source) && <p className="input-hint">To save, write an answer, choose a current official source, and confirm your factual checks.</p>}
        </>}
        {view.pending && <section className="review-saved"><h3>Saved draft to publish</h3><p className="preserve">{view.pending.text}</p><SourceNote source={view.pending.source} />
          <p className="input-hint">Version {view.question.version}. Publishing uses this saved text and source.</p>
          <label className="check-label"><input type="checkbox" checked={savedReviewed} disabled={busy || dirty} onChange={event => setSavedReviewed(event.target.checked)} /><span>I reviewed this exact saved answer and its official source.</span></label>
          {dirty && <p className="alert">You have unsaved changes. Save them or discard them before publishing.</p>}
          <div className="button-row"><button className="button" disabled={busy || dirty || !savedReviewed} onClick={() => void mutate("approve")}>Publish saved answer</button><button className="secondary" disabled={busy || dirty} onClick={() => void mutate("reject")}>Reject saved draft</button></div>
          {!dirty && !savedReviewed && <p className="input-hint">Read the saved preview and confirm your review to publish.</p>}
        </section>}
      </> : <p>Select a question to read its saved answer and evidence.</p>}<Alert text={error || notice} /></section>
    </div>
  </>;
}
