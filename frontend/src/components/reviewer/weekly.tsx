"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { api, ApiError, useData, type Dashboard, type Pulse } from "@/lib/api";
import type { components } from "@/contracts/api";
import { StagedImports } from "@/components/staged-imports";
import { Alert } from "@/components/ui";
import { previousWeek } from "@/lib/ist-week";
import { failure, statusLabel, type Location, type Navigate, type Step } from "./shared";
type Run = components["schemas"]["WeeklyRun"];
type Evidence = components["schemas"]["Review"];
type Receipt = components["schemas"]["ImportReceipt"];
const steps: { id: Step; label: string }[] = [{ id: "feedback", label: "Review feedback" }, { id: "draft", label: "Create draft" }, { id: "publish", label: "Review & publish" }];
const findings: Record<string, string> = { classification_incomplete: "Some feedback could not be classified. Inspect the partial coverage before publishing.", generated_synthesis_withheld: "The generated summary was withheld. This draft uses conservative, source-backed wording.", no_recurrence_signal: "There is no recurring question signal for this week.", SEMANTIC_REVIEW_FAILED: "The generated summary did not pass its evidence checks.", COVERAGE_INCOMPLETE: "The checked feedback is incomplete. A partial draft cannot be prepared yet." };

export function WeeklyReview({ data, refresh, location, navigate }: { data: Dashboard; refresh: () => Promise<void>; location: Location; navigate: Navigate }) {
  const week = location.week || previousWeek(), step = location.step || "feedback";
  const receipts = useData<Receipt[]>("internal/review-imports", []);
  const [run, setRun] = useState<Run | null>(null), [pulse, setPulse] = useState<Pulse | null>(null);
  const [evidence, setEvidence] = useState<Evidence[]>([]), [evidenceReady, setEvidenceReady] = useState(false);
  const [quotes, setQuotes] = useState(false), [reuse, setReuse] = useState(false);
  const [mode, setMode] = useState("baseline"), [questionWeek, setQuestionWeek] = useState("");
  const [busy, setBusy] = useState(false), [loading, setLoading] = useState(false), [error, setError] = useState("");
  const [reload, setReload] = useState(0), [notice, setNotice] = useState("");
  const mounted = useRef(true);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  const working = useRef(false), current = useRef(location);
  current.current = location;
  const changeStep = (next: Step) => navigate({ ...location, view: "weekly", week, step: next });

  useEffect(() => {
    if (!location.run) { setRun(null); return; }
    if (run?.id === location.run) return;
    let cancelled = false;
    void api<Run>("internal/weekly-runs/" + location.run).then(value => { if (!cancelled) { setRun(value); setError(""); } }).catch(error => { if (!cancelled) setError(failure(error)); });
    return () => { cancelled = true; };
  }, [location.run]);

  useEffect(() => {
    if (!run || run.id !== location.run) return;
    if (run.state === "completed") {
      if (run.pulse_id && !location.pulse) navigate({ ...location, week: run.week, step: "publish", pulse: run.pulse_id }, true);
      return;
    }
    if (run.state !== "queued" && run.state !== "running") return;
    let cancelled = false;
    const timer = setTimeout(() => {
      void api<Run>("internal/weekly-runs/" + run.id).then(value => { if (!cancelled) { setRun(value); setError(""); if (value.state === "completed") void refresh(); } }).catch(error => { if (!cancelled) setError(failure(error)); });
    }, 1000);
    return () => { cancelled = true; clearTimeout(timer); };
  }, [run, location.run, location.pulse, navigate, refresh]);

  useEffect(() => {
    setQuotes(false); setReuse(false); setPulse(null); setEvidence([]); setEvidenceReady(false); setError("");
    if (!location.pulse) { setLoading(false); return; }
    let cancelled = false;
    setLoading(true);
    void Promise.all([api<Pulse>("internal/pulses/" + location.pulse), api<Evidence[]>("internal/weekly-runs/" + location.pulse + "/evidence")]).then(([value, rows]) => {
      if (!cancelled) { setPulse(value); setEvidence(rows); setEvidenceReady(true); }
    }).catch(error => { if (!cancelled) setError(failure(error) + " Reload this report before approving it."); }).finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [location.pulse, reload]);

  async function generate(partial = false) {
    if (working.current || partial && !run) return;
    working.current = true; setBusy(true); setError("");
    const chosenWeek = week;
    try {
      const value = partial ? await api<Run>("internal/weekly-runs/" + run!.id + "/reviewable-draft", "POST", {}) : await api<Run>("internal/weekly-runs", "POST", { week, mode, question_week: questionWeek || undefined });
      if (!mounted.current || (current.current.week || previousWeek()) !== chosenWeek || current.current.view !== "weekly") return;
      setRun(value); navigate({ view: "weekly", week: value.week, run: value.id, step: value.pulse_id ? "publish" : "draft", pulse: value.pulse_id || undefined }, true); await refresh();
    } catch (error) { setError(failure(error)); }
    finally { working.current = false; setBusy(false); }
  }
  async function refreshRun() {
    const id = location.run;
    if (!id || working.current) return;
    working.current = true; setBusy(true);
    try { const value = await api<Run>("internal/weekly-runs/" + id); if (current.current.run === id) { setRun(value); setError(""); } }
    catch (error) { setError(failure(error)); }
    finally { working.current = false; setBusy(false); }
  }
  async function publish() {
    if (!pulse || pulse.id !== location.pulse || !quotes || !reuse || !evidenceReady || working.current || loading) return;
    working.current = true; setBusy(true); setError("");
    try { const value = await api<Pulse>("internal/pulses/" + pulse.id + "/publication", "POST", { version: pulse.version, payload_hash: pulse.payload_hash, quotes_reviewed: quotes, public_reuse_reviewed: reuse }); if (current.current.pulse === value.id) setPulse(value); await refresh(); }
    catch (error) { setQuotes(false); setReuse(false); if (error instanceof ApiError && error.status === 409) { setNotice("The report changed. Review the refreshed preview and evidence before publishing."); setReload(value => value + 1); } else setError(failure(error)); }
    finally { working.current = false; setBusy(false); }
  }
  const listed = receipts.data.filter(item => item.week === week);
  const reports = data.pulses.filter(item => item.week === week);
  const readingRun = Boolean(location.run && (!run || run.id !== location.run));
  const running = run && run.id === location.run && (run.state === "queued" || run.state === "running");
  const runFindings = [...(run?.pulse_findings || []), ...(run?.explainer_findings || [])];
  return <><h2>Weekly reports</h2><p className="review-description">Review feedback, create a private draft, then check exactly what readers will see.</p>
    <label className="review-week">Report week beginning Monday<input className="field" type="date" value={week} disabled={busy} onChange={event => { setRun(null); navigate({ view: "weekly", week: event.target.value, step: "feedback" }); }} /></label>
    <ol className="review-steps">{steps.map((item, index) => <li key={item.id} aria-current={step === item.id ? "step" : undefined}><button disabled={busy} onClick={() => changeStep(item.id)}><span aria-hidden="true">{index + 1}</span>{item.label}</button></li>)}</ol>
    {step === "feedback" && <><StagedImports key={week} refresh={async () => { await Promise.all([refresh(), receipts.refresh()]); }} selectedWeek={week} onApproved={approvedWeek => navigate({ view: "weekly", week: approvedWeek || week, step: "draft" })} />
      <div className="review-next"><p>Already approved the feedback? Continue to create a draft, or open an existing report below.</p><button className="secondary" onClick={() => changeStep("draft")}>Continue to create draft</button></div></>}
    {step === "draft" && <section className="review-panel"><h3>Create a private draft</h3><p>The report uses approved feedback within the selected IST week. Creation does not publish it.</p>
      <Alert text={receipts.error} />{listed.length ? <ul>{listed.map(item => <li key={item.id}>{item.source_ref} · {item.accepted} newly accepted reviews{item.source_complete === false ? " · Partial source coverage" : ""}</li>)}</ul> : <p className="input-hint">No recent approved file is listed for this week. Review feedback first if needed; older imports can still be used.</p>}
      <details className="review-details"><summary>Analysis options</summary><label>Analysis method<select className="field" value={mode} disabled={busy || Boolean(running)} onChange={event => setMode(event.target.value)}><option value="baseline">Rule-based summary (no model calls)</option><option value="model" disabled={!data.capabilities.model_drafting}>Verified model summary</option></select></label>{!data.capabilities.model_drafting && <p className="input-hint">Model analysis is unavailable on this deployment. Use the rule-based summary.</p>}<label>Question signal week (optional)<input className="field" type="date" value={questionWeek} disabled={busy || Boolean(running)} onChange={event => setQuestionWeek(event.target.value)} /></label><p className="input-hint">Leave blank to use the report week. Question signals remain separate from feedback counts.</p></details>
      <button className="button" disabled={busy || readingRun || Boolean(running) || !week} onClick={() => void generate()}>Create weekly draft</button>{running && <p className="input-hint">A saved job is already running. Wait or refresh its status below.</p>}
    </section>}
    <Alert text={error || notice} />
    {location.run && <section className="review-run" aria-label="Saved draft job"><p role="status">{!run ? "Reading the saved draft job…" : run.state === "queued" ? "Draft queued. You can return later to this saved job." : run.state === "running" ? "Creating the draft from approved feedback…" : run.state === "failed" ? "The draft could not be completed. Refresh its saved status and review the findings." : run.pulse_id ? "Draft ready for review." : "The summary was withheld. Check whether a source-backed partial draft is available."}</p>
      {runFindings.map(value => <p className="input-hint" key={value}>{findings[value] || "An evidence or processing check needs attention. See technical details for the recorded finding."}</p>)}
      <div className="button-row"><button className="secondary" disabled={busy} onClick={() => void refreshRun()}>Refresh status</button>{run?.state === "completed" && !run.pulse_id && <button className="secondary" disabled={busy} onClick={() => void generate(true)}>Prepare a source-backed partial draft</button>}</div>
      <details className="review-details"><summary>Technical details</summary><p className="input-hint">Job: {location.run}</p>{runFindings.length > 0 && <p className="input-hint">{runFindings.join(", ")}</p>}</details>
    </section>}
    {reports.length > 0 && <section className="review-report-list"><h3>Recent reports for this week</h3>{reports.map(item => <button className="review-item" key={item.id} disabled={busy} aria-pressed={location.pulse === item.id} onClick={() => navigate({ view: "weekly", week: item.week, pulse: item.id, step: "publish" })}>Week of {item.week}<span className="small-label">{statusLabel(item.status)} · {item.total} reviews · Version {item.version}</span></button>)}</section>}
    {step === "publish" && <section className="review-panel" aria-busy={loading || busy}>{loading ? <p role="status">Loading the exact report and private evidence…</p> : pulse ? <>
      <span className="status-pill">{statusLabel(pulse.status)}</span><h3>Exact public preview</h3><p className="preserve review-preview">{pulse.body}</p>
      {pulse.partial && <p className="alert">This report has partial evidence. Check the limitations before publishing.</p>}
      <details className="review-details"><summary>Private evidence and quote context</summary>{evidence.length ? evidence.map(item => <article className="knowledge-row" key={item.id}><span className="small-label">{item.theme} · Rating {item.rating} · {item.date.slice(0, 10)}</span><p>{item.text}</p></article>) : <p>No private review rows are attached to this preview. Check the recorded coverage.</p>}</details>
      {pulse.signals.map(signal => <p key={signal.title + signal.origin}>{signal.origin === "reviewer_validation" ? "Reviewer validation · " : "Investor questions · "}{signal.title}: {signal.count} submissions{signal.week ? " · Week of " + signal.week : ""}</p>)}
      <p className="input-hint">{pulse.total} reviews · {pulse.body.split(/\s+/).length} words · Version {pulse.version}</p>
      {pulse.status !== "published" ? <><label className="check-label"><input type="checkbox" checked={quotes} disabled={busy} onChange={event => setQuotes(event.target.checked)} /><span>I reviewed quote context, exact wording, theme interpretation and counts.</span></label><label className="check-label"><input type="checkbox" checked={reuse} disabled={busy} onChange={event => setReuse(event.target.checked)} /><span>The exact public output is cleared for reuse and contains no identifying information.</span></label>
        <button className="button" disabled={busy || !quotes || !reuse || !evidenceReady} onClick={() => void publish()}>Publish weekly report</button>{(!quotes || !reuse) && <p className="input-hint">Read the preview and evidence, then complete both confirmations to publish.</p>}<p className="input-hint">Publishing makes this report public. Google actions require a separate review.</p></> : <div className="review-next"><p role="status">This version is published. Readers can now open it.</p><Link className="button" href="/pulse">View public report</Link><button className="secondary" onClick={() => navigate({ view: "google", pulse: pulse.id })}>Open Google previews</button></div>}
      <details className="review-details"><summary>Technical details</summary><p className="input-hint">Report: {pulse.id}<br />Payload hash: {pulse.payload_hash}</p></details>
      <button className="secondary" disabled={busy} onClick={() => setReload(value => value + 1)}>Reload report</button>
    </> : <div className="empty"><p>Choose a report above, or create a draft for this week.</p><button className="secondary" onClick={() => changeStep("draft")}>Go to create draft</button>{location.pulse && <button className="secondary" onClick={() => setReload(value => value + 1)}>Reload report</button>}</div>}</section>}
  </>;
}
