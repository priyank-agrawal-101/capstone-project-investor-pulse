"use client";
import { useRef, useState } from "react";
import type { components } from "@/contracts/api";
import { api, useData, type Pulse } from "@/lib/api";
import { Alert } from "@/components/ui";
import { failure, statusLabel } from "@/components/reviewer/shared";
type Effect = components["schemas"]["Effect"];
type Status = { status: string; code?: string; document_configured: boolean; recipients_configured: boolean; live_effects_enabled: boolean; authorization?: { connected: boolean; dry_run: boolean; docs_append_enabled: boolean; gmail_draft_enabled: boolean; granted_scopes?: string[] } };
export function ActionReview({ pulses, initialPulseId }: { pulses: Pulse[]; initialPulseId?: string }) {
  const actions = useData<Effect[]>("internal/effects", []), workspace = useData<Status | null>("internal/workspace", null);
  const [selected, setSelected] = useState<Effect | null>(null), [reviewed, setReviewed] = useState(false), [busy, setBusy] = useState(false), [error, setError] = useState(""), [notice, setNotice] = useState("");
  const [pulseId, setPulseId] = useState(initialPulseId || "");
  const working = useRef(false);
  const published = pulses.filter(pulse => pulse.status === "published"), pulse = published.find(pulse => pulse.id === pulseId) || published[0];
  const status = workspace.data;
  function select(value: Effect | null) { setSelected(value); setReviewed(false); setError(""); setNotice(""); }
  async function prepare(kind: "docs_append" | "gmail_draft") {
    if (!pulse || working.current) return;
    working.current = true; setBusy(true); setReviewed(false);
    try { select(await api<Effect>("internal/effects", "POST", { kind, artifact_kind: "pulse", artifact_id: pulse.id, artifact_version: pulse.version, separator: "blank_line" })); await actions.refresh(); }
    catch (error) { setError(failure(error)); }
    finally { working.current = false; setBusy(false); }
  }
  async function update(action: "approve" | "reject" | "refresh" | "reconcile") {
    if (!selected || working.current) return;
    working.current = true; setBusy(true);
    try {
      const path = "internal/effects/" + selected.id;
      const value = action === "refresh" ? await api<Effect>(path) : action === "reconcile" ? await api<Effect>(path + "/reconciliation", "POST", {}) : await api<Effect>(path + "/decisions", "POST", { version: selected.version, payload_hash: selected.payload_hash, decision: action, exact_preview_reviewed: reviewed });
      select(value); await actions.refresh();
      setNotice(action === "approve" ? "This exact action was approved. Approval alone does not execute it." : action === "reject" ? "This action was rejected." : action === "reconcile" ? "The saved outcome was checked without another write." : "Saved action refreshed. Review the current version before approving.");
    } catch (error) { setReviewed(false); setError(failure(error) + " Refresh the saved action before trying again."); }
    finally { working.current = false; setBusy(false); }
  }
  const live = Boolean(status?.live_effects_enabled && status.authorization?.connected && !status.authorization?.dry_run && status.authorization?.granted_scopes?.includes("https://www.googleapis.com/auth/" + (selected?.kind === "docs_append" ? "documents" : "gmail.compose")) && (selected?.kind === "docs_append" ? status.authorization?.docs_append_enabled : status.authorization?.gmail_draft_enabled));
  return <section className="review-panel"><h2>Google previews</h2><p className="review-description">Choose a published report, then preview a document update or email draft. A preview shows the exact destination and content without changing Google.</p><Alert text={error || notice || actions.error || workspace.error} />
    <p role="status">{!status ? "Checking Google connection…" : status.status === "blocked" ? "Google connection is unavailable. Check the configured connection before continuing." : status.authorization?.connected ? "Google authorization validated." : "Google authorization is still needed for action approval."}</p>
    {!published.length ? <p className="empty">Publish a weekly report first to prepare a Google preview.</p> : <label>Published report<select className="field" value={pulse?.id} disabled={busy} onChange={event => { setPulseId(event.target.value); select(null); }}>{published.map(pulse => <option key={pulse.id} value={pulse.id}>Week of {pulse.week} · Version {pulse.version}</option>)}</select></label>}
    <div className="button-row"><button className="secondary" disabled={!pulse || !status?.document_configured || busy} onClick={() => void prepare("docs_append")}>Preview document update</button><button className="secondary" disabled={!pulse || !status?.recipients_configured || busy} onClick={() => void prepare("gmail_draft")}>Preview email draft</button></div>
    {status && !status.document_configured && <p className="input-hint">Document preview needs a configured document target.</p>}{status && !status.recipients_configured && <p className="input-hint">Email preview needs configured internal recipients.</p>}
    <h3 className="review-saved">Saved Google actions</h3>{actions.data.map(action => <button className="review-item" disabled={busy} aria-pressed={selected?.id === action.id} key={action.id} onClick={() => select(action)}>{action.kind === "docs_append" ? "Document update" : "Email draft"} · Version {action.version} · {statusLabel(action.state)}</button>)}{!actions.loading && !actions.data.length && <p className="input-hint">No saved previews. Choose an available preview above.</p>}
    {selected && <section className="review-saved"><h3>Exact action preview</h3><p>Source report version {String(selected.artifact.version)} · Action version {selected.version}</p><p>Status: <strong>{statusLabel(selected.state)}</strong></p>
      {selected.kind === "docs_append" ? <><p>Document: {String(selected.payload.document_id)}{selected.payload.tab_id ? " · Tab " + String(selected.payload.tab_id) : ""}</p><p>Separator: {String(selected.payload.separator)}</p><pre className="action-payload">{({ none: "", newline: "\n", blank_line: "\n\n" }[String(selected.payload.separator) as "none" | "newline" | "blank_line"] || "") + String(selected.payload.text)}</pre></> : <><p>To: {Array.isArray(selected.payload.to) ? selected.payload.to.join(", ") : ""}</p><p>Subject: {String(selected.payload.subject)}</p><pre className="action-payload">{String(selected.payload.body)}</pre></>}
      <p className="input-hint">This preview did not access or change the Google target.</p>
      <label className="check-label"><input type="checkbox" checked={reviewed} disabled={busy || selected.state !== "prepared"} onChange={event => setReviewed(event.target.checked)} /><span>I reviewed this action’s exact destination, text, separator and source version.</span></label>
      <div className="button-row"><button className="button" disabled={!reviewed || !live || busy || selected.state !== "prepared"} onClick={() => void update("approve")}>Approve this action</button><button className="secondary" disabled={busy || !["prepared", "approved"].includes(selected.state)} onClick={() => void update("reject")}>Reject this action</button><button className="secondary" disabled={busy} onClick={() => void update("refresh")}>Refresh action</button>{["unknown", "reconciliation_required"].includes(selected.state) && <button className="secondary" disabled={busy} onClick={() => void update("reconcile")}>Check outcome without writing</button>}</div>
      {!live ? <p className="input-hint">Approval is unavailable until Google authorization and the independent live gates are ready.</p> : !reviewed && selected.state === "prepared" ? <p className="input-hint">Review the exact destination and content, then confirm the check to approve.</p> : null}
      {selected.state === "approved" && <p className="input-hint">Approved for this exact version. No action was dispatched by this screen.</p>}
      {selected.outcome && <p className="input-hint">{selected.state === "confirmed" ? selected.kind === "gmail_draft" ? "Draft creation confirmed; email not sent." : "Document update confirmed." : "The saved outcome needs checking. Use outcome review before any further action."}</p>}
      <details className="review-details"><summary>Technical details</summary><p className="input-hint">Action: {selected.id}<br />Payload hash: {selected.payload_hash}<br />Source: {String(selected.artifact.id)}<br />Source hash: {String(selected.artifact.hash)}<br />Renderer: {selected.renderer}<br />Operation key: {selected.operation_key}</p></details>
    </section>}
    <details className="review-details"><summary>Connection technical details</summary><p className="input-hint">{status?.code} · Live effects: {status?.live_effects_enabled ? "enabled separately" : "disabled"}</p></details>
  </section>;
}
