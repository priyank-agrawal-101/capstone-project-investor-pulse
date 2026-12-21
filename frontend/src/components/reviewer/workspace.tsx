"use client";
import { useData, type Dashboard } from "@/lib/api";
import { Alert } from "@/components/ui";
import { ActionReview } from "@/components/action-review";
import { ScheduleTools } from "@/components/staged-imports";
import { WeeklyReview } from "./weekly";
import { QuestionReview } from "./questions";
import { LibraryReview } from "./library";
import { useReviewerLocation, type View, type Navigate } from "./shared";

const tasks = [
  { view: "weekly", title: "Weekly reports", description: "Review feedback, create a draft, and publish the checked report.", action: "Review weekly feedback" },
  { view: "questions", title: "Questions", description: "Resolve answers that need a closer review, or revise an existing answer.", action: "Review questions" },
  { view: "library", title: "Sources & answers", description: "Check official sources and make reviewed content available to answers.", action: "Review sources and answers" },
  { view: "google", title: "Google previews", description: "Preview a document update or email draft from a published report.", action: "Open Google previews" },
] as const;
const tabs: { view: View; title: string }[] = [{ view: "home", title: "Start here" }, ...tasks];

function StartHere({ data, navigate }: { data: Dashboard; navigate: Navigate }) {
  const pending = data.pulses.find(pulse => pulse.status === "draft");
  const questions = data.questions.filter(question => question.status === "needs_review").length;
  return <><h2>What would you like to review?</h2><p className="review-description">Choose a task below. Feedback, answers, sources, and Google actions each have their own review.</p>
    {pending && <div className="review-next"><div><strong>A recent report is waiting for review</strong><p>Week of {pending.week}. Read the draft and evidence before publishing.</p></div><button className="button" onClick={() => navigate({ view: "weekly", week: pending.week, pulse: pending.id, step: "publish" })}>Continue report review</button></div>}
    <div className="review-task-grid">{tasks.map(task => <section className="review-task" key={task.view}><h3>{task.title}</h3><p>{task.description}</p>{task.view === "questions" && <p className="input-hint">{questions} recent {questions === 1 ? "question needs" : "questions need"} review.</p>}<button className="secondary" onClick={() => navigate({ view: task.view })}>{task.action}</button></section>)}</div>
    <p className="input-hint">New drafts stay private until you publish them. Google previews do not update a document or create an email draft.</p>
  </>;
}

export function ReviewerWorkspace({ logout }: { logout: () => Promise<void> }) {
  const dashboard = useData<Dashboard | null>("internal/dashboard", null);
  const { location, navigate } = useReviewerLocation();
  const active = location.view;
  return <><div className="section-head"><span className="status-pill">Private reviewer workspace</span><div className="review-toolbar"><button className="secondary" aria-pressed={active === "advanced"} onClick={() => navigate({ view: "advanced" })}>Advanced tools</button><button className="secondary" onClick={() => void logout()}>Log out</button></div></div>
    <div className="review-tabs" role="tablist" aria-label="Reviewer tasks">{tabs.map((tab, index) => <button key={tab.view} id={"review-tab-" + tab.view} className="tab-button" role="tab" aria-selected={active === tab.view} aria-controls="review-task-panel" tabIndex={active === tab.view || active === "advanced" && index === 0 ? 0 : -1} onClick={() => navigate({ view: tab.view })} onKeyDown={event => {
      const next = event.key === "ArrowRight" ? (index + 1) % tabs.length : event.key === "ArrowLeft" ? (index + tabs.length - 1) % tabs.length : event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1 : -1;
      if (next < 0) return; event.preventDefault(); navigate({ view: tabs[next].view }); event.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>('[role="tab"]')[next]?.focus();
    }}>{tab.title}</button>)}</div>
    <Alert text={dashboard.error} />
    {!dashboard.data ? <><p role="status">{dashboard.error ? "The workspace could not be loaded." : "Reading your workspace…"}</p>{dashboard.error && <button className="secondary" onClick={() => void dashboard.refresh()}>Retry workspace</button>}</> :
      <div id="review-task-panel" role={active === "advanced" ? "region" : "tabpanel"} aria-label={active === "advanced" ? "Advanced tools" : undefined} aria-labelledby={active === "advanced" ? undefined : "review-tab-" + active} tabIndex={0}>
        {active === "home" && <StartHere data={dashboard.data} navigate={navigate} />}
        {active === "weekly" && <WeeklyReview data={dashboard.data} refresh={dashboard.refresh} location={location} navigate={navigate} />}
        {active === "questions" && <QuestionReview data={dashboard.data} refresh={dashboard.refresh} openLibrary={() => navigate({ view: "library" })} />}
        {active === "library" && <LibraryReview data={dashboard.data} refresh={dashboard.refresh} />}
        {active === "google" && <ActionReview pulses={dashboard.data.pulses} initialPulseId={location.pulse} />}
        {active === "advanced" && <><h2>Advanced tools</h2><p className="review-description">Manage scheduled source updates. Review any fetched feedback in Weekly reports before using it.</p><ScheduleTools refresh={dashboard.refresh} /><button className="secondary" onClick={() => navigate({ view: "weekly" })}>Review weekly feedback</button></>}
      </div>}
  </>;
}
