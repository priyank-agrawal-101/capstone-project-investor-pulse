"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { motion, useReducedMotion } from "motion/react";
import { Alert, Composer, KnowledgeCard, SourceNote } from "@/components/ui";
import { ApiError, api, featured, useData, type Knowledge, type Question } from "@/lib/api";

export function Chat({ id }: { id?: string }) {
  const params = useSearchParams();
  const reduceMotion = useReducedMotion();
  const history = useData<Question[]>("questions", []);
  const knowledge = useData<Knowledge[]>("knowledge", []);
  const [question, setQuestion] = useState<Question | null>(null);
  const [error, setError] = useState("");
  const [readVersion, setReadVersion] = useState(0);
  const [fund, setFund] = useState("");
  const [clarifying, setClarifying] = useState(false);
  const topic = params.get("topic");
  const entry = knowledge.data.find(item => item.id === params.get("entry"));
  // Fund context is explicit only when arriving from a fund card, never inherited by a new question.
  const contextFund = !id ? knowledge.data.find(item => item.kind === "fund" && item.id === params.get("fund")) : undefined;
  const initial = params.get("question")?.slice(0,1500) || entry?.title || (topic !== null ? featured[Number(topic)] || "" : "");
  useEffect(() => {
    if (!id) { setQuestion(null); setError(""); return; }
    setQuestion(previous => previous?.id === id ? previous : null);
    setFund("");
    let failures = 0;
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    async function load() {
      try {
        const value = await api<Question>("questions/" + id);
        if (!active) return;
        failures = 0;
        setQuestion(value); setError("");
        if (value.status === "queued") timer = setTimeout(load, 600);
      } catch(error) {
        if (!active) return;
        setError(error instanceof Error ? error.message : "Unable to read the question.");
        if (!(error instanceof ApiError) || error.status >= 500) {
          if (++failures <= 3) timer = setTimeout(load, 1000);
        }
      }
    }
    void load();
    return () => { active = false; clearTimeout(timer); };
  }, [id, readVersion]);
  async function clarify() {
    if (!question || !fund || clarifying) return;
    setClarifying(true);
    try {
      const result = await api<Question>("questions/"+question.id+"/clarifications","POST",{fund_id:fund,version:question.version});
      setQuestion(result);
      setReadVersion(value => value + 1);
    } catch(error) { setError(error instanceof Error ? error.message : "Clarification unavailable."); }
    finally { setClarifying(false); }
  }
  const funds = knowledge.data.filter(item=>item.kind==="fund");
  const terms=(question?.text || "").toLowerCase().split(/\W+/).filter(word=>word.length>2 && !["what","the","how","for","this","does","are","can"].includes(word));
  const related = knowledge.data.filter(item=>item.kind==="faq").map(item=>({item,score:terms.filter(word=>(item.title+" "+item.topic).toLowerCase().includes(word)).length})).filter(row=>row.score>0).sort((a,b)=>b.score-a.score).slice(0,2).map(row=>row.item);
  const notice = (question?.notice || "").replace("You can request human help.", "Browse reviewed knowledge or official Groww help.").replace("or request human help.", "or browse official Groww help.");
  return <div className="page-shell ask-shell">
    <div className="ask-toolbar"><Link href="/chat">New question</Link>{history.data.length > 0 && <details className="recent-questions"><summary>Recent questions</summary><nav aria-label="Your recent questions">{history.data.slice(0,10).map(item=><Link key={item.id} href={"/chat/"+item.id} aria-current={item.id===id ? "page" : undefined}>{item.text}</Link>)}</nav></details>}</div>
    <header className="ask-intro"><h1>{id ? "Your question" : "Ask a question"}</h1>{!id && <p>Ask in your own words. We’ll help with the details.</p>}</header>
    <section className="conversation" aria-label="Question and answer">
      <Alert text={error}/>{id && error && <button className="secondary" onClick={()=>setReadVersion(value=>value+1)}>Refresh saved question</button>}
      {question ? <>
        <div className="question-bubble">{question.text}</div>
        {question.reply && <motion.article className="answer" initial={reduceMotion !== false ? false : {y:4}} animate={{y:0}} transition={{duration:reduceMotion ? 0 : 0.18}}><h2>Your answer</h2><p className="answer-label">{question.reply.method==="human" ? "Reviewed by support" : "Answered from our sources"}</p><p className="answer-text">{question.reply.text}</p><SourceNote source={question.reply.source}/></motion.article>}
        {question.status==="queued" && <p className="saved-status" role="status">Checking our sources… Your question is saved.</p>}
        <Alert text={notice}/>
        {question.status==="clarification_required" && <section className="clarification"><h2>Which fund do you mean?</h2><p>Choose the fund so we can answer your saved question accurately.</p><label className="fund-label">Choose the fund<select value={fund} onChange={event=>setFund(event.target.value)}><option value="">Select a fund</option>{funds.map(item=><option key={item.id} value={item.id}>{item.title}</option>)}</select></label><button className="button" disabled={!fund || clarifying} onClick={()=>void clarify()}>{clarifying ? "Saving selection…" : "Continue with this fund"}</button></section>}
        <div className="answer-actions"><Link href="/groww-support">Official Groww help ↗</Link></div>
      </> : id ? <p className="saved-status" role="status">{error ? "Your saved question could not be read. Refresh it to try again." : "Reading your saved question…"}</p> : null}
      <div className="chat-composer">{id && <h2>Ask another question</h2>}{contextFund && <div className="fund-context"><span>About {contextFund.title}</span><Link href="/chat">Remove</Link></div>}<Composer key={id || initial} initial={id ? "" : initial} fundId={contextFund?.id}/></div>
      {!id && <div className="ask-examples"><p>Try a question</p>{["What does exit load mean?", "How does UPI AutoPay work?", "What is the difference between BER and TER?"].map(text=><Link key={text} href={"/chat?question="+encodeURIComponent(text)}>{text}<span aria-hidden="true">↗</span></Link>)}</div>}
      {question && related.length > 0 && <details className="related-learning"><summary>More on this topic</summary>{related.map(item=><KnowledgeCard key={item.id} item={item}/>)}</details>}
      <p className="ask-library"><Link href="/learn">Explore the learning library ↗</Link></p>
    </section>
  </div>;
}
