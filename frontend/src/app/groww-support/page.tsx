"use client";
import { Alert, PageIntro } from "@/components/ui";
import { useData, type Resources } from "@/lib/api";
export default function Support() {
  const {data,error}=useData<Resources|null>("resources",null);
  return <div className="page-shell"><PageIntro title="Official Groww support" text="Use Groww’s own help resources for account-specific assistance. These links open outside InvestorPulse."/><Alert text={error}/>{data && <><div className="support-grid"><article className="support-card"><h2>Groww Help</h2><p>Find official guidance for your account, payments, investments and other procedures.</p><a className="text-link" href={data.help_url} target="_blank" rel="noopener noreferrer">Open Groww Help ↗</a></article><article className="support-card"><h2>Contact options</h2><p>Use the official contact page for current support channels.</p><a className="text-link" href={data.contact_url} target="_blank" rel="noopener noreferrer">Open official contact page ↗</a><p><a href={"mailto:"+data.email}>{data.email}</a></p><p className="input-hint">Email opens your own mail app. InvestorPulse does not create an email ticket.</p></article></div><p className="input-hint">Source checked {data.checked_at}. For current phone options, use the official contact page.</p></>}</div>;
}
