import { test, expect } from "@playwright/test";

// Labelled browser fixtures; backend tests own hashing, privacy filtering and import validation.
const sha = "a".repeat(64);
const staged: { id: string; week: string; source_ref: string; sha256: string; rows: number; excluded: number; state: string; import_id: string | null; created_at: string } = { id: "staged-1", week: "2026-12-07", source_ref: "google-play:fixture", sha256: sha, rows: 2, excluded: 1, state: "pending", import_id: null, created_at: "2026-12-14T01:00:00+00:00" };
const detail = { ...staged, sample: [{ date: "2026-12-08T10:00:00+05:30", rating: 2, text: "The payment status stays confusing." }, { date: "2026-12-09T10:00:00+05:30", rating: 5, text: "KYC steps were easy." }] };
const schedules = (enabled = true) => ({
  schedules: [{ kind: "nav_refresh", enabled, next_due: "2026-12-22T08:00:00+05:30", health: { admitted_nav_date: "2026-12-18", stale: true }, recent: [{ due_key: "2026-12-21", state: "retry", attempts: 2, error: "FEED_PARTIAL", result: null, updated_at: "2026-12-21T10:00:00Z" }] }],
  weekly_pulse: { waiting_for_import: ["2026-12-07"], pending_staged_imports: 1 },
});

async function open(page: import("@playwright/test").Page, state: { current: typeof staged; approvals: unknown[]; rejections: number; uploads: unknown[]; enabled?: boolean; runs?: string[]; toggles?: unknown[]; runStatus?: number }) {
  await page.route("**/api/**", async route => {
    const path = new URL(route.request().url()).pathname, method = route.request().method();
    let data: unknown = [];
    if (path === "/api/reviewer/session") data = { reviewer: true };
    else if (path === "/api/internal/dashboard") data = { questions: [], knowledge: [], pulses: [], review_count: 0, capabilities: {} };
    else if (path === "/api/internal/schedules") data = schedules(state.enabled ?? true);
    else if (path === "/api/internal/schedules/nav_refresh/run") {
      state.runs?.push(path);
      if (state.runStatus) { await route.fulfill({ status: state.runStatus, json: { message: "This schedule is already running." } }); return; }
      data = { kind: "nav_refresh", due_key: "2026-12-21", state: "done", attempts: 3, error: null, result: { advanced: 4 } };
    }
    else if (path === "/api/internal/schedules/nav_refresh") { const body = route.request().postDataJSON(); state.toggles?.push(body); state.enabled = body.enabled; data = { kind: "nav_refresh", enabled: body.enabled }; }
    else if (path === "/api/internal/review-imports/staged" && method === "POST") { state.uploads.push(route.request().postDataJSON()); data = { id: "staged-2", state: "pending", rows: 1, excluded: 0, sha256: "b".repeat(64), duplicate: false }; }
    else if (path === "/api/internal/review-imports/staged") data = [state.current];
    else if (path === "/api/internal/review-imports/staged/staged-2") data = { ...detail, id: "staged-2", rows: 1, state: "pending" };
    else if (path === "/api/internal/review-imports/staged/staged-1/file") data = { csv: "date,rating,text,review_id,quote_eligible\n2026-12-08,2,The full labelled review remains available for exact context inspection.,fixture,false\n", sha256: sha, rows: 2 };
    else if (path === "/api/internal/review-imports/staged/staged-1") data = { ...detail, ...state.current };
    else if (path.endsWith("/approve")) { state.approvals.push(route.request().postDataJSON()); state.current = { ...state.current, state: "approved", import_id: "receipt-1" }; data = { id: "receipt-1", accepted: 2, excluded: 0, sha256: "c".repeat(64), week: "2026-12-07", rows: 2 }; }
    else if (path.endsWith("/reject")) { state.rejections++; state.current = { ...state.current, state: "rejected" }; data = state.current; }
    await route.fulfill({ status: 200, json: data });
  });
  await page.goto(state.runs || state.toggles ? "/reviewer?view=advanced" : "/reviewer?view=weekly&week=2026-12-07");
}

test("a reviewer sees schedule health, inspects a staged week and approves the exact file with quotes off by default", async ({ page }) => {
  const state = { current: staged, approvals: [] as unknown[], rejections: 0, uploads: [] as unknown[] };
  await open(page, state);
  await page.getByRole("button", { name: "Advanced tools", exact: true }).click();
  await expect(page.getByText("stale, check the source")).toBeVisible();
  await expect(page.getByText(/waiting for an approved import for week 2026-12-07/)).toBeVisible();
  await page.goto("/reviewer?view=weekly&week=2026-12-07");
  await page.getByRole("button", { name: /Week of 2026-12-07/ }).click();
  await page.getByText("Technical details", {exact:true}).click();
  await expect(page.getByText("SHA-256: " + sha, {exact:false})).toBeVisible();
  await page.getByText("Private sample", { exact: false }).click();
  await expect(page.getByText("The payment status stays confusing.")).toBeVisible();
  const approve = page.getByRole("button", { name: "Approve feedback for analysis" });
  await expect(approve).toBeDisabled();
  await page.getByLabel("Privacy and context review of this exact file is complete.").check();
  await expect(approve).toBeDisabled();
  await page.getByLabel("Source-use permissions for internal analysis have been reviewed.").check();
  await approve.click();
  await expect(page.getByText("2 new sanitized rows imported")).toBeVisible();
  await expect(page.getByText("Feedback approved for analysis.",{exact:false})).toBeVisible();
  expect(state.approvals).toEqual([{ expected_sha256: sha, expected_count: 2, privacy_reviewed: true, reuse_reviewed: true, allow_quotes: false }]);
});

test("the full private staged file is readable before exact approval", async ({ page }) => {
  const state = { current: staged, approvals: [] as unknown[], rejections: 0, uploads: [] as unknown[] };
  await open(page, state);
  await page.getByRole("button", { name: /Week of 2026-12-07/ }).click();
  await page.getByRole("button", { name: "Read full feedback file" }).click();
  await expect(page.getByLabel("Full exact staged CSV")).toHaveValue(/The full labelled review remains available for exact context inspection/);
  expect(state.approvals).toEqual([]);
});

test("the default upload week follows IST across a UTC Sunday boundary", async ({ page }) => {
  await page.clock.install({ time: new Date("2026-12-20T20:00:00Z") });
  const state = { current: staged, approvals: [] as unknown[], rejections: 0, uploads: [] as unknown[] };
  await open(page, state);
  await page.goto("/reviewer?view=weekly");
  await expect(page.getByLabel("Reviewed week beginning Monday")).toHaveValue("2026-12-14");
});

test("quotes are only allowed when the reviewer opts in, and a staged file can be rejected without importing", async ({ page }) => {
  const state = { current: staged, approvals: [] as unknown[], rejections: 0, uploads: [] as unknown[] };
  await open(page, state);
  await page.getByRole("button", { name: /Week of 2026-12-07/ }).click();
  await page.getByLabel("Privacy and context review of this exact file is complete.").check();
  await page.getByLabel("Source-use permissions for internal analysis have been reviewed.").check();
  await page.getByLabel(/public quote reuse is cleared/).check();
  await page.getByRole("button", { name: "Approve feedback for analysis" }).click();
  await expect(page.getByText("Feedback approved for analysis.",{exact:false})).toBeVisible();
  expect(state.approvals).toEqual([{ expected_sha256: sha, expected_count: 2, privacy_reviewed: true, reuse_reviewed: true, allow_quotes: true }]);
  state.current = staged; state.approvals = [];
  await page.reload();
  await page.getByRole("button", { name: /Week of 2026-12-07/ }).click();
  await page.getByRole("button", { name: "Reject this file" }).click();
  await expect(page.getByText("Staged import rejected. Nothing was imported.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Approve feedback for analysis" })).toHaveCount(0);
  expect(state.rejections).toBe(1); expect(state.approvals).toEqual([]);
});

test("a reviewed file is staged, not imported, and the stage button needs a loaded file", async ({ page }) => {
  const state = { current: staged, approvals: [] as unknown[], rejections: 0, uploads: [] as unknown[] };
  await open(page, state);
  const stage = page.getByRole("button", { name: "Stage for review" });
  await expect(stage).toBeDisabled();
  await page.getByLabel("Reviewed CSV file to stage").setInputFiles({ name: "week.csv", mimeType: "text/csv", buffer: Buffer.from("date,rating,text\n2026-12-08,2,The payment status stays confusing and needs clearer guidance.\n") });
  await expect(stage).toBeEnabled();
  await stage.click();
  await expect(page.getByText("1 rows staged for review; 0 excluded. Nothing is imported yet.")).toBeVisible();
  expect(state.uploads).toHaveLength(1);
  expect(state.uploads[0]).toMatchObject({ source_ref: "reviewer-upload" });
  expect(state.approvals).toEqual([]);
});

test("run now needs a second confirmation, then reports the result and refreshes status", async ({ page }) => {
  const state = { current: staged, approvals: [] as unknown[], rejections: 0, uploads: [] as unknown[], runs: [] as string[] };
  await open(page, state);
  await page.getByRole("button", { name: "Run now: Daily NAV refresh" }).click();
  expect(state.runs).toEqual([]);  // the first click only asks for confirmation
  await expect(page.getByText(/saved answers that cited the old NAV go back to review/)).toBeVisible();
  await page.getByRole("button", { name: "Cancel" }).click();
  expect(state.runs).toEqual([]);
  await page.getByRole("button", { name: "Run now: Daily NAV refresh" }).click();
  await page.getByRole("button", { name: "Confirm run now: Daily NAV refresh" }).click();
  await expect(page.getByText("Daily NAV refresh for 2026-12-21: done. 4 schemes advanced.")).toBeVisible();
  expect(state.runs).toHaveLength(1);
  await expect(page.getByRole("button", { name: "Run now: Daily NAV refresh" })).toBeVisible();
});

test("a refused run shows the reason and leaves the controls usable", async ({ page }) => {
  const state = { current: staged, approvals: [] as unknown[], rejections: 0, uploads: [] as unknown[], runs: [] as string[], runStatus: 409 };
  await open(page, state);
  await page.getByRole("button", { name: "Run now: Daily NAV refresh" }).click();
  await page.getByRole("button", { name: "Confirm run now: Daily NAV refresh" }).click();
  await expect(page.getByText("This schedule is already running.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Run now: Daily NAV refresh" })).toBeEnabled();
});

test("pausing a schedule is explicit, disables run now, and can be resumed", async ({ page }) => {
  const state = { current: staged, approvals: [] as unknown[], rejections: 0, uploads: [] as unknown[], toggles: [] as unknown[], enabled: true };
  await open(page, state);
  await page.getByRole("button", { name: "Pause: Daily NAV refresh" }).click();
  await expect(page.getByText("Daily NAV refresh paused. Nothing will run until you resume it.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Run now: Daily NAV refresh" })).toBeDisabled();
  await page.getByRole("button", { name: "Resume: Daily NAV refresh" }).click();
  await expect(page.getByText("Daily NAV refresh resumed.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Run now: Daily NAV refresh" })).toBeEnabled();
  expect(state.toggles).toEqual([{ enabled: false }, { enabled: true }]);
});
