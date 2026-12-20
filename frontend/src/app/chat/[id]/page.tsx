import { Suspense } from "react";
import { Chat } from "@/components/chat";
export default async function Page({params}:{params:Promise<{id:string}>}) { const {id}=await params; return <Suspense fallback={<div className="page-shell">Reading your saved question…</div>}><Chat id={id}/></Suspense>; }
