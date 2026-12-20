"use client";
import { useState } from "react";
import Link from "next/link";
import { Alert, PageIntro } from "@/components/ui";
import { PulseReport } from "@/components/pulse-report";
import { useData, type PublicPulse } from "@/lib/api";
export default function PulsePage() {
  const {data,error,loading}=useData<PublicPulse[]>("pulses",[]);
  const [selected,setSelected]=useState("");
  const current=data.find(item=>item.id===selected) || data[0];
  return <div className="page-shell"><PageIntro title="From questions to better experiences." text="Explore published app-feedback themes and recurring support questions. Every report is reviewed before it appears here."/><Alert text={error}/>{current ? <div className="pulse-list"><aside><h3>Published weeks</h3>{data.map(item=><button className="review-item" key={item.id} aria-pressed={current.id===item.id} onClick={()=>setSelected(item.id)}>{item.week}<span className="small-label">{item.total} reviewed submissions</span></button>)}</aside><PulseReport pulse={current}/></div> : <div className="empty"><h3>{loading ? "Reading published reports…" : "The first pulse is still ahead"}</h3><p>Published reports will appear after feedback is reviewed and the exact public version is approved.</p><Link className="text-link" href="/learn">Explore reviewed knowledge</Link></div>}</div>;
}
