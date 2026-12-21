"use client";
import Link from "next/link";
import { Composer } from "@/components/ui";
import { NavSnapshots, selectNavSnapshots, latestNavSnapshot } from "@/components/nav-snapshots";
import { InsightSlider } from "@/components/insight-slider";
import { featured, useData, type Knowledge } from "@/lib/api";

export default function Home() {
  const knowledge = useData<Knowledge[]>("knowledge", []);
  const insights = knowledge.data.filter(item => item.kind === "insight");
  const snapshots=selectNavSnapshots(knowledge.data);
  const latestNav=latestNavSnapshot(knowledge.data);
  const showSnapshots=knowledge.loading || snapshots.length>0;
  return <><section className={"hero hero-home"+(showSnapshots?" hero-with-snapshots":"")}><div className="hero-atmosphere" aria-hidden="true"/><div className="hero-question-focus"><span className="hero-eyebrow">A little clarity for your investing questions</span><h1>Your questions,<br />answered and sourced.</h1><p>Ask about mutual funds or Groww. Get a clear answer with official sources.</p><Composer hero navQuestion={latestNav ? `What is the NAV of ${latestNav.title}?` : undefined} /></div>{showSnapshots && <NavSnapshots items={snapshots} loading={knowledge.loading}/>}</section><div className="page-shell" style={{paddingTop:0}}><div className="trust-line"><span>Dated fund snapshots</span><span>Official sources</span><span>Saved questions</span></div><div className="home-grid"><section><div className="section-head"><h2>Start with a question</h2><Link href="/learn">Explore topics</Link></div>{featured.slice(0,3).map((question,index) => <Link className="question-link" key={question} href={"/chat?topic="+index}><span>{question}</span><span aria-hidden="true">↗</span></Link>)}</section>{insights.length > 0 && <section><div className="section-head"><h2>Did you know?</h2><Link href="/learn">Browse the library</Link></div><InsightSlider items={insights}/></section>}</div></div></>;
}
