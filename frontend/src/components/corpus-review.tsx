"use client";
import { useEffect, useRef, useState } from "react";
import { api, useData } from "@/lib/api";
import { Alert } from "@/components/ui";
import { failure, ReviewSteps, statusLabel } from "@/components/reviewer/shared";
type Candidate = { id: string; candidate_hash: string; decision: string; role: string; title: string; field: string | null; disposition: string };
type Preview = { candidate: { id: string; role: string; record: Record<string, unknown>; snapshot: { citation_url: string; sha256: string; checked_at: string }; identities: Record<string, unknown>[]; document: unknown; conflicts: unknown[]; exclusions: string[] }; candidate_hash: string; decision: string };
type Build = { id: string; build_hash: string; active?: boolean; receipt: { counts_by_role: Record<string, number>; scheme_coverage: unknown[]; support_coverage: Record<string, string>; excluded_or_pending: Record<string, number> } };
type Builds = { active: string | null; builds: Build[] };
const roleNames: Record<string, string> = { fact: "Fund fact", support: "Support procedure", education: "Learning content", scheme_terms: "Fund terms" };
const fieldNames: Record<string, string> = { nav: "Net asset value (NAV)", ber: "Base expense ratio (BER)", ter: "Total expense ratio (TER)" };
const readable = (value: unknown): string => value === null || value === undefined ? "Not available" : typeof value === "string" || typeof value === "number" ? String(value) : Array.isArray(value) ? value.map(readable).join(" · ") : JSON.stringify(value);

export function CorpusReview({ refresh }: { refresh: () => Promise<void> }) {
  const [offset, setOffset] = useState(0), [filter, setFilter] = useState("pending");
  const list = useData<Candidate[]>("internal/corpus/candidates?offset=" + offset + "&limit=50" + (filter ? "&decision=" + filter : ""), []);
  const builds = useData<Builds>("internal/corpus/builds", { active: null, builds: [] });
  const [view, setView] = useState<Preview | null>(null), [reviewed, setReviewed] = useState(false), [currency, setCurrency] = useState("dated"), [supersession, setSupersession] = useState(false);
  const [busy, setBusy] = useState(false), [loading, setLoading] = useState(false), [error, setError] = useState(""), [notice, setNotice] = useState("");
  const [reviewedBuild, setReviewedBuild] = useState("");
  const sequence = useRef(0), working = useRef(false);
  useEffect(() => () => { ++sequence.current; }, []);
  async function select(id: string) {
    const token = ++sequence.current; setView(null); setReviewed(false); setSupersession(false); setCurrency("dated"); setLoading(true); setError("");
    try { const value = await api<Preview>("internal/corpus/candidates/" + id); if (token === sequence.current) setView(value); }
    catch (error) { if (token === sequence.current) setError(failure(error)); }
    finally { if (token === sequence.current) setLoading(false); }
  }
  async function operate(action: "approve" | "exclude" | "retire" | "build" | "activate", build?: Build) {
    if (working.current) return;
    if (action === "activate" && (!build || reviewedBuild !== build.build_hash)) return;
    working.current = true; setBusy(true); setError(""); setNotice(""); setReviewedBuild("");
    try {
      if (action === "build") { await api<Build>("internal/corpus/builds", "POST", {}); await builds.refresh(); setNotice("Library version prepared. Check its coverage below, then activate the version you want to use."); }
      else if (action === "activate" && build) { await api("internal/corpus/builds/" + build.id + "/activation", "POST", { build_hash: build.build_hash, expected_active: builds.data.active }); await builds.refresh(); await refresh(); setNotice("This library version is now active for supported answers."); }
      else if (view) {
        if (action === "retire") { await api("internal/corpus/candidates/" + view.candidate.id + "/retirement", "POST", { candidate_hash: view.candidate_hash, reason: "uncertain" }); await refresh(); }
        else await api("internal/corpus/candidates/" + view.candidate.id + "/decision", "POST", { candidate_hash: view.candidate_hash, decision: action, role: view.candidate.role, currency, reviewed, supersession_reviewed: supersession });
        await list.refresh(); await select(view.candidate.id); setNotice(action === "approve" ? "Source approved. Prepare a library version below when your source review is complete." : action === "retire" ? "Evidence retired from use. Check the updated library and affected answers." : "Source excluded from the next library version.");
      }
    } catch (error) { setReviewed(false); setSupersession(false); setError(failure(error) + " Reload the source or library versions before trying again."); }
    finally { working.current = false; setBusy(false); }
  }
  const candidate = view?.candidate, record = candidate?.record;
  const blocked = Boolean(candidate && (candidate.conflicts.length || candidate.exclusions.length || record?.disposition !== "reviewable" || currency === "uncertain" || currency === "superseded"));
  const needsDocuments = Boolean(candidate?.document);
  return <section><h3>Review official sources</h3><p className="review-description">Approve exact source content, prepare a version from approved material, then activate that library version.</p>
    <ReviewSteps labels={["Review & approve sources", "Prepare library version", "Activate reviewed version"]} current={0} />
    <Alert text={error || notice || list.error || builds.error} />
    <div className="filter-bar"><label>Source status<select className="field" value={filter} disabled={busy} onChange={event => { setFilter(event.target.value); setOffset(0); ++sequence.current; setView(null); setLoading(false); }}><option value="pending">Needs review</option><option value="approve">Approved sources</option><option value="exclude">Excluded sources</option><option value="">All sources</option></select></label></div>
    <div className="review-layout"><aside>{list.loading ? <p>Loading sources…</p> : list.data.map(item => <button className="review-item" disabled={busy} aria-pressed={view?.candidate.id === item.id} key={item.id} onClick={() => void select(item.id)}>{item.title || roleNames[item.role] || "Official source"}{item.field && " · " + (fieldNames[item.field] || item.field.replaceAll("_", " "))}<span className="small-label">{roleNames[item.role] || item.role} · {statusLabel(item.decision)}</span></button>)}{!list.loading && !list.data.length && <p className="empty">No sources in this view. Change the status filter to see approved material.</p>}
      <div className="button-row"><button className="secondary" disabled={busy || offset === 0} onClick={() => { setOffset(Math.max(0, offset - 50)); ++sequence.current; setView(null); }}>Previous sources</button><button className="secondary" disabled={busy || list.data.length < 50} onClick={() => { setOffset(offset + 50); ++sequence.current; setView(null); }}>Next sources</button></div>
    </aside><div className="review-panel" aria-busy={busy || loading}>{loading ? <p>Loading the exact source…</p> : candidate && record ? <>
      <h3>{candidate.identities.length ? candidate.identities.map(identity => readable(identity.name)).join(" / ") : readable(record.heading_ancestry || roleNames[candidate.role])}</h3><span className="status-pill">{statusLabel(view!.decision)}</span><p>{roleNames[candidate.role] || candidate.role}</p>
      {record.text ? <p className="preserve review-preview">{readable(record.text)}</p> : <p className="review-preview"><strong>{fieldNames[String(record.field)] || readable(record.field).replaceAll("_", " ")}:</strong> {readable(record.value)} {readable(record.unit)}</p>}
      <dl className="review-facts">{["effective_date", "document_date", "date_basis", "availability", "conditions", "location"].filter(key => record[key] !== undefined && record[key] !== null).map(key => <div key={key}><dt>{key.replaceAll("_", " ")}</dt><dd>{readable(record[key])}</dd></div>)}</dl>
      <a href={candidate.snapshot.citation_url} target="_blank" rel="noreferrer">Open official source ↗</a><p className="input-hint">Checked {candidate.snapshot.checked_at}</p>
      {candidate.identities.map((identity, index) => <p className="input-hint" key={index}>Fund identity: {[identity.name, identity.plan, identity.option, identity.isin].filter(Boolean).map(readable).join(" · ")}</p>)}
      {Boolean(candidate.document) && <details className="review-details"><summary>Document and applicable addenda</summary><pre className="action-payload">{JSON.stringify(candidate.document, null, 2)}</pre></details>}
      {blocked && <p className="alert">This source cannot be approved: {candidate.conflicts.length ? "conflicting evidence" : candidate.exclusions.length ? candidate.exclusions.join(", ") : record.disposition !== "reviewable" ? "the captured content is not eligible for review" : "the source is uncertain or superseded"}. Review it for exclusion instead.</p>}
      <label>Source date review<select className="field" value={currency} disabled={busy} onChange={event => { setCurrency(event.target.value); setReviewed(false); }}><option value="dated">Official source or document date verified</option><option value="snapshot">Procedure or terms checked on the capture date</option><option value="uncertain">Date uncertain — exclude</option><option value="superseded">Replaced by newer content — exclude</option></select></label>
      <label className="check-label"><input type="checkbox" checked={supersession} disabled={busy} onChange={event => setSupersession(event.target.checked)} />Document and applicable addenda reviewed</label>
      <label className="check-label"><input type="checkbox" checked={reviewed} disabled={busy} onChange={event => setReviewed(event.target.checked)} />I reviewed this exact content, applicability, source-use and currency.</label>
      <div className="button-row"><button className="button" disabled={busy || !reviewed || blocked || needsDocuments && !supersession || view!.decision === "approve"} onClick={() => void operate("approve")}>{view!.decision === "approve" ? "Source approved" : "Approve source"}</button><button className="secondary" disabled={busy || !reviewed} onClick={() => void operate("exclude")}>Exclude source</button></div>
      {!reviewed && <p className="input-hint">Read the evidence and confirm its applicability, permissions, and date before deciding.</p>}{needsDocuments && !supersession && <p className="input-hint">Review the document and its applicable addenda before approving.</p>}
      <details className="review-details"><summary>Technical details</summary><p className="input-hint">Candidate: {candidate.id}<br />Candidate SHA-256: {view!.candidate_hash}<br />Snapshot SHA-256: {candidate.snapshot.sha256}</p><pre className="action-payload">{JSON.stringify({ evidence: record, identity: candidate.identities, conflicts: candidate.conflicts, exclusions: candidate.exclusions }, null, 2)}</pre>{view!.decision === "approve" && <><p>Retiring uncertain evidence removes it from supported use and can return affected answers to review.</p><button className="secondary" disabled={busy || !reviewed} onClick={() => void operate("retire")}>Retire evidence</button></>}</details>
      <button className="secondary" disabled={busy} onClick={() => void select(candidate.id)}>Reload source</button>
    </> : <p>Select a source to inspect its content, dates, and conditions.</p>}</div></div>
    <section className="review-panel review-saved"><h3>Prepare and activate the library</h3><p>After approving your sources, prepare a version and check its coverage. Preparation alone does not activate it.</p><div className="button-row"><button className="button" disabled={busy || builds.loading || Boolean(builds.error)} onClick={() => void operate("build")}>Prepare library version</button><button className="secondary" disabled={busy} onClick={() => void builds.refresh()}>Reload library versions</button></div>
      {!builds.data.builds.length && <p className="input-hint">No library versions are listed yet. Prepare one from reviewed content.</p>}
      {builds.data.builds.map(value => <article className="review-saved" key={value.id}><h3>{value.active ? "Active library version" : "Prepared library version"}</h3><p>{Object.entries(value.receipt.counts_by_role).map(([role, count]) => (roleNames[role] || role) + ": " + count).join(" · ")}</p><details className="review-details"><summary>Coverage and exclusions</summary><pre className="action-payload">{JSON.stringify({ schemes: value.receipt.scheme_coverage, support: value.receipt.support_coverage, excluded: value.receipt.excluded_or_pending }, null, 2)}</pre></details><label className="check-label"><input type="checkbox" disabled={busy || value.active} checked={reviewedBuild === value.build_hash} onChange={event => setReviewedBuild(event.target.checked ? value.build_hash : "")} />I reviewed this library version’s coverage and exclusions.</label><button className="secondary" disabled={busy || value.active || Boolean(builds.error) || reviewedBuild !== value.build_hash} onClick={() => void operate("activate", value)}>{value.active ? "Active in library" : "Activate this library version"}</button><p className="input-hint">{value.active ? "Supported answers use this version." : "Check the coverage before activating this exact version."}</p><details className="review-details"><summary>Technical details</summary><p className="input-hint">Version: {value.id}<br />Build hash: {value.build_hash}</p></details></article>)}
    </section>
  </section>;
}
