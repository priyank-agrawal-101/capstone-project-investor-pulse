"use client";
import { useEffect, useRef, useState } from "react";
import { api, useData } from "@/lib/api";
import { Alert } from "@/components/ui";
import { previousWeek } from '@/lib/ist-week';

type Staged = { id: string; week: string | null; source_ref: string; sha256: string; rows: number; excluded: number; state: string; import_id: string | null; created_at: string };
type Detail = Staged & { sample: { date: string; rating: number; text: string }[]; coverage?: { complete: boolean | null; stop_reason: string } | null };
type Recent = { due_key: string; state: string; attempts: number; error: string | null; result: Record<string, unknown> | null; updated_at: string };
type Schedule = { kind: string; enabled: boolean; next_due: string; health: { admitted_nav_date?: string | null; stale?: boolean | null; pending_staged?: number }; recent: Recent[] };
type Schedules = { schedules: Schedule[]; weekly_pulse: { waiting_for_import: string[]; pending_staged_imports: number } };
const failure = (error: unknown) => (error instanceof Error ? error.message : "Operation unavailable.");
const names: Record<string, string> = { nav_refresh: "Daily NAV refresh", review_fetch: "Weekly review fetch" };
const when = (value: string) => new Date(value).toLocaleString("en-IN", { timeZone: "Asia/Kolkata", dateStyle: "medium", timeStyle: "short" }) + " IST";

type Controls = { busy: boolean; confirming: string | null; ask: (kind: string | null) => void; run: (kind: string) => void; toggle: (item: Schedule) => void };

function ScheduleStatus({ status, controls }: { status: Schedules; controls: Controls }) {
  if (!status.schedules.length && !status.weekly_pulse.waiting_for_import.length) return <p className="input-hint">Scheduled fetching is not enabled on this deployment. Reviewed files can still be staged below.</p>;
  return <div style={{ marginBottom: 20 }}>
    {status.schedules.map(item => {
      const last = item.recent[0], label = names[item.kind] || item.kind;
      return <div key={item.kind} style={{ marginTop: 12 }}>
        <p className="input-hint">
          <strong>{label}</strong> · {item.enabled ? "On" : "Paused"} · next {when(item.next_due)}
          {last && <> · last key {last.due_key}: {last.state}{last.error ? " (" + last.error + ")" : ""}</>}
          {item.kind === "nav_refresh" && item.health.admitted_nav_date && <> · latest admitted NAV {item.health.admitted_nav_date}{item.health.stale ? " — stale, check the source" : ""}</>}
        </p>
        <div className="button-row" style={{ marginTop: 8 }}>
          {controls.confirming === item.kind ? <>
            <button className="button" disabled={controls.busy} onClick={() => controls.run(item.kind)}>Confirm run now: {label}</button>
            <button className="secondary" disabled={controls.busy} onClick={() => controls.ask(null)}>Cancel</button>
            <p className="input-hint" style={{ flexBasis: "100%" }}>{item.kind === "nav_refresh" ? "This fetches the official AMFI file now. Newer NAVs are admitted and saved answers that cited the old NAV go back to review." : "This fetches last week's public reviews now and stages them. Nothing is imported until you approve it."}</p>
          </> : <>
            <button className="secondary" aria-label={"Run now: " + label} disabled={controls.busy || !item.enabled} onClick={() => controls.ask(item.kind)}>Run now</button>
            <button className="secondary" aria-label={(item.enabled ? "Pause: " : "Resume: ") + label} disabled={controls.busy} onClick={() => controls.toggle(item)}>{item.enabled ? "Pause" : "Resume"}</button>
          </>}
        </div>
      </div>;
    })}
    {status.weekly_pulse.waiting_for_import.length > 0 && <p className="alert" role="status">The scheduled weekly pulse is waiting for an approved import for week{status.weekly_pulse.waiting_for_import.length > 1 ? "s" : ""} {status.weekly_pulse.waiting_for_import.join(", ")}.</p>}
  </div>;
}

export function ScheduleTools({ refresh }: { refresh: () => Promise<void> }) {
  const status = useData<Schedules>("internal/schedules", { schedules: [], weekly_pulse: { waiting_for_import: [], pending_staged_imports: 0 } });
  const [notice, setNotice] = useState(""), [busy, setBusy] = useState(false), [confirming, setConfirming] = useState<string | null>(null);
  const working = useRef(false);
  async function runNow(kind: string) {
    if (working.current) return;
    working.current = true; setBusy(true);
    try {
      const result = await api<{ state: string; due_key: string; error: string | null; result: Record<string, unknown> }>("internal/schedules/" + kind + "/run", "POST", {});
      const detail = result.result?.advanced !== undefined ? " " + result.result.advanced + " schemes advanced." : result.result?.rows !== undefined ? " " + result.result.rows + " rows staged." : "";
      setNotice((names[kind] || kind) + " for " + result.due_key + ": " + result.state + (result.error ? " (" + result.error + ")" : "") + "." + detail);
      await Promise.all([status.refresh(), refresh()]);
    } catch (error) { setNotice(failure(error)); }
    finally { working.current = false; setBusy(false); setConfirming(null); }
  }
  async function toggle(item: Schedule) {
    if (working.current) return;
    working.current = true; setBusy(true);
    try {
      await api("internal/schedules/" + item.kind, "POST", { enabled: !item.enabled });
      setNotice((names[item.kind] || item.kind) + (item.enabled ? " paused. Nothing will run until you resume it." : " resumed."));
      await status.refresh();
    } catch (error) { setNotice(failure(error)); }
    finally { working.current = false; setBusy(false); }
  }
  return <section className="review-panel"><h3>Scheduled updates</h3><Alert text={notice || status.error} /><ScheduleStatus status={status.data} controls={{ busy, confirming, ask: setConfirming, run: kind => void runNow(kind), toggle: item => void toggle(item) }} /><button className="secondary" disabled={busy} onClick={() => void status.refresh()}>Refresh schedules</button></section>;
}

export function StagedImports({ refresh, selectedWeek, onApproved }: { refresh: () => Promise<void>; selectedWeek?: string; onApproved?: (week: string | null) => void }) {
  const list = useData<Staged[]>("internal/review-imports/staged", []);
  const [view, setView] = useState<Detail | null>(null);
  const [fullFile, setFullFile] = useState<{ id: string; csv: string } | null>(null);
  const [privacy, setPrivacy] = useState(false), [reuse, setReuse] = useState(false), [quotes, setQuotes] = useState(false);
  const [notice, setNotice] = useState(""), [busy, setBusy] = useState(false), [loading, setLoading] = useState(false);
  const [csv, setCsv] = useState(""), [week, setWeek] = useState(selectedWeek || previousWeek);
  const sequence = useRef(0), working = useRef(false), fileInput = useRef<HTMLInputElement>(null), fileSequence = useRef(0);
  useEffect(() => () => { ++sequence.current; ++fileSequence.current; }, []);
  const items = list.data.filter(item => !selectedWeek || item.week === selectedWeek);
  async function select(id: string, keepNotice = false) {
    const token = ++sequence.current;
    setView(null); setFullFile(null); setPrivacy(false); setReuse(false); setQuotes(false); setLoading(true);
    if (!keepNotice) setNotice("");
    try { const value = await api<Detail>("internal/review-imports/staged/" + id); if (token === sequence.current) setView(value); }
    catch (error) { if (token === sequence.current) setNotice(failure(error)); }
    finally { if (token === sequence.current) setLoading(false); }
  }
  async function reload() { await Promise.all([list.refresh(), refresh()]); }
  async function readFile() {
    if (!view || working.current) return;
    const id = view.id;
    working.current = true; setBusy(true);
    try {
      const file = await api<{ csv: string; sha256: string; rows: number }>(`internal/review-imports/staged/${id}/file`);
      if (file.sha256 !== view.sha256 || file.rows !== view.rows) throw new Error("Reload the file before reviewing it.");
      setFullFile({ id, csv: file.csv });
    } catch (error) { setPrivacy(false); setReuse(false); setQuotes(false); setNotice(failure(error)); }
    finally { working.current = false; setBusy(false); }
  }
  async function decide(approve: boolean) {
    if (!view || working.current || approve && (!privacy || !reuse)) return;
    working.current = true; setBusy(true);
    try {
      if (approve) {
        const result = await api<{ accepted: number; excluded: number }>("internal/review-imports/staged/" + view.id + "/approve", "POST", { expected_sha256: view.sha256, expected_count: view.rows, privacy_reviewed: privacy, reuse_reviewed: reuse, allow_quotes: quotes });
        setNotice(result.accepted + " new sanitized rows imported from the reviewed staged file; " + result.excluded + " excluded.");
      } else { await api("internal/review-imports/staged/" + view.id + "/reject", "POST", {}); setNotice("Staged import rejected. Nothing was imported."); }
      await reload(); await select(view.id, true);
    } catch (error) { setPrivacy(false); setReuse(false); setQuotes(false); setNotice(failure(error) + " Reload the file and review it again."); }
    finally { working.current = false; setBusy(false); }
  }
  async function stage() {
    if (working.current || !csv || !week) return;
    working.current = true; setBusy(true);
    try {
      const result = await api<{ id: string; rows: number; excluded: number; duplicate: boolean }>("internal/review-imports/staged", "POST", { csv, week, source_ref: "reviewer-upload" });
      setCsv(""); if (fileInput.current) fileInput.current.value = "";
      setNotice(result.duplicate ? "This exact file is already staged." : result.rows + " rows staged for review; " + result.excluded + " excluded. Nothing is imported yet.");
      await reload(); if (result.id) await select(result.id, true);
    } catch (error) { setNotice(failure(error)); }
    finally { working.current = false; setBusy(false); }
  }
  return <section className="review-panel" aria-labelledby="staged-heading">
    <h3 id="staged-heading">Review weekly feedback</h3>
    <p className="review-description">Choose a fetched file or upload one below. Read the private feedback and approve it for analysis before creating a report.</p>
    <Alert text={list.error} />
    <div className="review-layout"><aside aria-label="Feedback files">
      {items.map(item => <button className="review-item" disabled={busy} key={item.id} aria-pressed={view?.id === item.id} onClick={() => void select(item.id)}>Week of {item.week || "unspecified"}<span className="small-label">{item.rows} reviews · {item.state === "pending" ? "Needs review" : item.state === "approved" ? "Approved for analysis" : "Rejected"}</span></button>)}
      {!items.length && <p className="empty">No recent feedback files for this week. Upload a CSV below or choose another report week.</p>}
    </aside><div aria-busy={busy || loading}>{loading ? <p role="status">Loading the saved feedback file…</p> : view ? <>
      <h3>Week of {view.week}</h3><p>{view.rows} reviews kept · {view.excluded} excluded by the privacy filter</p>
      {view.coverage?.complete === false && <p className="alert" role="status">Source coverage is partial. Any report based on this file must keep that limitation visible.</p>}
      <details className="review-details"><summary>Private sample ({view.sample.length} of {view.rows})</summary>{view.sample.map((row, index) => <article className="knowledge-row" key={index}><span className="small-label">Rating {row.rating} · {when(row.date)}</span><p>{row.text}</p></article>)}</details>
      <button className="secondary" disabled={busy} onClick={() => void readFile()}>Read full feedback file</button>
      {fullFile?.id === view.id && <label className="review-details">Full exact staged CSV<textarea className="field" readOnly value={fullFile.csv} rows={8} /></label>}
      {view.state === "pending" ? <>
        <label className="check-label"><input type="checkbox" checked={privacy} disabled={busy} onChange={event => setPrivacy(event.target.checked)} /><span>Privacy and context review of this exact file is complete.</span></label>
        <label className="check-label"><input type="checkbox" checked={reuse} disabled={busy} onChange={event => setReuse(event.target.checked)} /><span>Source-use permissions for internal analysis have been reviewed.</span></label>
        <label className="check-label"><input type="checkbox" checked={quotes} disabled={busy} onChange={event => setQuotes(event.target.checked)} /><span>Optional: public quote reuse is cleared for these reviews. Leave unchecked to keep quotes off.</span></label>
        <div className="button-row"><button className="button" disabled={!privacy || !reuse || busy} onClick={() => void decide(true)}>Approve feedback for analysis</button><button className="secondary" disabled={busy} onClick={() => void decide(false)}>Reject this file</button></div>
        {(!privacy || !reuse) && <p className="input-hint">Read the full file and confirm privacy/context and source permissions to approve.</p>}
      </> : view.state === "approved" ? <div className="review-next"><p>Feedback approved for analysis. It can now be used to create a private report.</p>{onApproved && <button className="button" onClick={() => onApproved(view.week)}>Create draft from approved feedback</button>}</div> : <p className="input-hint">This file was rejected; nothing was imported.</p>}
      <details className="review-details"><summary>Technical details</summary><p className="input-hint">Source: {view.source_ref}<br />SHA-256: {view.sha256}<br />Staged {when(view.created_at)}{view.import_id && <><br />Imported as receipt {view.import_id}.</>}{view.coverage?.complete === false && <><br />Coverage finding: {view.coverage.stop_reason}</>}</p></details>
      <button className="secondary" disabled={busy} onClick={() => void select(view.id)}>Reload file</button>
    </> : <p>Select a file to inspect its private feedback.</p>}
      <section className="review-saved"><h3>Upload feedback for review</h3><p>Upload a CSV for the selected week. It stays private until you approve it for analysis.</p>
        <label>Reviewed week beginning Monday<input className="field" type="date" value={week} disabled={busy} readOnly={Boolean(selectedWeek)} onChange={event => setWeek(event.target.value)} /></label>
        <input ref={fileInput} className="field" aria-label="Reviewed CSV file to stage" type="file" accept=".csv,text/csv" disabled={busy} onChange={event => {
          const token = ++fileSequence.current, file = event.target.files?.[0]; setCsv("");
          if (file && file.size <= 1_000_000) void file.text().then(value => { if (token === fileSequence.current) setCsv(value); }).catch(() => setNotice("The file could not be read. Choose it again."));
          else if (file) setNotice("Choose a CSV smaller than one megabyte.");
        }} />
        <p className="input-hint">{csv ? "File loaded. Stage it, then review and approve the saved feedback." : "Columns: date, rating, text, optional review_id and quote_eligible. Remove reviewer names."}</p>
        <button className="secondary" disabled={busy || !csv || !week} onClick={() => void stage()}>Stage for review</button>
      </section>
    </div></div><Alert text={notice} />
  </section>;
}
