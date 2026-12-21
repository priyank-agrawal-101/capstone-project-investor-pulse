"use client";
import { useCallback } from "react";
import { useRouter, useSearchParams } from "next/navigation";

export const views = ["home", "weekly", "questions", "library", "google", "advanced"] as const;
export type View = typeof views[number];
export type Step = "feedback" | "draft" | "publish";
export type Location = { view: View; week?: string; step?: Step; run?: string; pulse?: string };
export type Navigate = (location: Location, replace?: boolean) => void;
export const failure = (error: unknown) => error instanceof Error ? error.message : "This action is unavailable. Try refreshing the saved item.";
export const statusLabel = (value: string) => ({ pending: "Needs review", approved: "Approved", rejected: "Rejected", draft: "Private draft", published: "Published", active: "Active in library", approve: "Approved source", exclude: "Excluded", prepared: "Preview ready", unknown: "Outcome needs checking", reconciliation_required: "Outcome needs checking", confirmed: "Confirmed" } as Record<string, string>)[value] || value.replaceAll("_", " ");

export function useReviewerLocation(): { location: Location; navigate: Navigate } {
  const params = useSearchParams();
  const router = useRouter();
  const view = params.get("view");
  const step = params.get("step");
  const week = params.get("week");
  const identifier = (name: string) => { const value = params.get(name); return value && /^[a-zA-Z0-9_-]{1,128}$/.test(value) ? value : undefined; };
  const location: Location = {
    view: views.includes(view as View) ? view as View : "home",
    step: step === "feedback" || step === "draft" || step === "publish" ? step : undefined,
    week: week && /^\d{4}-\d{2}-\d{2}$/.test(week) && !Number.isNaN(Date.parse(week)) && new Date(week).toISOString().slice(0, 10) === week ? week : undefined,
    run: identifier("run"), pulse: identifier("pulse"),
  };
  const navigate = useCallback<Navigate>((next, replace = false) => {
    const query = new URLSearchParams();
    for (const [key, value] of Object.entries(next)) if (value) query.set(key, value);
    const url = "/reviewer?" + query.toString();
    if (replace) router.replace(url, { scroll: false }); else router.push(url, { scroll: false });
  }, [router]);
  return { location, navigate };
}

export function ReviewSteps({ labels, current }: { labels: string[]; current: number }) {
  return <ol className="review-steps" aria-label="Review progress">{labels.map((label, index) => <li key={label} aria-current={current === index ? "step" : undefined}><span aria-hidden="true">{index + 1}</span>{label}</li>)}</ol>;
}
