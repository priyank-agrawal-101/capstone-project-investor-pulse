"use client";
import { useRef, useState } from "react";
import { CorpusReview } from "@/components/corpus-review";
import { ExplainerReview } from "@/components/explainer-review";
import { Alert, SourceNote } from "@/components/ui";
import { api, type Dashboard } from "@/lib/api";
import type { components } from "@/contracts/api";
import { failure } from "./shared";
type Entry = components["schemas"]["KnowledgeReview"];

export function LibraryReview({ data, refresh }: { data: Dashboard; refresh: () => Promise<void> }) {
  const [task, setTask] = useState("sources");
  const choices = [{ id: "sources", label: "Review official sources", text: "Check source evidence, prepare a library version, then activate it." }, { id: "entries", label: "Review library entries", text: "Check captured fund facts and learning entries before admitting them." }, { id: "answers", label: "Review reusable answers", text: "Check an explanation and the exact excerpt used for later answers." }];
  return <><h2>Sources & answers</h2><p className="review-description">Choose the content you want to review. Source approval and answer activation are separate decisions.</p>
    <div className="review-task-choices" role="group" aria-label="Library tasks">{choices.map(choice => <button className="review-item" key={choice.id} aria-pressed={task === choice.id} onClick={() => setTask(choice.id)}><strong>{choice.label}</strong><span className="small-label">{choice.text}</span></button>)}</div>
    {task === "sources" && <CorpusReview refresh={refresh} />}{task === "entries" && <EntryReview data={data} refresh={refresh} />}{task === "answers" && <ExplainerReview />}
  </>;
}

function EntryReview({ data, refresh }: { data: Dashboard; refresh: () => Promise<void> }) {
  const [view, setView] = useState<Entry | null>(null), [query, setQuery] = useState("");
  const [reviewed, setReviewed] = useState(false), [busy, setBusy] = useState(false), [loading, setLoading] = useState(false), [error, setError] = useState("");
  const sequence = useRef(0), working = useRef(false);
  async function select(id: string) {
    const token = ++sequence.current; setView(null); setReviewed(false); setLoading(true); setError("");
    try { const value = await api<Entry>("internal/knowledge/" + id); if (token === sequence.current) setView(value); }
    catch (error) { if (token === sequence.current) setError(failure(error)); }
    finally { if (token === sequence.current) setLoading(false); }
  }
  async function admit() {
    if (!view || !reviewed || working.current) return;
    working.current = true; setBusy(true);
    try { await api("internal/knowledge/" + view.entry.id + "/admission", "POST", { source_hash: view.source_hash, reviewed }); await refresh(); await select(view.entry.id); }
    catch (error) { setReviewed(false); setError(failure(error) + " Reload the entry and review it again."); }
    finally { working.current = false; setBusy(false); }
  }
  const items = data.knowledge.filter(item => item.title.toLowerCase().includes(query.toLowerCase()));
  return <><h3>Review library entries</h3><div className="filter-bar"><input aria-label="Find source entry" placeholder="Find a fund or learning entry" value={query} onChange={event => setQuery(event.target.value)} /></div>
    <div className="review-layout"><aside>{items.map(item => <button className="review-item" disabled={busy} aria-pressed={view?.entry.id === item.id} key={item.id} onClick={() => void select(item.id)}>{item.title}<span className="small-label">{item.active ? "Admitted" : "Needs source review"}</span></button>)}{!items.length && <p className="empty">No matching entries. Try another search.</p>}</aside>
      <section className="review-panel" aria-busy={busy || loading}>{loading ? <p>Loading the saved entry…</p> : view ? <><h3>{view.entry.title}</h3><p className="preserve">{view.entry.text}</p>{Object.entries(view.entry.facts || {}).map(([key, value]) => <p key={key}><strong>{key.toUpperCase()}:</strong> {value}</p>)}<SourceNote source={view.entry.source} />
        {Object.values(view.entry.field_sources || {}).filter((source, index, all) => all.findIndex(other => other.id === source.id) === index).map(source => <div key={source.id}><p>{source.text}</p><SourceNote source={source} /></div>)}
        <label className="check-label"><input type="checkbox" checked={reviewed} disabled={busy || view.entry.active} onChange={event => setReviewed(event.target.checked)} /><span>I reviewed the official source, dates, conditions and reuse scope.</span></label>
        <button className="button" disabled={busy || !reviewed || view.entry.active} onClick={() => void admit()}>{view.entry.active ? "Entry admitted" : "Approve library entry"}</button>
        <p className="input-hint">{view.entry.active ? "This entry has been admitted for its supported use." : "Read the captured evidence and confirm your review before approving."}</p>
        <button className="secondary" disabled={busy} onClick={() => void select(view.entry.id)}>Reload entry</button>
      </> : <p>Select an entry to inspect its official evidence.</p>}<Alert text={error} /></section>
    </div>
  </>;
}
