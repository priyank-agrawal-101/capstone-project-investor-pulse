import { test, expect } from "@playwright/test";

test("live admitted corpus and protected reviewer pagination share the actual backend",async({page})=>{
  test.skip(process.env.INVESTORPULSE_LIVE_CORPUS!=="1","Explicit read-only local integration run requires configured Reviewer Mode.");
  await page.goto("/learn");
  const library=await page.request.get("/api/knowledge");
  expect(library.ok()).toBeTruthy();
  const entries=await library.json();
  expect(entries.filter((item:{kind:string})=>item.kind==="fund")).toHaveLength(30);
  expect(entries.filter((item:{kind:string})=>item.kind==="faq")).toHaveLength(1);
  expect(entries.filter((item:{kind:string})=>item.kind==="fund").every((item:{facts:Record<string,string>})=>Object.keys(item.facts).sort().join(",")==="ber,nav,ter")).toBeTruthy();
  expect((await page.request.get("/api/internal/corpus/candidates")).status()).toBe(401);
  await page.goto("/reviewer");
  await page.getByLabel("Username",{exact:true}).fill(process.env.INVESTORPULSE_REVIEWER_USERNAME!);
  await page.getByLabel("Password",{exact:true}).fill(process.env.INVESTORPULSE_REVIEWER_PASSWORD!);
  await page.getByRole("button",{name:"Open Reviewer Mode"}).click();
  await page.getByRole("tab",{name:"Knowledge",exact:true}).click();
  await expect(page.getByRole("heading",{name:"Versioned official corpus"})).toBeVisible();
  await expect(page.getByRole("heading",{name:"Active corpus",exact:true})).toBeVisible();
  const first=await page.request.get("/api/internal/corpus/candidates?offset=0&limit=2");
  const next=await page.request.get("/api/internal/corpus/candidates?offset=2&limit=2");
  const firstData=await first.json(),nextData=await next.json();
  expect(firstData).toHaveLength(2);expect(nextData).toHaveLength(2);expect(firstData[0].id).not.toBe(nextData[0].id);
  await page.getByRole("button",{name:"Next candidates"}).click();
  await expect(page.getByRole("button",{name:"Previous candidates"})).toBeEnabled();
  await page.getByRole("button",{name:"Log out",exact:true}).click();
  await expect(page.getByRole("heading",{name:"Shared reviewer login"})).toBeVisible();
  expect((await page.request.get("/api/internal/corpus/builds")).status()).toBe(401);
});
