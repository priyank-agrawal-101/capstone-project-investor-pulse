import { test, expect } from "@playwright/test";
const fund={id:"fixture-fund",kind:"fund",title:"Fixture Direct Growth",topic:"Fund facts",text:"Fixture facts",facts:{nav:"12.50",ber:"0.55",ter:"0.73"},active:true};
const source={id:"fixture-source",url:"https://www.amfiindia.com/ter-of-mf-schemes",date:"2026-12-17",checked_at:"2026-12-20",date_basis:"effective",text:"Fixture official text"};
const q={id:"00000000-0000-4000-8000-000000000071",version:1,text:"What does exit load mean?",status:"answered",reply:{text:"Labelled UI fixture answer for a general question.",source,method:"automatic",version:1},notice:null,human_status:null};

test("a general question needs no fund selection and submits once on repeated Enter",async({page})=>{
 let submits=0;
 await page.route("**/api/**",async route=>{
  const path=new URL(route.request().url()).pathname;let data:unknown=[];
  if(path==="/api/knowledge")data=[{...fund,source,field_sources:{nav:source,ber:source,ter:source}}];
  if(path==="/api/questions" && route.request().method()==="POST") {submits++;expect(route.request().postDataJSON().fund_id).toBeNull();data=q;}
  if(path==="/api/questions/"+q.id)data=q;
  await route.fulfill({status:200,json:data});
 });
 await page.goto("/chat");await expect(page.getByRole("combobox")).toHaveCount(0);
 await page.getByRole("button",{name:"What does exit load mean?",exact:true}).click();
 await expect(page.getByRole("textbox",{name:"Your question"})).toHaveValue(q.text);expect(submits).toBe(0);
 await page.getByRole("textbox",{name:"Your question"}).press("Enter");
 await page.keyboard.press("Enter");
 await expect(page).toHaveURL(new RegExp("/chat/"+q.id));await expect(page.getByText(q.reply.text)).toBeVisible();
 expect(submits).toBe(1);await expect(page.getByRole("combobox")).toHaveCount(0);
});

test("fund clarification appears only when requested and keeps the saved question",async({page})=>{
 let selected=false;let clarifications=0;let submits=0;
 await page.route("**/api/**",async route=>{
  const path=new URL(route.request().url()).pathname;let data:unknown=[];
  if(path==="/api/knowledge")data=[{...fund,source}];
  if(path==="/api/questions" && route.request().method()==="POST")submits++;
  if(path==="/api/questions/"+q.id)data=selected ? {...q,fund_id:fund.id,version:2} : {...q,status:"clarification_required",reply:null};
  if(path.endsWith("/clarifications")){clarifications++;expect(route.request().postDataJSON()).toEqual({fund_id:fund.id,version:1});selected=true;data={...q,status:"queued",reply:null,version:2};}
  await route.fulfill({status:200,json:data});
 });
 await page.goto("/chat/"+q.id);await expect(page.getByRole("heading",{name:"Which fund do you mean?"})).toBeVisible();
 await expect(page.getByRole("combobox")).toHaveCount(1);await page.getByLabel("Choose the fund").selectOption(fund.id);
 await page.getByRole("button",{name:"Continue with this fund"}).click();await expect(page.getByText(q.reply.text)).toBeVisible();
 await expect(page.getByRole("combobox")).toHaveCount(0);expect(clarifications).toBe(1);expect(submits).toBe(0);
});

test("a later general question does not inherit the saved answer's fund",async({page})=>{
 let body:Record<string,unknown>|null=null;
 await page.route("**/api/**",async route=>{
  const path=new URL(route.request().url()).pathname;let data:unknown=[];
  if(path==="/api/knowledge")data=[{...fund,source}];
  if(path==="/api/questions/"+q.id)data={...q,fund_id:fund.id};
  if(path==="/api/questions" && route.request().method()==="POST"){body=route.request().postDataJSON();data=q;}
  await route.fulfill({status:200,json:data});
 });
 await page.goto("/chat/"+q.id);await expect(page.getByText(q.reply.text)).toBeVisible();
 await page.getByRole("textbox",{name:"Your question"}).fill("What does exit load mean?");await page.getByRole("button",{name:"Ask",exact:true}).click();
 await expect.poll(()=>body).toMatchObject({fund_id:null});
});

test("library search shows an empty state even when other reviewed explanations exist",async({page})=>{
 await page.route("**/api/**",async route=>{
  const path=new URL(route.request().url()).pathname;
  await route.fulfill({json:path==="/api/explainers" ? [{id:"fixture",title:"UPI AutoPay",version:1,bullets:["Labelled fixture."],sources:[source]}] : []});
 });
 await page.goto("/learn");await page.getByLabel("Filter knowledge").fill("no such topic");await expect(page.getByRole("heading",{name:"No matching topics"})).toBeVisible();
 await page.getByLabel("Filter knowledge").fill("");await page.getByRole("button",{name:"Explanations",exact:true}).click();await expect(page.getByRole("heading",{name:"UPI AutoPay"})).toBeVisible();
});

test("320px saved chat keeps answer visible while browsing recent questions and focusing the composer",async({page})=>{
 await page.setViewportSize({width:320,height:640});await page.emulateMedia({reducedMotion:"reduce"});
 await page.route("**/api/**",async route=>{
  const path=new URL(route.request().url()).pathname;
  await route.fulfill({json:path==="/api/questions/"+q.id ? q : path==="/api/questions" ? [q] : []});
 });
 await page.goto("/chat/"+q.id);await expect(page.getByText(q.reply.text)).toBeVisible();
 await page.getByText("Recent questions",{exact:true}).click();await expect(page.getByText(q.reply.text)).toBeVisible();
 const composer=page.getByRole("textbox",{name:"Your question"});await composer.focus();await expect(composer).toBeFocused();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();
 const box=await composer.boundingBox();expect(box && box.y>=0 && box.y+box.height<=640).toBeTruthy();
});

test("fund facts keep BER and TER distinct and do not turn a missing value into zero",async({page})=>{
 await page.route("**/api/**",async route=>{await route.fulfill({json:new URL(route.request().url()).pathname==="/api/knowledge" ? [{...fund,facts:{nav:"12.50",ter:"0.73"},source,field_sources:{nav:source,ter:source}}] : []});});
 await page.goto("/learn");await page.getByRole("button",{name:"Fund facts",exact:true}).click();await page.getByRole("button",{name:/Fixture Direct Growth/}).click();
 await expect(page.getByText("Base expense ratio (BER)",{exact:true})).toBeVisible();await expect(page.getByText("Total expense ratio (TER)",{exact:true})).toBeVisible();
 await expect(page.getByText("Not available",{exact:true})).toBeVisible();await expect(page.getByText("0.73%",{exact:true})).toBeVisible();
});

test("reviewer tools support arrow-key navigation with one active tab",async({page})=>{
 await page.route("**/api/**",async route=>{const path=new URL(route.request().url()).pathname;await route.fulfill({json:path==="/api/reviewer/session" ? {reviewer:true} : path==="/api/internal/dashboard" ? {questions:[],knowledge:[],pulses:[],review_count:0,capabilities:{}} : []});});
 await page.goto("/reviewer");const pulse=page.getByRole("tab",{name:"Start here",exact:true});await pulse.focus();await pulse.press("End");
 await expect(page.getByRole("tab",{name:"Google previews",exact:true})).toBeFocused();await expect(page.getByRole("heading",{name:"Google previews"})).toBeVisible();
 await page.getByRole("tab",{name:"Google previews",exact:true}).press("Home");await expect(pulse).toBeFocused();await expect(pulse).toHaveAttribute("aria-selected","true");
});
