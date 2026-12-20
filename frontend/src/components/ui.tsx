"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { api, featured, type Knowledge, type Question, type Source } from "@/lib/api";

export function Header() {
  const path = usePathname();
  const links = [["/chat", "Ask & Learn"], ["/learn", "FAQs"], ["/pulse", "Weekly Pulse"], ["/groww-support", "Groww Support"]];
  return <header className="site-header"><div className="nav-shell"><Link href="/" className="brand" aria-label="InvestorPulse home"><span className="brand-mark" aria-hidden="true">i</span>InvestorPulse</Link><nav aria-label="Main navigation">{links.map(([href, title]) => <Link key={href} href={href} aria-current={path === href ? "page" : undefined}>{title}</Link>)}</nav></div></header>;
}
export function Footer() {
  return <footer className="site-footer"><div><strong>Your questions, answered and sourced.</strong><p>Independent capstone project using official public sources.</p></div><div className="footer-links"><Link href="/about">About the app</Link><Link href="/groww-support">Official Groww help</Link><Link href="/reviewer">Reviewer Mode</Link></div></footer>;
}
export function Alert({ text }: { text: string }) { return text ? <p className="alert" role="status">{text}</p> : null; }
export function SourceNote({ source }: { source: Source }) {
  return <div className="source-note"><a href={source.url} target="_blank" rel="noopener noreferrer">Official source ↗</a><span>{source.date_basis === "snapshot" ? "Snapshot date" : "Source date"} {source.date} · Checked {source.checked_at.slice(0, 10)}</span></div>;
}
export function Composer({ initial = "", fundId, hero = false }: { initial?: string; fundId?: string; hero?: boolean }) {
  const router = useRouter();
  const [text, setText] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const attempt = useRef({ fingerprint: "", key: "" });
  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (busy || !text.trim()) return;
    const fingerprint = text + ":" + (fundId || "");
    if (attempt.current.fingerprint !== fingerprint) attempt.current = { fingerprint, key: crypto.randomUUID() };
    setBusy(true); setError("");
    try {
      const q = await api<Question>("questions", "POST", { text, fund_id: fundId || null, key: attempt.current.key });
      router.push("/chat/" + q.id);
    } catch (error) { setError(error instanceof Error ? error.message : "Try again."); setBusy(false); }
  }
  return <div className={hero ? "hero-composer" : "composer"}><form onSubmit={submit}><label className="sr-only" htmlFor={hero ? "hero-question" : "question"}>Your question</label><textarea id={hero ? "hero-question" : "question"} rows={hero ? 2 : 3} maxLength={1500} placeholder="Ask about funds, SIPs, KYC or exit loads…" value={text} onChange={event => setText(event.target.value)} onKeyDown={event => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); event.currentTarget.form?.requestSubmit(); } }} /><button type="submit" disabled={busy || !text.trim()}>{busy ? "Checking…" : "Ask"}<span aria-hidden="true">↗</span></button></form><Alert text={error} /><p className="input-hint">General questions only. Leave out personal details and verification codes.</p>{hero && <div className="starter-chips">{["Expense ratios", "Exit loads", "SIP dates", "KYC steps"].map((label, index) => <button key={label} onClick={() => { setText(featured[index]); document.getElementById("hero-question")?.focus(); }}>{label}</button>)}</div>}</div>;
}
export function KnowledgeCard({ item }: { item: Knowledge }) {
  const [open, setOpen] = useState(false);
  if (item.kind === "video") return <article className="knowledge-row"><span className="small-label">Official learning video</span><h3>{item.title}</h3><a href={item.source.url} target="_blank" rel="noopener noreferrer">Watch on YouTube ↗</a></article>;
  return <article className="knowledge-row"><button className="disclosure" onClick={() => setOpen(!open)} aria-expanded={open}><span><span className="small-label">{item.kind === "fund" ? "Reviewed fund snapshot" : item.topic.replaceAll("-", " ")}</span><h3>{item.title}</h3></span><span aria-hidden="true">{open ? "−" : "+"}</span></button>{open && <div className="knowledge-body">{item.kind === "fund" ? <dl className="facts">{Object.entries(item.facts || {}).filter(([name]) => ["nav", "ber", "ter"].includes(name)).map(([name, value]) => <div key={name}><dt>{name.toUpperCase()}</dt><dd>{name === "nav" ? "INR " : ""}{value}{name !== "nav" ? "%" : ""}</dd>{item.field_sources?.[name] && <SourceNote source={item.field_sources[name]}/>}</div>)}</dl> : <p className="preserve">{item.text}</p>}<SourceNote source={item.source} /><Link className="text-link" href={item.kind === "fund" ? "/chat?fund=" + item.id : "/chat?entry=" + item.id}>Ask about this</Link></div>}</article>;
}
export function PageIntro({ title, text }: { title: string; text: string }) { return <div className="page-intro"><h1>{title}</h1><p>{text}</p></div>; }
