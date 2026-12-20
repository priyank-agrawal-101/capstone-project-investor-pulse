"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Alert, Composer, KnowledgeCard, SourceNote } from "@/components/ui";
import { api, featured, useData, type Knowledge, type Question } from "@/lib/api";

export function Chat({ id }: { id?: string }) {
  const params = useSearchParams();
  const history = useData<Question[]>("questions", []);
  const knowledge = useData<Knowledge[]>("knowledge", []);
  const [question, setQuestion] = useState<Question | null>(null);
  const [error, setError] = useState("");
  const [fund, setFund] = useState(params.get("fund") || "");
  const [mobilePanel, setMobilePanel] = useState("chat");
  const topic = params.get("topic");
  const entry = knowledge.data.find(item => item.id === params.get("entry"));
  const initial = entry?.title || (topic !== null ? featured[Number(topic)] || "" : "");
  useEffect(() => {
    if (!id) return;
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    async function load() {
      try {
        const value = await api<Question>("questions/" + id);
        if (!active) return;
        setQuestion(value); setError("");
        if (value.fund_id) setFund(value.fund_id);
        if (value.status === "queued") timer = setTimeout(load, 600);
      } catch(error) { if(active) setError(error instanceof Error ? error.message : "Unable to read the question."); }
    }
    void load();
    return () => { active = false; clearTimeout(timer); };
  }, [id]);
  async function human() {
    if (!question) return;
    try { setQuestion(await api<Question>("questions/"+question.id+"/handoff","POST",{})); }
    catch(error) { setError(error instanceof Error ? error.message : "Request unavailable."); }
  }
  async function clarify() {
    if (!question || !fund) return;
    try {
      const result = await api<Question>("questions/"+question.id+"/clarifications","POST",{fund_id:fund,version:question.version});
      setQuestion(result);
      const read = async () => {
        const value=await api<Question>("questions/"+question.id);
        setQuestion(value);
        if(value.status==="queued") setTimeout(()=>void read().catch(()=>setError("Reload to check the saved question.")),500);
      };
      await read();
    } catch(error) { setError(error instanceof Error ? error.message : "Clarification unavailable."); }
  }
  const funds = knowledge.data.filter(item=>item.kind==="fund");
  const terms=(question?.text || "").toLowerCase().split(/\W+/).filter(word=>word.length>2 && !["what","the","how","for","this","does","are","can"].includes(word));
  const related = knowledge.data.filter(item=>item.kind==="faq").map(item=>({item,score:terms.filter(word=>(item.title+" "+item.topic).toLowerCase().includes(word)).length})).filter(row=>!question || row.score>0).sort((a,b)=>b.score-a.score).slice(0,2).map(row=>row.item);
  return <div className="page-shell"><div className="section-head"><h1 style={{fontSize:34}}>Ask & Learn</h1><Link href="/learn">Knowledge library</Link></div><div className="mobile-tabs"><button onClick={()=>setMobilePanel("chat")} className="secondary">Chat</button><button onClick={()=>setMobilePanel("knowledge")} className="secondary">Knowledge</button></div><div className="chat-grid"><aside className="history"><h3>Your recent questions</h3><Link className="history-link" href="/chat">+ New question</Link>{history.data.map(item=><Link className="history-link" key={item.id} href={"/chat/"+item.id}>{item.text}</Link>)}</aside><section className={"chat-main mobile-"+mobilePanel} data-mobile-visible={mobilePanel==="chat"}><Alert text={error}/>{question ? <><div className="question-bubble">{question.text}</div>{question.reply && <article className="answer"><span className="small-label">{question.reply.method==="human" ? "Reviewed by support" : "Answered from our sources"}</span><p>{question.reply.text}</p><SourceNote source={question.reply.source}/></article>}{question.status==="queued" && <p className="empty" role="status">Checking our sources… Your question is saved.</p>}<Alert text={question.notice || ""}/>{question.status==="clarification_required" && <div><label className="fund-label">Choose the fund<select value={fund} onChange={event=>setFund(event.target.value)}><option value="">Select a reviewed fund</option>{funds.map(item=><option key={item.id} value={item.id}>{item.title}</option>)}</select></label><button className="button" disabled={!fund} onClick={()=>void clarify()}>Continue with this fund</button></div>}<div className="answer-actions"><button className="secondary" onClick={()=>void human()} disabled={Boolean(question.human_status)}>{question.human_status ? "Human help "+question.human_status : "Connect with Human"}</button><Link className="secondary" href="/groww-support">Official Groww help</Link></div>{question.human_status && <p className="input-hint">Your existing answer stays available. This is the app&apos;s reviewer queue.</p>}</> : <div className="empty"><h3>What would you like to understand?</h3><p>Ask a general question about a fund or a supported Groww procedure. You can browse existing explanations too.</p></div>}<div className="chat-composer"><label className="fund-label">Fund, if your question needs one<select value={fund} onChange={event=>setFund(event.target.value)}><option value="">No fund selected</option>{funds.map(item=><option key={item.id} value={item.id}>{item.title}</option>)}</select></label><Composer key={id || initial} initial={id ? "" : initial} fundId={fund}/></div></section><aside className={"chat-knowledge mobile-"+mobilePanel} data-mobile-visible={mobilePanel==="knowledge"}><h3>Helpful knowledge</h3>{related.length ? related.map(item=><KnowledgeCard key={item.id} item={item}/>) : <p className="input-hint">Reviewed explanations appear here when published to the library.</p>}{knowledge.data.filter(item=>item.kind==="video" && /sip|autopay|mandate/i.test(question?.text || "")).slice(0,1).map(item=><KnowledgeCard key={item.id} item={item}/>)}<Link className="text-link" href="/learn">Browse all topics</Link></aside></div></div>;
}
