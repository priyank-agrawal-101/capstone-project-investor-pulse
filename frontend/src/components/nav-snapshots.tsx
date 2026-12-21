"use client";
import Link from "next/link";
import { motion, useReducedMotion } from "motion/react";
import type { Knowledge, Source } from "@/lib/api";
import { SourceNote } from "@/components/ui";

export type NavSnapshot={id:string;title:string;value:string;source:Source};
function eligibleNavSnapshots(items:Knowledge[]):NavSnapshot[] {
 return items.flatMap(item=>{
  const value=item.facts?.nav;const source=item.field_sources?.nav;
  if(item.kind!=="fund" || !value || !/^\d+(?:\.\d+)?$/.test(value) || !Number.isFinite(Number(value)) || Number(value)<=0 || !source || source.unit!=="INR" || source.date_basis!=="effective" || !/^\d{4}-\d{2}-\d{2}$/.test(source.date))return [];
  return [{id:item.id,title:item.title,value,source}];
 }).sort((a,b)=>b.source.date.localeCompare(a.source.date)||a.title.localeCompare(b.title));
}

export function latestNavSnapshot(items:Knowledge[]):NavSnapshot|undefined {
 return eligibleNavSnapshots(items)[0];
}

export function selectNavSnapshots(items:Knowledge[]):NavSnapshot[] {
 const eligible=eligibleNavSnapshots(items);
 // A neutral sample across the reviewed houses, never sorted by price or performance.
 const selected=[eligible.find(item=>/^Groww\b/i.test(item.title)),eligible.find(item=>/^HDFC\b/i.test(item.title))].filter((item):item is NavSnapshot=>Boolean(item));
 for(const item of eligible)if(selected.length<2 && !selected.some(other=>other.id===item.id))selected.push(item);
 return selected;
}

export function NavSnapshots({items,loading}:{items:NavSnapshot[];loading:boolean}) {
 const reduceMotion=useReducedMotion();
 if(!items.length && !loading)return null;
 return <aside className="nav-snapshots" aria-label="Reviewed NAV snapshots"><div className="nav-snapshot-intro"><span className="nav-data-label"><span aria-hidden="true"/>From the reviewed library</span><h2>Fund facts, in focus.</h2><p>Example NAV snapshots with their official dates.</p></div>
  {!items.length ? <div className="nav-snapshot-loading" role="status">Reading reviewed snapshots…</div> : items.map(item=><motion.article className="nav-snapshot-card" key={item.id} initial={reduceMotion!==false?false:{y:6}} animate={{y:0}} transition={{duration:reduceMotion?0:0.2}}><div className="nav-card-heading"><h3>{item.title}</h3><span className="nav-unit">NAV / unit</span></div><p className="nav-value"><span>₹</span>{item.value}</p><SourceNote source={item.source}/></motion.article>)}
  <div className="nav-snapshot-footer"><span>Dated snapshots · Not a live price feed</span>{items.length>0 && <Link href="/learn">Explore fund facts ↗</Link>}</div>
 </aside>;
}
