"use client";
import { useEffect, useState } from "react";
import { SourceNote } from "@/components/ui";
import type { Knowledge } from "@/lib/api";

const ROTATE_MS = 8000;

export function InsightSlider({ items }: { items: Knowledge[] }) {
  const count = items.length;
  const [index, setIndex] = useState(0);
  const [userPaused, setUserPaused] = useState(false);
  const [engaged, setEngaged] = useState(false);
  const [tabHidden, setTabHidden] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(true);

  useEffect(() => {
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const sync = () => setReducedMotion(query.matches);
    const visibility = () => setTabHidden(document.hidden);
    sync(); visibility();
    query.addEventListener("change", sync);
    document.addEventListener("visibilitychange", visibility);
    return () => { query.removeEventListener("change", sync); document.removeEventListener("visibilitychange", visibility); };
  }, []);

  const playing = count > 1 && !userPaused && !engaged && !tabHidden && !reducedMotion;
  useEffect(() => {
    if (!playing) return;
    const timer = setTimeout(() => setIndex(current => (current + 1) % count), ROTATE_MS);
    return () => clearTimeout(timer);
  }, [playing, index, count]);

  if (!count) return null;
  const current = items[index % count];
  const myth = current.facts?.label === "myth";
  const go = (next: number) => setIndex((next + count) % count);

  return <div className="insight-slider" role="region" aria-roledescription="carousel" aria-label="Myths and facts"
    onMouseEnter={() => setEngaged(true)} onMouseLeave={() => setEngaged(false)}
    onFocus={() => setEngaged(true)} onBlur={event => { if (!event.currentTarget.contains(event.relatedTarget)) setEngaged(false); }}>
    <article key={current.id} className="insight-card" role="group" aria-roledescription="slide" aria-label={(index % count + 1) + " of " + count} aria-live={playing ? "off" : "polite"}>
      <span className="small-label">{myth ? "Myth" : "Did you know?"}</span>
      <h3>{current.title}</h3>
      <p>{myth && <strong>Fact: </strong>}{current.text}</p>
      <SourceNote source={current.source} />
    </article>
    {count > 1 && <div className="insight-controls">
      <button type="button" className="insight-step" aria-label="Previous card" onClick={() => go(index - 1)}><span aria-hidden="true">‹</span></button>
      <div className="insight-dots">{items.map((item, position) => <button key={item.id} type="button" aria-label={"Show card " + (position + 1) + " of " + count}
        aria-current={position === index % count ? "true" : undefined} onClick={() => go(position)} />)}</div>
      <button type="button" className="insight-step" aria-label="Next card" onClick={() => go(index + 1)}><span aria-hidden="true">›</span></button>
      {!reducedMotion && <button type="button" className="insight-pause" aria-pressed={userPaused} onClick={() => setUserPaused(value => !value)}>{userPaused ? "Play" : "Pause"}</button>}
    </div>}
  </div>;
}
