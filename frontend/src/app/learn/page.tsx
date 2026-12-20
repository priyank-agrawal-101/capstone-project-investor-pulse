"use client";
import { useState } from "react";
import Link from "next/link";
import { Alert, KnowledgeCard, PageIntro } from "@/components/ui";
import { useData, type Knowledge } from "@/lib/api";
export default function Learn() {
  const {data,error,loading}=useData<Knowledge[]>("knowledge",[]);
  const [query,setQuery]=useState("");const [kind,setKind]=useState("all");
  const items=data.filter(item=>item.kind!=="insight" && (kind==="all" || item.kind===kind) && (item.title+" "+item.topic).toLowerCase().includes(query.toLowerCase()));
  return <div className="page-shell narrow"><PageIntro title="A little clarity goes a long way." text="Browse reviewed explanations, dated fund facts and optional official learning resources."/><div className="filter-bar"><input aria-label="Filter knowledge" placeholder="Find a question or topic" value={query} onChange={event=>setQuery(event.target.value)}/><select aria-label="Content type" value={kind} onChange={event=>setKind(event.target.value)}><option value="all">All knowledge</option><option value="faq">FAQs</option><option value="fund">Fund facts</option><option value="video">Videos</option></select></div><Alert text={error}/>{items.map(item=><KnowledgeCard key={item.id} item={item}/>)}{!items.length && <div className="empty"><h3>{loading ? "Reading the library…" : data.length ? "No matching entry yet" : "The reviewed library is being prepared"}</h3><p>Entries appear after source review. You can still ask a question and track its outcome.</p><Link className="text-link" href="/chat">Ask a question</Link></div>}</div>;
}
