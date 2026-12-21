import { test, expect, type Page } from "@playwright/test";

const source={id:"fixture-source",url:"https://www.amfiindia.com/ter-of-mf-schemes",date:"2026-12-17",checked_at:"2026-12-20",text:"Fixture evidence"};
const question={id:"00000000-0000-4000-8000-000000000001",text:"What is the TER for this fixture fund?",fund_id:null,created_at:"2026-12-20",status:"answered",version:1,reply:{text:"The disclosed total expense ratio (TER) is 0.75%.",source,method:"automatic",version:1},notice:"You can request human help.",human_status:"requested",signal_key:null,evidence:[source],coverage:"full",unresolved_scopes:[]};

async function fixtures(page:Page) {
  let submissions=0;
  await page.route("**/api/**",async route=>{
    const path=new URL(route.request().url()).pathname;
    let data:unknown=[];
    if(path==="/api/questions" && route.request().method()==="POST"){submissions++;data={...question,status:"queued",reply:null};}
    else if(path==="/api/questions"){data=[question];}
    else if(path.startsWith("/api/questions/")){data=question;}
    else if(path==="/api/resources"){data={help_url:"https://groww.in/help",contact_url:"https://groww.in/help/my-account/searchable/how-to-call-groww-customer-care",email:"support@groww.in",checked_at:"2026-12-20",phone_available:false};}
    else if(path==="/api/knowledge"){data=[{id:"fixture-faq",kind:"faq",title:"How does a fixture statement work?",topic:"Statements",text:"Open the statement section.",source,active:true,facts:{},field_sources:{}}];}
    await route.fulfill({status:200,json:data});
  });
  return ()=>submissions;
}

test("hero submits once, opens stored question, survives reload and offers official help without human handoff",async({page})=>{
  const count=await fixtures(page);
  await page.goto("/");
  await page.getByRole("textbox",{name:"Your question"}).fill(question.text);
  await page.getByRole("button",{name:"Ask",exact:true}).click();
  await expect(page).toHaveURL(new RegExp("/chat/"+question.id));
  await expect(page.getByText(question.reply.text,{exact:true})).toBeVisible();
  expect(count()).toBe(1);
  await page.reload();
  await expect(page.getByText(question.reply.text,{exact:true})).toBeVisible();
  expect(count()).toBe(1);
  await expect(page.getByRole("button",{name:/Connect with Human|Human help/})).toHaveCount(0);
  await expect(page.getByText(/reviewer will look at this question|request human help/)).toHaveCount(0);
  await expect(page.getByText("Browse reviewed knowledge or official Groww help.",{exact:true})).toBeVisible();
  await expect(page.getByRole("link",{name:"Official Groww help ↗"})).toHaveAttribute("href","/groww-support");
  await expect(page.getByText(question.reply.text,{exact:true})).toBeVisible();
});

test("FAQ reading creates no question and support links remain external",async({page})=>{
  const count=await fixtures(page);
  await page.goto("/learn");
  await page.getByRole("button",{name:/How does a fixture statement/}).click();
  await expect(page.getByText("Open the statement section.",{exact:true})).toBeVisible();
  expect(count()).toBe(0);
  await page.goto("/groww-support");
  await expect(page.getByRole("link",{name:/Open Groww Help/})).toHaveAttribute("href","https://groww.in/help");
  await expect(page.getByRole("link",{name:"support@groww.in"})).toHaveAttribute("href","mailto:support@groww.in");
});

test("mobile hero has no page overflow and can start chat",async({page})=>{
  await page.setViewportSize({width:375,height:812});
  await fixtures(page);
  await page.goto("/");
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
  await page.getByRole("textbox",{name:"Your question"}).fill(question.text);
  await page.getByRole("button",{name:"Ask",exact:true}).click();
  await expect(page.getByText(question.reply.text,{exact:true})).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
});

test("homepage myth/fact slider shows dated sources, steps manually and creates no question",async({page})=>{
  const count=await fixtures(page);
  const insight=(id:string,label:string,title:string,text:string,ask:string)=>({id,kind:"insight",title,topic:label==="myth"?"Myth vs fact":"Did you know",text,
    source:{...source,id:"src-"+id,date_basis:"snapshot"},active:true,facts:{label,ask},field_sources:{}});
  await page.route("**/api/knowledge",route=>route.fulfill({status:200,json:[
    insight("insight-a","myth","A fixture myth.","A fixture fact.","What is a fixture?"),
    insight("insight-b","fact","A fixture headline.","A second fixture fact.","What is a second fixture?")]}));
  await page.emulateMedia({reducedMotion:"reduce"});
  await page.goto("/");
  const slider=page.getByRole("region",{name:"Myths and facts"});
  await expect(slider.getByText("A fixture myth.")).toBeVisible();
  await expect(slider.getByText("A fixture fact.")).toBeVisible();
  await expect(slider.getByRole("link",{name:/Official source/})).toHaveAttribute("href",source.url);
  await expect(slider.getByText(/Snapshot date 2026-12-17/)).toBeVisible();
  await expect(slider.getByRole("button",{name:"Pause"})).toHaveCount(0);
  await page.waitForTimeout(500);
  await slider.getByRole("button",{name:"Next card"}).click();
  await expect(slider.getByText("A fixture headline.")).toBeVisible();
  await expect(slider.getByRole("link",{name:"Ask about this"})).toHaveCount(0);
  await slider.getByRole("button",{name:"Show card 1 of 2"}).click();
  await expect(slider.getByText("A fixture myth.")).toBeVisible();
  expect(count()).toBe(0);
});

test("slider auto-rotates and pauses on request",async({page})=>{
  await fixtures(page);
  const cards=["a","b"].map(id=>({id:"insight-"+id,kind:"insight",title:"Card "+id,topic:"Did you know",text:"Fact "+id,source,active:true,facts:{label:"fact",ask:"What is card "+id+"?"},field_sources:{}}));
  await page.route("**/api/knowledge",route=>route.fulfill({status:200,json:cards}));
  await page.clock.install();
  await page.goto("/");
  const slider=page.getByRole("region",{name:"Myths and facts"});
  await expect(slider.getByText("Card a")).toBeVisible();
  await page.clock.fastForward(8500);
  await expect(slider.getByText("Card b")).toBeVisible();
  await slider.getByRole("button",{name:"Pause"}).click();
  await page.mouse.move(0,0);
  await page.clock.fastForward(20000);
  await expect(slider.getByText("Card b")).toBeVisible();
});

test("myth/fact cards are a homepage-only element and never appear in the FAQ library",async({page})=>{
  await fixtures(page);
  await page.route("**/api/knowledge",route=>route.fulfill({status:200,json:[{id:"insight-x",kind:"insight",title:"A homepage-only myth.",topic:"Myth vs fact",text:"Fact.",source,active:true,facts:{label:"myth",ask:"?"},field_sources:{}}]}));
  await page.goto("/");
  await expect(page.getByRole("region",{name:"Myths and facts"}).getByText("A homepage-only myth.")).toBeVisible();
  await page.goto("/learn");
  await expect(page.getByText("A homepage-only myth.")).toHaveCount(0);
  await expect(page.getByRole("option",{name:/Myths/})).toHaveCount(0);
});

test("public visitors cannot spoof reviewer access through the proxy",async({request})=>{
  const response=await request.get("/api/internal/dashboard",{headers:{"X-Role":"reviewer"}});
  expect(response.status()).toBe(401);
  expect(await response.text()).not.toContain("knowledge");
});

test("saved-question polling recovers a temporary read failure without another submission",async({page})=>{
  const count=await fixtures(page);let reads=0;
  await page.route("**/api/questions/"+question.id,async route=>{
    reads++;
    if(reads===1)await route.fulfill({status:503,json:{message:"Temporary read failure."}});
    else await route.fulfill({status:200,json:reads===2 ? {...question,status:"queued",reply:null} : question});
  });
  await page.goto("/");
  await page.getByRole("textbox",{name:"Your question"}).fill(question.text);
  await page.getByRole("button",{name:"Ask",exact:true}).click();
  await expect(page.getByText("Temporary read failure.",{exact:true})).toBeVisible();
  await expect(page.getByText(question.reply.text,{exact:true})).toBeVisible();
  expect(count()).toBe(1);expect(reads).toBe(3);
});

test("an unavailable saved question shows a read retry without presenting a new conversation",async({page})=>{
  const count=await fixtures(page);let reads=0;
  await page.route("**/api/questions/"+question.id,async route=>{
    reads++;
    await route.fulfill({status:reads===1 ? 404 : 200,json:reads===1 ? {message:"Question not found."} : question});
  });
  await page.goto("/chat/"+question.id);
  await expect(page.getByText("Question not found.",{exact:true})).toBeVisible();
  await expect(page.getByText("What would you like to understand?")).toHaveCount(0);
  await page.getByRole("button",{name:"Refresh saved question"}).click();
  await expect(page.getByText(question.reply.text,{exact:true})).toBeVisible();
  expect(count()).toBe(0);expect(reads).toBe(2);
});
