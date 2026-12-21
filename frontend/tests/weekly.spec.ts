import { test, expect } from "@playwright/test";

// Labelled browser fixtures; backend tests own authorization and effect semantics.
const source={id:"fixture-source",url:"https://groww.in/help/fixture",date:"2026-12-07",checked_at:"2026-12-21",text:"Open the mandate section and select your bank."};
const draft={id:"fixture-weekly",week:"2026-12-07",end:"2026-12-14",version:1,status:"draft",total:1,themes:[],quotes:[],signals:[],partial:true,body:"Fixture weekly evidence is partial.",payload_hash:"fixture-hash",review_ids:[]};
const explainer={id:"fixture-explainer",canonical_key:"support:fixture",version:1,title:"Fixture support procedure",bullets:[source.text],sources:[source,{...source,id:"second",url:"https://www.amfiindia.com/fixture"}],excerpt:source.text,excerpt_source_ids:[source.id],policy_version:"fixture",claim_map:[],triggering_run:draft.id,artifact_hash:"fixture-explainer-hash",status:"draft"};

test("reviewer polls a saved weekly job and publishes only after both explicit checks",async({page})=>{
  let enqueues=0;let polls=0;let publications=0;
  await page.route("**/api/**",async route=>{
    const path=new URL(route.request().url()).pathname;
    let data:unknown=[];
    if(path==="/api/reviewer/session")data={reviewer:true};
    else if(path==="/api/internal/dashboard")data={questions:[],knowledge:[],pulses:[],review_count:1,capabilities:{}};
    else if(path==="/api/internal/weekly-runs" && route.request().method()==="POST"){
      enqueues++;expect(route.request().postDataJSON().mode).toBe("baseline");data={id:draft.id,week:draft.week,state:"queued",mode:"baseline",pulse_findings:[],explainer_findings:[]};
    }else if(path==="/api/internal/weekly-runs/"+draft.id){polls++;data={id:draft.id,week:draft.week,state:"completed",pulse_id:draft.id,mode:"baseline",pulse_findings:[],explainer_findings:["no_recurrence_signal"]};}
    else if(path==="/api/internal/pulses/"+draft.id)data=draft;
    else if(path.endsWith("/publication")){
      publications++;expect(route.request().postDataJSON()).toEqual({version:1,payload_hash:draft.payload_hash,quotes_reviewed:true,public_reuse_reviewed:true});data={...draft,status:"published"};
    }
    await route.fulfill({status:200,json:data});
  });
  await page.goto("/reviewer");
  await page.getByRole("tab",{name:"Questions",exact:true}).click();
  await expect(page.getByRole("button",{name:"Human requested",exact:true})).toHaveCount(0);
  await expect(page.getByRole("button",{name:"Needs review",exact:true})).toBeVisible();
  await page.getByRole("tab",{name:"Weekly reports",exact:true}).click();
  await page.getByRole("button",{name:"Create draft",exact:true}).click();
  await page.getByRole("button",{name:"Create weekly draft"}).click();
  await expect(page.getByRole("heading",{name:"Exact public preview"})).toBeVisible();
  const approve=page.getByRole("button",{name:"Publish weekly report"});
  await expect(approve).toBeDisabled();
  await page.getByLabel("I reviewed quote context, exact wording, theme interpretation and counts.").check();
  await expect(approve).toBeDisabled();
  await page.getByLabel("The exact public output is cleared for reuse and contains no identifying information.").check();
  await approve.click();
  await expect(page.getByRole("link",{name:"View public report"})).toBeVisible();
  expect(enqueues).toBe(1);expect(polls).toBeGreaterThan(0);expect(publications).toBe(1);
});

test("explainer activation has a separate exact-version review and library reads never generate",async({page})=>{
  let activations=0;let generation=0;
  await page.route("**/api/**",async route=>{
    const path=new URL(route.request().url()).pathname;
    let data:unknown=[];
    if(path==="/api/reviewer/session")data={reviewer:true};
    else if(path==="/api/internal/dashboard")data={questions:[],knowledge:[],pulses:[],review_count:0,capabilities:{}};
    else if(path==="/api/internal/explainers")data=[explainer];
    else if(path.endsWith("/activation")){
      activations++;expect(route.request().postDataJSON()).toEqual({version:1,artifact_hash:explainer.artifact_hash,sources_reviewed:true,excerpt_reviewed:true});data={...explainer,status:"active"};
    }else if(path==="/api/explainers")data=[{id:explainer.id,version:1,title:explainer.title,bullets:explainer.bullets,sources:explainer.sources}];
    else if(path==="/api/internal/corpus/builds")data={active:null,builds:[]};
    if(path==="/api/internal/weekly-runs" || path==="/api/questions")generation++;
    await route.fulfill({status:200,json:data});
  });
  await page.goto("/reviewer");
  await page.getByRole("tab",{name:"Sources & answers",exact:true}).click();
  await page.getByRole("button",{name:"Review reusable answers",exact:false}).click();
  await page.getByRole("button",{name:/Fixture support procedure · Version 1/}).click();
  const activate=page.getByRole("button",{name:"Activate reviewed answer"});
  await expect(activate).toBeDisabled();
  await page.getByLabel("I verified every claim, date and condition against the two official sources.").check();
  await expect(activate).toBeDisabled();
  await page.getByLabel("I reviewed the exact excerpt and its single official citation for later equivalent questions.").check();
  await activate.click();await expect(page.getByRole("button",{name:"Answer active in library"})).toBeDisabled();expect(activations).toBe(1);
  await page.goto("/learn");
  await expect(page.getByRole("heading",{name:explainer.title})).toBeVisible();
  expect(generation).toBe(0);
});

test("failed generated synthesis can prepare an explicitly partial source-backed draft",async({page})=>{
  let enqueues=0;let partials=0;
  await page.route("**/api/**",async route=>{
    const path=new URL(route.request().url()).pathname;let data:unknown=[];
    if(path==="/api/reviewer/session")data={reviewer:true};
    else if(path==="/api/internal/dashboard")data={questions:[],knowledge:[],pulses:[],review_count:1,capabilities:{}};
    else if(path==="/api/internal/weekly-runs" && route.request().method()==="POST"){
      enqueues++;data={id:"failed-run",week:draft.week,state:"completed",mode:"model",pulse_id:null,pulse_findings:["SEMANTIC_REVIEW_FAILED"],explainer_findings:[]};
    }else if(path==="/api/internal/weekly-runs/failed-run/reviewable-draft"){
      partials++;data={id:draft.id,week:draft.week,state:"completed",mode:"baseline",pulse_id:draft.id,pulse_findings:["generated_synthesis_withheld"],explainer_findings:[]};
    }else if(path==="/api/internal/pulses/"+draft.id)data=draft;
    await route.fulfill({status:200,json:data});
  });
  await page.goto("/reviewer?view=weekly");
  await page.getByRole("button",{name:"Create draft",exact:true}).click();
  await page.getByRole("button",{name:"Create weekly draft"}).click();
  await page.getByRole("button",{name:"Prepare a source-backed partial draft"}).click();
  await expect(page.getByRole("heading",{name:"Exact public preview"})).toBeVisible();
  await expect(page.getByRole("button",{name:"Publish weekly report"})).toBeDisabled();
  expect(enqueues).toBe(1);expect(partials).toBe(1);
});
