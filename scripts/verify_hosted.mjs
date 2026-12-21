/** Real-origin checks without route fixtures. Questions are an explicit optional write. */
import { createRequire } from 'node:module';
import { readFileSync, mkdirSync, writeFileSync, chmodSync } from 'node:fs';
import { resolve } from 'node:path';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
const require = createRequire(new URL('../frontend/package.json', import.meta.url));
const { chromium } = require('@playwright/test');
const root = resolve(fileURLToPath(new URL('..', import.meta.url)));
const args = process.argv.slice(2);
function option(name) { const index = args.indexOf(name); return index < 0 ? undefined : args[index + 1]; }
const name = option('--output-name');
const frontend = option('--frontend'), backend = option('--backend');
const local = args.includes('--allow-local'), questions = args.includes('--questions');
const resume = option('--resume');
if (resume && (!/^[a-z0-9][a-z0-9-]{1,80}$/.test(resume) || questions)) throw new Error('Resume a previous question run under a new name without --questions.');
function origin(value) {
  const url = new URL(value);
  if (url.origin !== value || url.username || url.password || (!local && url.protocol !== 'https:') ||
      (local && !['localhost', '127.0.0.1'].includes(url.hostname))) throw new Error('Use exact HTTPS origins, or explicit local validation.');
  return value;
}
if (!/^[a-z0-9][a-z0-9-]{1,80}$/.test(name || '') || !option('--candidate')) throw new Error('Provide new output name and pinned candidate manifest.');
origin(frontend); origin(backend);
const candidate = JSON.parse(readFileSync(option('--candidate'), 'utf8'));
const output = resolve(root, 'data/evals', name), privateOutput = resolve(root, '.local/evals', name);
mkdirSync(output); mkdirSync(privateOutput, { recursive: true, mode: 0o700 });
const checks = [], pending = ['Reviewed private import on hosted storage', 'Checked human answer through private review',
  'Scheduled weekly catchup after process restart', 'Approved explainer and later actual reuse',
  'Volume restart/redeploy with state diff', 'Backup restore and compatible image rollback',
  'Independent provider/MCP qualification', 'Frontend platform revision matches frozen frontend'];
async function check(id, run) {
  const started = performance.now();
  try { const detail = await run(); checks.push({ id, status: 'passed', elapsed_ms: Math.round(performance.now() - started), ...detail }); }
  catch (error) { checks.push({ id, status: 'failed', error: error.name, elapsed_ms: Math.round(performance.now() - started) }); }
}
function assert(value) { if (!value) throw new Error('CheckFailed'); }
const browser = await chromium.launch();
let context;
try {
  await check('backend-readiness-and-identity', async () => {
    const health = await fetch(backend + '/healthz', { signal: AbortSignal.timeout(15000) });
    assert(health.ok && (await health.json()).candidate_id === candidate.candidate_id);
    assert((await fetch(backend + '/readyz', { signal: AbortSignal.timeout(15000) })).ok);
    assert((await fetch(backend + '/questions', { signal: AbortSignal.timeout(15000) })).status === 401);
  });
  context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, reducedMotion: 'reduce',
    ...(resume ? { storageState: resolve(root, '.local/evals', resume, 'anonymous-session.json') } : {}) });
  const page = await context.newPage();
  let errors = 0; page.on('pageerror', () => errors++);
  for (const [screen, path] of [['home', '/'], ['chat', '/chat'], ['learn', '/learn'], ['pulse', '/pulse'], ['support', '/groww-support'], ['about', '/about']]) {
    await check('public-' + screen, async () => {
      const response = await page.goto(frontend + path);
      assert(response.ok()); await page.getByRole('heading', { level: 1 }).waitFor();
      assert(await page.getByRole('heading', { level: 1 }).count() === 1 && errors === 0);
    });
  }
  await check('anonymous-cookie-and-private-access', async () => {
    const cookies = await context.cookies();
    const owner = cookies.find(cookie => cookie.name === 'cl_session');
    assert(owner && owner.httpOnly && owner.sameSite === 'Lax' && (local || owner.secure));
    assert((await context.request.get(frontend + '/api/internal/dashboard')).status() === 401);
    assert((await context.request.post(frontend + '/api/questions', { headers: { Origin: 'https://invalid.example' }, data: {} })).status() === 403);
    assert((await context.request.post(frontend + '/api/questions/00000000-0000-4000-8000-000000000000/handoff', { headers: { Origin: frontend }, data: {} })).status() === 404);
    assert((await context.request.post(frontend + '/api/reviewer/session', { headers: { Origin: 'https://invalid.example' }, data: {} })).status() === 403);
  });
  await check('public-pulse-projection', async () => {
    const response = await context.request.get(frontend + '/api/pulses'); assert(response.ok());
    const values = await response.json(); assert(Array.isArray(values));
    for (const value of values) assert(!['reviews', 'assignments', 'pending', 'approval', 'quote_records'].some(key => key in value));
    return { published_pulses: values.length, note: values.length ? 'Public projection read' : 'Empty list; publication journey still pending' };
  });
  await check('mobile-home', async () => {
    await page.setViewportSize({ width: 320, height: 800 }); await page.goto(frontend);
    await page.getByRole('textbox', { name: 'Your question' }).waitFor();
    assert(!(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)));
  });
  if (resume) {
    await check('saved-owner-answer-after-operator-restart', async () => {
      const before = JSON.parse(readFileSync(resolve(root, '.local/evals', resume, 'question.json'), 'utf8'));
      const response = await context.request.get(frontend + '/api/questions/' + before.id); assert(response.ok());
      const after = await response.json();
      assert(JSON.stringify(after.reply) === JSON.stringify(before.reply) && JSON.stringify(after.evidence) === JSON.stringify(before.evidence));
      await page.goto(frontend + '/chat/' + before.id); await page.getByText(after.reply.text, { exact: true }).waitFor();
      return { preserved_reply_and_evidence: true, note: 'Operator must independently record actual process/volume restart and SQL state diff' };
    });
  }
  if (questions) {
    await check('hero-answer-ownership-and-reload', async () => {
      await page.getByRole('textbox', { name: 'Your question' }).fill('What does exit load mean?');
      await page.getByRole('button', { name: 'Ask', exact: true }).click();
      await page.waitForURL(/\/chat\/[a-zA-Z0-9-]+$/);
      const id = new URL(page.url()).pathname.split('/').pop();
      let value;
      for (let attempt = 0; attempt < 120; attempt++) {
        const response = await context.request.get(frontend + '/api/questions/' + id); assert(response.ok());
        value = await response.json(); if (value.status !== 'queued') break;
        await page.waitForTimeout(1000);
      }
      assert(value.status === 'answered' && value.reply?.method === 'automatic' && value.reply.source?.url?.startsWith('https://'));
      await page.reload(); await page.getByText(value.reply.text, { exact: true }).waitFor();
      const stranger = await browser.newContext();
      try { await stranger.newPage().then(p => p.goto(frontend)); assert((await stranger.request.get(frontend + '/api/questions/' + id)).status() === 404); }
      finally { await stranger.close(); }
      assert((await context.request.post(frontend + '/api/questions/' + id + '/handoff', { headers: { Origin: frontend }, data: {} })).status() === 404);
      assert(await page.getByRole('button', { name: 'Connect with Human' }).count() === 0);
      await context.storageState({ path: resolve(privateOutput, 'anonymous-session.json') });
      chmodSync(resolve(privateOutput, 'anonymous-session.json'), 0o600);
      writeFileSync(resolve(privateOutput, 'question.json'), JSON.stringify({ id, reply: value.reply, evidence: value.evidence }), { mode: 0o600 });
      return { question_hash: createHash('sha256').update(id).digest('hex'), removed_handoff_denied: true };
    });
  } else pending.push('Real hero submission, supported answer, reload, denied owner and removed handoff (--questions)');
  if (process.env.INVESTORPULSE_REVIEWER_USERNAME && process.env.INVESTORPULSE_REVIEWER_PASSWORD) {
    const reviewer = await browser.newContext();
    try {
      await check('reviewer-login-private-access-and-logout', async () => {
        const response = await reviewer.request.post(frontend + '/api/reviewer/session', { headers: { Origin: frontend },
          data: { username: process.env.INVESTORPULSE_REVIEWER_USERNAME, password: process.env.INVESTORPULSE_REVIEWER_PASSWORD } });
        assert(response.ok());
        const cookie = (await reviewer.cookies()).find(item => item.name === 'cl_reviewer'); assert(cookie?.httpOnly && (local || cookie.secure));
        assert((await reviewer.request.get(frontend + '/api/internal/dashboard')).ok());
        assert((await reviewer.request.delete(frontend + '/api/reviewer/session', { headers: { Origin: frontend } })).ok());
        assert((await reviewer.request.get(frontend + '/api/internal/dashboard')).status() === 401);
      });
    } finally { await reviewer.close(); }
  } else pending.push('Reviewer login/logout with server credentials');
} finally {
  await browser.close();
  const report = { scope: local ? 'Local real-origin verification; no hosted acceptance' : 'Actual hosted read/session checks and explicitly selected question writes',
    frontend, backend, candidate_id: candidate.candidate_id, checks, pending, hosted_gate_passed: false, actual_external_effects: 0 };
  writeFileSync(resolve(output, 'verification.json'), JSON.stringify(report, null, 2) + '\n');
  writeFileSync(resolve(output, 'README.md'), '# Real-origin deployment checks\n\n[Verification](verification.json) records actual checks, latency and pending journeys. A passing smoke check does not complete hosted acceptance. Private session/reply state remains in ignored local storage. No pulse publication or Workspace write occurs.\n');
  console.log(JSON.stringify({ output: name, passed: checks.filter(row => row.status === 'passed').length, failed: checks.filter(row => row.status === 'failed').length, hosted_gate_passed: false }));
  if (checks.some(row => row.status === 'failed')) process.exitCode = 1;
}
