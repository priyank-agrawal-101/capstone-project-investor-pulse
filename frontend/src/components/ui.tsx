"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { api, type Knowledge, type Question, type Source } from "@/lib/api";

export function Header() {
  const path = usePathname();
  const links = [["/chat", "Ask"], ["/learn", "Learn"], ["/pulse", "Weekly Pulse"], ["/groww-support", "Official help"], ["/reviewer", "Reviewer Mode"]];
  return <header className="site-header"><div className="nav-shell"><Link href="/" className="brand" aria-label="InvestorPulse home"><span className="brand-mark" aria-hidden="true">i</span>InvestorPulse</Link><nav aria-label="Main navigation">{links.map(([href, title]) => <Link key={href} href={href} aria-current={path === href ? "page" : undefined}>{title}</Link>)}</nav></div></header>;
}
export function Footer() {
  return <footer className="site-footer"><div><strong>Your questions, answered and sourced.</strong><p>Independent capstone project using official public sources.</p></div><div className="footer-links"><Link href="/about">About the app</Link><Link href="/groww-support">Official Groww help</Link><Link href="/reviewer">Reviewer Mode</Link></div></footer>;
}
export function Alert({ text }: { text: string }) { return text ? <p className="alert" role="status">{text}</p> : null; }
export function SourceNote({ source }: { source: Source }) {
  return <div className="source-note"><a href={source.url} target="_blank" rel="noopener noreferrer">Official source ↗</a><span>{source.date_basis === "snapshot" ? "Snapshot date" : source.date_basis === "document" ? "Document date" : "As of"} {source.date} · Checked {source.checked_at.slice(0, 10)}</span></div>;
}
export function Composer({ initial = "", fundId, hero = false, navQuestion }: { initial?: string; fundId?: string; hero?: boolean; navQuestion?: string }) {
  const router = useRouter();
  const [text, setText] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const input = useRef<HTMLTextAreaElement>(null);
  const attempt = useRef({ fingerprint: "", key: "" });
  const submitting = useRef(false);
  const examples = [{ label: "What does exit load mean?", text: "What does exit load mean?" },
    navQuestion ? { label: "Latest reviewed NAV", text: navQuestion } : { label: "How does UPI AutoPay work?", text: "How does UPI AutoPay work?" }];
  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (submitting.current || !text.trim()) return;
    const fingerprint = text + ":" + (fundId || "");
    if (attempt.current.fingerprint !== fingerprint) attempt.current = { fingerprint, key: crypto.randomUUID() };
    submitting.current=true; setBusy(true); setError("");
    try {
      const q = await api<Question>("questions", "POST", { text, fund_id: fundId || null, key: attempt.current.key });
      router.push("/chat/" + q.id);
    } catch (error) { setError(error instanceof Error ? error.message : "Try again."); submitting.current=false; setBusy(false); }
  }
  return <div className={hero ? "hero-composer" : "composer"}><form onSubmit={submit} aria-busy={busy}><label className={hero ? "sr-only" : "composer-label"} htmlFor={hero ? "hero-question" : "question"}>Your question</label><textarea ref={input} id={hero ? "hero-question" : "question"} aria-describedby={hero ? "hero-question-hint" : "question-hint"} rows={hero ? 2 : 3} maxLength={1500} placeholder="e.g. What does exit load mean?" value={text} onChange={event => setText(event.target.value)} onKeyDown={event => { if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); event.currentTarget.form?.requestSubmit(); } }} /><button type="submit" disabled={busy || !text.trim()}>{busy ? "Saving…" : "Ask"}<span aria-hidden="true">↗</span></button></form><div className="composer-examples" role="group" aria-label="Example questions"><span>Try asking</span>{examples.map(question => <button type="button" key={question.label} title={question.text} disabled={busy} onClick={() => { setText(question.text); setError(""); input.current?.focus(); }}>{question.label}</button>)}</div><Alert text={error} /><p className="input-hint" id={hero ? "hero-question-hint" : "question-hint"}>Leave out personal details and verification codes.</p></div>;
}
export function KnowledgeCard({ item }: { item: Knowledge }) {
  const [open, setOpen] = useState(false);
  if (item.kind === "video") return <article className="knowledge-row"><span className="small-label">Official learning video</span><h3>{item.title}</h3><a href={item.source.url} target="_blank" rel="noopener noreferrer">Watch on YouTube ↗</a></article>;
  return <article className="knowledge-row"><button className="disclosure" onClick={() => setOpen(!open)} aria-expanded={open}><span><span className="small-label">{item.kind === "fund" ? "Reviewed fund snapshot" : item.topic.replaceAll("-", " ")}</span><h3>{item.title}</h3></span><span aria-hidden="true">{open ? "−" : "+"}</span></button>{open && <div className="knowledge-body">{item.kind === "fund" ? <dl className="facts">{[["nav","Net asset value (NAV)"],["ber","Base expense ratio (BER)"],["ter","Total expense ratio (TER)"]].map(([name,label]) => <div key={name}><dt>{label}</dt><dd>{item.facts?.[name] ? <>{name === "nav" ? "INR " : ""}{item.facts[name]}{name !== "nav" ? "%" : ""}</> : "Not available"}</dd>{item.field_sources?.[name] && <SourceNote source={item.field_sources[name]}/>}</div>)}</dl> : <p className="preserve">{item.text}</p>}{item.kind!=="fund" && <SourceNote source={item.source} />}<Link className="text-link" href={item.kind === "fund" ? "/chat?fund=" + item.id : "/chat?entry=" + item.id}>Ask about this</Link></div>}</article>;
}
export function PageIntro({ title, text }: { title: string; text: string }) { return <div className="page-intro"><h1>{title}</h1><p>{text}</p></div>; }
