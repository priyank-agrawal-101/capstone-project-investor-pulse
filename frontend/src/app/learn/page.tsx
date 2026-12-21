"use client";
import { useState } from "react";
import Link from "next/link";
import type { components } from "@/contracts/api";
import { Alert, KnowledgeCard, PageIntro, SourceNote } from "@/components/ui";
import { useData, type Knowledge } from "@/lib/api";
export default function Learn() {
  const {data,error,loading}=useData<Knowledge[]>("knowledge",[]);
  const explainers=useData<components["schemas"]["PublicExplainer"][]>("explainers",[]);
  const [query,setQuery]=useState("");const [kind,setKind]=useState("all");
  const hasVideos=data.some(item=>item.kind==="video");
  const search=query.trim().toLowerCase();
  const items=data.filter(item=>item.kind!=="insight" && (kind==="all" || item.kind===kind) && (item.title+" "+item.topic).toLowerCase().includes(search));
  const reviewed=explainers.data.filter(item=>(kind==="all" || kind==="faq") && item.title.toLowerCase().includes(search));
  return <div className="page-shell narrow"><PageIntro title="Learn at your own pace" text="Find a clear explanation or check a fund’s dated facts."/>
    <label className="search-label">Search the library<input aria-label="Filter knowledge" placeholder="Search a question, topic or fund" value={query} onChange={event=>setQuery(event.target.value)}/></label>
    <div className="library-filters" role="group" aria-label="Content type">{[["all","All"],["faq","Explanations"],["fund","Fund facts"],["video","Videos"]].filter(([value])=>value!=="video" || hasVideos).map(([value,label])=><button className="secondary" aria-pressed={kind===value} key={value} onClick={()=>setKind(value)}>{label}</button>)}</div>
    <Alert text={error || explainers.error}/>
    {reviewed.map(item=><details className="reviewed-explanation" key={item.id}><summary><span className="small-label">Reviewed explanation</span><h2>{item.title}</h2></summary><ul>{item.bullets.map((text,index)=><li key={index}>{text}</li>)}</ul>{item.sources.filter((source,index,all)=>all.findIndex(other=>other.url===source.url)===index).map(source=><SourceNote key={source.id} source={source}/>)}</details>)}
    {items.length > 0 && <section><h2 className="library-section-title">{kind==="fund" ? "Fund facts" : kind==="video" ? "Videos" : "More topics"}</h2>{items.map(item=><KnowledgeCard key={item.id} item={item}/>)}</section>}
    {!items.length && !reviewed.length && <div className="empty"><h2>{loading || explainers.loading ? "Reading the library…" : query || kind!=="all" ? "No matching topics" : "The library is being prepared"}</h2><p>{query || kind!=="all" ? "Try another search or ask in your own words." : "Reviewed explanations will appear here. You can still ask a question."}</p><Link className="text-link" href="/chat">Ask a question ↗</Link></div>}
    <p className="library-help">Can’t find what you need? <Link href="/chat">Ask a question ↗</Link></p>
  </div>;
}
