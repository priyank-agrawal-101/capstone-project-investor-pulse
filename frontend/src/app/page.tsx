"use client";
import Link from "next/link";
import { Composer, KnowledgeCard } from "@/components/ui";
import { InsightSlider } from "@/components/insight-slider";
import { featured, useData, type Knowledge } from "@/lib/api";

export default function Home() {
  const knowledge = useData<Knowledge[]>("knowledge", []);
  const insights = knowledge.data.filter(item => item.kind === "insight");
  const library = knowledge.data.filter(item => item.kind !== "insight");
  return <><section className="hero"><h1>Your questions,<br />answered and sourced.</h1><p>Clear answers. Official sources. No jargon. Ask about mutual-fund facts and Groww support, and see where each answer comes from.</p><Composer hero /></section><div className="page-shell" style={{paddingTop:0}}><div className="trust-line"><span>Dated fund snapshots</span><span>Official sources</span><span>Human help when needed</span></div><div className="home-grid"><section><div className="section-head"><h2>Start with a question</h2><Link href="/learn">Browse FAQs</Link></div>{featured.map((question,index) => <Link className="question-link" key={question} href={"/chat?topic="+index}><span>{question}</span><span aria-hidden="true">↗</span></Link>)}</section>{insights.length > 0 && <section><div className="section-head"><h2>Did you know?</h2><Link href="/learn">Browse the library</Link></div><InsightSlider items={insights}/></section>}</div>{library.length > 0 && <section><div className="section-head"><h2>From the knowledge library</h2><Link href="/learn">View all</Link></div>{library.slice(0,3).map(item=><KnowledgeCard key={item.id} item={item}/>)}</section>}</div></>;
}
