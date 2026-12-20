import { Suspense } from "react";
import { Chat } from "@/components/chat";
export default function Page() { return <Suspense fallback={<div className="page-shell">Opening your workspace…</div>}><Chat /></Suspense>; }
