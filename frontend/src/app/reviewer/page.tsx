"use client";
import { Suspense, useEffect, useState } from "react";
import { ReviewerWorkspace } from "@/components/reviewer/workspace";
import { Alert, PageIntro } from "@/components/ui";
import { api } from "@/lib/api";
import { failure } from "@/components/reviewer/shared";

export default function Reviewer() {
  const [logged, setLogged] = useState<boolean | null>(null);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { void api<{ reviewer: boolean }>("reviewer/session").then(value => setLogged(value.reviewer)).catch(() => setLogged(false)); }, []);
  async function login(event: React.FormEvent) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    try { await api("reviewer/session", "POST", { username, password }); setPassword(""); setLogged(true); setError(""); }
    catch (error) { setError(failure(error)); }
    finally { setBusy(false); }
  }
  async function logout() {
    try { await api("reviewer/session", "DELETE"); setLogged(false); setError(""); }
    catch (error) { setError(failure(error)); }
  }
  return <div className="page-shell reviewer-shell">
    <PageIntro title="Reviewer Mode" text="A guided workspace for reviewing feedback, answers, and weekly reports." />
    {logged === null ? <p role="status">Checking your session…</p> : logged ? <Suspense fallback={<p>Opening the workspace…</p>}><ReviewerWorkspace logout={logout} /></Suspense> :
      <form className="login-panel" onSubmit={login} aria-busy={busy}>
        <h2>Reviewer sign in</h2><p>Sign in with the shared project credentials. We’ll help you choose where to start.</p>
        <label>Username<input className="field" autoComplete="username" value={username} onChange={event => setUsername(event.target.value)} required /></label>
        <label>Password<input className="field" type="password" autoComplete="current-password" value={password} onChange={event => setPassword(event.target.value)} required /></label>
        <button className="button" disabled={busy}>{busy ? "Signing in…" : "Open Reviewer Mode"}</button>
        <p className="input-hint">Public questions and published reports are available without signing in.</p>
      </form>}
    <Alert text={error} />
  </div>;
}
