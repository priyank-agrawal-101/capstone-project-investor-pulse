import { test, expect, type Page } from "@playwright/test";
import { mkdirSync } from "node:fs";
import { resolve } from "node:path";

// Labelled fixtures exercise UI decisions; no live provider, store, or Google writes.
const week = "2026-12-07";
const source = { id: "official-fixture", url: "https://groww.in/help/fixture", date: week, checked_at: "2026-12-21", text: "Open the mandate section and select your bank." };
const pulse = { id: "report-fixture", week, end: "2026-12-14", version: 1, status: "draft", total: 2, themes: [], quotes: [], signals: [], partial: true, body: "Labelled report preview with partial feedback coverage.", payload_hash: "report-hash" };
const knowledge = { id: "entry-fixture", title: "Official fixture procedure", kind: "faq", topic: "support", text: source.text, active: true, source };
const question = { id: "question-fixture", text: "How do I set up a mandate?", version: 2, status: "needs_review", notice: "The source needs a closer review.", reply: { text: "Previously published answer.", source, version: 1, method: "human" }, evidence: [source], unresolved_scopes: [] };
const pending = { text: "Saved answer awaiting review.", source, version: 2, method: "human" };
const dashboard = { questions: [question], knowledge: [knowledge], pulses: [pulse], review_count: 2, capabilities: {} };

async function base(page: Page, onRequest?: (path: string, method: string, body: unknown) => unknown) {
  await page.route("**/api/**", async route => {
    const req = route.request(), path = new URL(req.url()).pathname, method = req.method();
    let data: unknown = onRequest?.(path, method, method === "GET" ? undefined : req.postDataJSON());
    if (data === undefined) {
      data = path === "/api/reviewer/session" ? { reviewer: true } : path === "/api/internal/dashboard" ? dashboard : path === "/api/internal/pulses/" + pulse.id ? pulse : path === "/api/internal/corpus/builds" ? { active: null, builds: [] } : path === "/api/internal/workspace" ? { status: "connected", document_configured: false, recipients_configured: false, live_effects_enabled: false } : path === "/api/internal/schedules" ? { schedules: [], weekly_pulse: { waiting_for_import: [], pending_staged_imports: 0 } } : [];
    }
    await route.fulfill({ json: data });
  });
}

test("sign in explains a failed login and logout returns to the login form", async ({ page }) => {
  let logged = false, attempts = 0, logouts = 0;
  await base(page, path => path === "/api/reviewer/session" ? { reviewer: logged } : undefined);
  await page.route("**/api/reviewer/session", async route => {
    const request = route.request();
    if (request.method() === "POST") {
      attempts++;
      if (attempts === 1) { await route.fulfill({ status: 401, json: { message: "Check the shared reviewer credentials." } }); return; }
      expect(request.postDataJSON()).toEqual({ username: "fixture-reviewer", password: "fixture-password" });
      logged = true;
    } else if (request.method() === "DELETE") { logged = false; logouts++; }
    await route.fulfill({ json: { reviewer: logged } });
  });
  await page.goto("/reviewer");
  await page.getByLabel("Username", { exact: true }).fill("fixture-reviewer");
  await page.getByLabel("Password", { exact: true }).fill("wrong-fixture-password");
  await page.getByRole("button", { name: "Open Reviewer Mode" }).click();
  await expect(page.getByText("Check the shared reviewer credentials.")).toBeVisible();
  await page.getByLabel("Password", { exact: true }).fill("fixture-password");
  await page.getByRole("button", { name: "Open Reviewer Mode" }).click();
  await expect(page.getByRole("heading", { name: "What would you like to review?" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "What would you like to review?" })).toBeVisible();
  await page.getByRole("button", { name: "Log out", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Reviewer sign in" })).toBeVisible();
  expect(attempts).toBe(2); expect(logouts).toBe(1);
});

test("Start here explains each task and navigation never performs a write", async ({ page }) => {
  let writes = 0;
  await base(page, (_path, method) => { if (method !== "GET") writes++; });
  await page.goto("/reviewer");
  await expect(page.getByRole("heading", { name: "What would you like to review?" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Continue report review" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Open Google previews" })).toBeVisible();
  await page.getByRole("button", { name: "Review weekly feedback" }).click();
  await expect(page.getByRole("heading", { name: "Review weekly feedback" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Import reviewed feedback" })).toHaveCount(0);
  await page.goBack();
  await expect(page.getByRole("heading", { name: "What would you like to review?" })).toBeVisible();
  await page.getByRole("button", { name: "Advanced tools", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Scheduled updates" })).toBeVisible();
  expect(writes).toBe(0);
});

test("saved jobs resume after reload without creating another draft", async ({ page }) => {
  let writes = 0;
  await base(page, (path, method) => {
    if (method !== "GET") writes++;
    if (path === "/api/internal/weekly-runs/job-fixture") return { id: "job-fixture", week, state: "completed", pulse_id: pulse.id, mode: "baseline", pulse_findings: [], explainer_findings: [] };
  });
  await page.goto("/reviewer?view=weekly&week=" + week + "&step=draft&run=job-fixture");
  await expect(page.getByRole("heading", { name: "Exact public preview" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Exact public preview" })).toBeVisible();
  await page.getByRole("button", { name: "Refresh status" }).click();
  await expect(page.getByRole("button", { name: "Publish weekly report" })).toBeDisabled();
  expect(writes).toBe(0);
});

test("feedback review leads through one draft to exact publication", async ({ page }) => {
  const file = { id: "file-fixture", week, source_ref: "labelled-upload", sha256: "file-hash", rows: 2, excluded: 0, state: "pending", import_id: null as string | null, created_at: "2026-12-14T00:00:00Z", sample: [{ text: "Labelled feedback asking for clearer payment status.", rating: 2, date: week }] };
  let imports = 0, jobs = 0, publications = 0;
  await base(page, (path, method, body) => {
    if (path === "/api/internal/review-imports/staged") return [file];
    if (path === "/api/internal/review-imports/staged/" + file.id) return file;
    if (path === "/api/internal/review-imports/staged/" + file.id + "/file") return { csv: "date,rating,text\n2026-12-08,2,Labelled payment feedback\n", sha256: file.sha256, rows: 2 };
    if (path.endsWith("/approve")) { expect(body).toEqual({ expected_sha256: file.sha256, expected_count: 2, privacy_reviewed: true, reuse_reviewed: true, allow_quotes: false }); imports++; file.state = "approved"; file.import_id = "receipt-fixture"; return { accepted: 2, excluded: 0 }; }
    if (path === "/api/internal/review-imports") return imports ? [{ id: "receipt-fixture", week, source_ref: file.source_ref, accepted: 2, excluded: 0, rows: 2 }] : [];
    if (path === "/api/internal/weekly-runs" && method === "POST") { expect(body).toEqual({ week, mode: "baseline" }); jobs++; return { id: "job-fixture", week, state: "completed", pulse_id: pulse.id, mode: "baseline" }; }
    if (path.endsWith("/publication")) { expect(body).toEqual({ version: 1, payload_hash: pulse.payload_hash, quotes_reviewed: true, public_reuse_reviewed: true }); publications++; return { ...pulse, status: "published" }; }
  });
  await page.goto("/reviewer?view=weekly&week=" + week);
  await page.getByRole("button", { name: /Week of 2026-12-07.*Needs review/ }).click();
  await page.getByRole("button", { name: "Read full feedback file" }).click();
  await expect(page.getByLabel("Full exact staged CSV")).toContainText("Labelled payment feedback");
  await page.getByLabel("Privacy and context review of this exact file is complete.").check();
  await page.getByLabel("Source-use permissions for internal analysis have been reviewed.").check();
  await page.getByRole("button", { name: "Approve feedback for analysis" }).click();
  await page.getByRole("button", { name: "Create draft from approved feedback" }).click();
  await page.getByRole("button", { name: "Create weekly draft" }).click();
  await expect(page.getByRole("heading", { name: "Exact public preview" })).toBeVisible();
  await page.getByLabel("I reviewed quote context, exact wording, theme interpretation and counts.").check();
  await page.getByLabel("The exact public output is cleared for reuse and contains no identifying information.").check();
  await page.getByRole("button", { name: "Publish weekly report" }).click();
  await expect(page.getByRole("link", { name: "View public report" })).toBeVisible();
  expect([imports, jobs, publications]).toEqual([1, 1, 1]);
});

test("unsaved answer edits cannot publish an older saved draft", async ({ page }) => {
  let current = { question: { ...question }, pending: { ...pending } as typeof pending | null }, decisions = 0;
  await base(page, (path, method, body) => {
    if (path === "/api/internal/dashboard") return { ...dashboard, questions: [current.question] };
    if (path === "/api/internal/drafts/" + question.id && method === "GET") return current;
    if (path === "/api/internal/drafts/" + question.id && method === "PATCH") {
      const edit = body as { version: number; text: string; source_id: string; verified_claims: boolean };
      expect(edit).toEqual({ version: 2, text: "New verified answer.", source_id: source.id, verified_claims: true });
      current = { question: { ...current.question, version: 3 }, pending: { ...pending, text: edit.text, version: 3 } };
      return current.question;
    }
    if (path.endsWith("/decisions")) {
      expect(body).toEqual({ version: 3, decision: "approve" }); decisions++;
      current = { question: { ...current.question, status: "answered", reply: current.pending! }, pending: null };
      return current.question;
    }
  });
  await page.goto("/reviewer?view=questions");
  await page.getByRole("button", { name: /How do I set up a mandate/ }).click();
  await expect(page.getByText("Previously published answer.", { exact: true })).toBeVisible();
  await page.getByLabel("I reviewed this exact saved answer and its official source.").check();
  const publish = page.getByRole("button", { name: "Publish saved answer" });
  await expect(publish).toBeEnabled();
  await page.getByLabel("Answer draft", { exact: true }).fill("New verified answer.");
  await expect(publish).toBeDisabled();
  await expect(page.getByText("You have unsaved changes.", { exact: false })).toBeVisible();
  await page.getByLabel("I verified every factual claim and condition against the admitted source.").check();
  await page.getByRole("button", { name: "Save draft", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Saved draft to publish" })).toBeVisible();
  await expect(publish).toBeDisabled();
  await page.getByLabel("I reviewed this exact saved answer and its official source.").check();
  await publish.click();
  await expect(page.getByText("The saved answer was published.", { exact: false })).toBeVisible();
  expect(decisions).toBe(1);
});

test("a stale report refreshes the preview and clears publication confirmations", async ({ page }) => {
  let version = 1, publications = 0;
  await base(page, path => path === "/api/internal/pulses/" + pulse.id ? { ...pulse, version, payload_hash: "hash-" + version } : undefined);
  await page.route("**/api/internal/pulses/*/publication", async route => {
    publications++; version = 2; await route.fulfill({ status: 409, json: { message: "The version changed." } });
  });
  await page.goto("/reviewer?view=weekly&week=" + week + "&step=publish&pulse=" + pulse.id);
  await page.getByLabel("I reviewed quote context, exact wording, theme interpretation and counts.").check();
  await page.getByLabel("The exact public output is cleared for reuse and contains no identifying information.").check();
  await page.getByRole("button", { name: "Publish weekly report" }).click();
  await expect(page.getByText("The report changed.", { exact: false })).toBeVisible();
  await expect(page.getByText(/2 reviews · .*Version 2/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Publish weekly report" })).toBeDisabled();
  await expect(page.getByLabel("I reviewed quote context, exact wording, theme interpretation and counts.")).not.toBeChecked();
  expect(publications).toBe(1);
});

test("late evidence from another report cannot replace the selected preview", async ({ page }) => {
  const second = { ...pulse, id: "second-report", version: 2, body: "The second report remains selected." };
  await base(page, path => path === "/api/internal/dashboard" ? { ...dashboard, pulses: [pulse, second] } : path === "/api/internal/pulses/second-report" ? second : undefined);
  await page.route("**/api/internal/weekly-runs/" + pulse.id + "/evidence", async route => { await new Promise(resolve => setTimeout(resolve, 400)); await route.fulfill({ json: [{ id: "old-row", text: "Old report evidence.", theme: "App experience", rating: 2, date: week }] }); });
  await page.goto("/reviewer?view=weekly&week=" + week);
  const requested = page.waitForRequest("**/api/internal/weekly-runs/" + pulse.id + "/evidence");
  await page.getByRole("button", { name: /Week of 2026-12-07.*Version 1/ }).click(); await requested;
  await page.getByRole("button", { name: /Week of 2026-12-07.*Version 2/ }).click();
  await expect(page.getByText(second.body, { exact: true })).toBeVisible();
  await page.waitForTimeout(450);
  await page.getByText("Private evidence and quote context", { exact: true }).click();
  await expect(page.getByText("Old report evidence.", { exact: true })).toHaveCount(0);
  await expect(page.getByText(second.body, { exact: true })).toBeVisible();
});

test("source approval, preparation, and activation remain separate decisions", async ({ page }) => {
  const candidate = { id: "source-fixture", role: "support", record: { text: "Labelled official procedure with its conditions.", disposition: "reviewable", document_date: week, conditions: "Only the documented procedure applies." }, snapshot: { citation_url: source.url, checked_at: source.checked_at, sha256: "snapshot-hash" }, identities: [], document: null, conflicts: [], exclusions: [] };
  const build = { id: "library-fixture", build_hash: "build-hash", active: false, receipt: { counts_by_role: { support: 1 }, scheme_coverage: [], support_coverage: {}, excluded_or_pending: {} } };
  let decision = "pending", prepared = false, active: string | null = null, approvals = 0, activations = 0;
  await base(page, (path, method, body) => {
    if (path === "/api/internal/corpus/candidates") return [{ id: candidate.id, candidate_hash: "candidate-hash", decision, role: "support", title: "Fixture source", field: null, disposition: "reviewable" }];
    if (path === "/api/internal/corpus/candidates/" + candidate.id) return { candidate, candidate_hash: "candidate-hash", decision };
    if (path.endsWith("/decision")) { expect(body).toMatchObject({ candidate_hash: "candidate-hash", decision: "approve", reviewed: true }); decision = "approve"; approvals++; return { candidate, candidate_hash: "candidate-hash", decision }; }
    if (path === "/api/internal/corpus/builds" && method === "POST") { prepared = true; return build; }
    if (path === "/api/internal/corpus/builds") return { active, builds: prepared ? [{ ...build, active: Boolean(active) }] : [] };
    if (path.endsWith("/activation")) { expect(body).toEqual({ build_hash: "build-hash", expected_active: null }); active = build.id; activations++; return build; }
  });
  await page.goto("/reviewer?view=library");
  await page.getByRole("button", { name: /Fixture source/ }).click();
  await expect(page.getByText(candidate.record.text, { exact: true })).toBeVisible();
  await expect(page.getByText(candidate.record.conditions, { exact: true })).toBeVisible();
  await expect(page.getByText("Candidate SHA-256:", { exact: false })).not.toBeVisible();
  await expect(page.getByRole("button", { name: "Approve source", exact: true })).toBeDisabled();
  await page.getByLabel("I reviewed this exact content, applicability, source-use and currency.").check();
  await page.getByRole("button", { name: "Approve source", exact: true }).click();
  expect(approvals).toBe(1); expect(activations).toBe(0);
  await page.getByRole("button", { name: "Prepare library version", exact: true }).click();
  const activate = page.getByRole("button", { name: "Activate this library version" });
  await expect(activate).toBeDisabled();
  await page.getByLabel("I reviewed this library version’s coverage and exclusions.").check();
  await activate.click();
  await expect(page.getByRole("heading", { name: "Active library version" })).toBeVisible();
  expect(activations).toBe(1);
});

test("selected question evidence and long Google destinations fit a narrow screen", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 1000 });
  const action = { id: "document-fixture", kind: "docs_append", version: 1, state: "prepared", artifact: { kind: "pulse", id: pulse.id, version: 1, hash: "fixture-hash" }, payload: { document_id: "document" + "x".repeat(80), text: "Labelled document update preview.", separator: "blank_line" }, payload_hash: "payload-hash", operation_key: "operation-fixture", renderer: "fixture" };
  await base(page, path => path === "/api/internal/drafts/" + question.id ? { question, pending } : path === "/api/internal/effects" ? [action] : undefined);
  const output = resolve("../.local/reviewer-workflow-ui"); mkdirSync(output, { recursive: true });
  await page.goto("/reviewer?view=questions");
  await page.getByRole("button", { name: /How do I set up a mandate/ }).click();
  await expect(page.getByRole("heading", { name: "Saved draft to publish" })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({ path: resolve(output, "questions-selected-mobile.png"), fullPage: true });
  await page.goto("/reviewer?view=google");
  await page.getByRole("button", { name: /Document update · Version 1/ }).click();
  await expect(page.getByRole("heading", { name: "Exact action preview" })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({ path: resolve(output, "google-selected-mobile.png"), fullPage: true });
});

for (const mode of [{ name: "desktop", width: 1440, zoom: 1 }, { name: "mobile", width: 320, zoom: 1 }, { name: "zoom", width: 1440, zoom: 2 }]) {
  test(`guided task screens fit ${mode.name} without overflow or page errors`, async ({ page }) => {
    const errors: string[] = []; page.on("pageerror", error => errors.push(error.message));
    await page.setViewportSize({ width: mode.width, height: 1000 });
    await page.emulateMedia({ reducedMotion: "reduce" }); await base(page);
    const output = resolve("../.local/reviewer-workflow-ui"); mkdirSync(output, { recursive: true });
    for (const view of ["home", "weekly", "questions", "library", "google", "advanced"]) {
      await page.goto("/reviewer?view=" + view);
      await expect(page.getByRole("tabpanel").or(page.getByRole("region", { name: "Advanced tools", exact: true }))).toBeVisible();
      if (mode.zoom === 2) await page.evaluate(() => { document.documentElement.style.zoom = "2"; });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
      await page.screenshot({ path: resolve(output, view + "-" + mode.name + ".png"), fullPage: true });
    }
    expect(errors).toEqual([]);
  });
}
