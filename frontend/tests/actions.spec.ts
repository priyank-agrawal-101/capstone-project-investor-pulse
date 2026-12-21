import {test,expect} from '@playwright/test';
const pulse={id:'fixture-pulse',week:'2026-12-07',version:1,status:'published',body:'Labelled published fixture.',total:3,themes:[],quotes:[],signals:[],partial:false};
const effect={id:'fixture-effect',kind:'gmail_draft',version:1,state:'prepared',artifact:{kind:'pulse',id:pulse.id,version:1,hash:'fixture-source-hash'},renderer:'reviewed-effect-text-v1',payload:{to:['reviewer@example.com'],subject:'Fixture pulse',body:'Labelled exact draft fixture.',idempotency_key:'fixture-key'},payload_hash:'fixture-payload-hash',operation_key:'fixture-key',preview:{status:'dry_run',no_effect:true},approval:null,outcome:null};

test('a no-effect draft preview cannot approve while live capability is disabled',async({page})=>{
 let previews=0;let writes=0;
 await page.route('**/api/**',async route=>{
  const path=new URL(route.request().url()).pathname;let data:unknown=[];
  if(path==='/api/reviewer/session')data={reviewer:true};
  if(path==='/api/internal/dashboard')data={questions:[],knowledge:[],pulses:[pulse],review_count:3,capabilities:{}};
  if(path==='/api/internal/workspace')data={status:'connected',document_configured:false,recipients_configured:true,live_effects_enabled:false,authorization:{connected:false,dry_run:true,docs_append_enabled:false,gmail_draft_enabled:false}};
  if(path==='/api/internal/effects' && route.request().method()==='POST'){previews++;expect(route.request().postDataJSON()).toEqual({kind:'gmail_draft',artifact_kind:'pulse',artifact_id:pulse.id,artifact_version:1,separator:'blank_line'});data=effect;}
  if(path.endsWith('/decisions')||path.endsWith('/dispatch'))writes++;
  await route.fulfill({json:data});
 });
 await page.goto('/reviewer');await page.getByRole('tab',{name:'Google previews',exact:true}).click();
 await expect(page.getByRole('button',{name:'Preview document update'})).toBeDisabled();await page.getByRole('button',{name:'Preview email draft'}).click();
 await expect(page.getByRole('heading',{name:'Exact action preview'})).toBeVisible();await expect(page.getByText('To: reviewer@example.com',{exact:true})).toBeVisible();
 await page.getByLabel('I reviewed this action’s exact destination, text, separator and source version.').check();await expect(page.getByRole('button',{name:'Approve this action'})).toBeDisabled();
 expect(previews).toBe(1);expect(writes).toBe(0);
});

test('ready action approval binds only the selected exact version and payload',async({page})=>{
 let decisions=0;let dispatches=0;
 await page.route('**/api/**',async route=>{
  const path=new URL(route.request().url()).pathname;let data:unknown=[];
  if(path==='/api/reviewer/session')data={reviewer:true};
  if(path==='/api/internal/dashboard')data={questions:[],knowledge:[],pulses:[pulse],review_count:3,capabilities:{}};
  if(path==='/api/internal/workspace')data={status:'connected',document_configured:true,recipients_configured:true,live_effects_enabled:true,authorization:{connected:true,dry_run:false,docs_append_enabled:true,gmail_draft_enabled:true,granted_scopes:["https://www.googleapis.com/auth/documents","https://www.googleapis.com/auth/gmail.compose"]}};
  if(path==='/api/internal/effects')data=[effect];
  if(path.endsWith('/decisions')){decisions++;expect(route.request().postDataJSON()).toEqual({version:1,payload_hash:effect.payload_hash,decision:'approve',exact_preview_reviewed:true});data={...effect,state:'approved'};}
  if(path.endsWith('/dispatch'))dispatches++;
  await route.fulfill({json:data});
 });
 await page.goto('/reviewer');await page.getByRole('tab',{name:'Google previews',exact:true}).click();await page.getByRole('button',{name:'Email draft · Version 1 · Preview ready'}).click();
 await expect(page.getByRole('button',{name:'Approve this action'})).toBeDisabled();await page.getByLabel('I reviewed this action’s exact destination, text, separator and source version.').check();
 await page.getByRole('button',{name:'Approve this action'}).click();await expect(page.getByRole('button',{name:'Approve this action'})).toBeDisabled();expect(decisions).toBe(1);expect(dispatches).toBe(0);
});

test('uncertain action offers reconciliation without another write',async({page})=>{
 let reconciles=0;let writes=0;
 await page.route('**/api/**',async route=>{
  const path=new URL(route.request().url()).pathname;let data:unknown=[];
  if(path==='/api/reviewer/session')data={reviewer:true};
  if(path==='/api/internal/dashboard')data={questions:[],knowledge:[],pulses:[pulse],review_count:3,capabilities:{}};
  if(path==='/api/internal/workspace')data={status:'connected',document_configured:false,recipients_configured:true,live_effects_enabled:false};
  if(path==='/api/internal/effects')data=[{...effect,state:'unknown'}];
  if(path.endsWith('/reconciliation')){reconciles++;data={...effect,state:'reconciliation_required'};}
  if(path.endsWith('/dispatch'))writes++;
  await route.fulfill({json:data});
 });
 await page.goto('/reviewer');await page.getByRole('tab',{name:'Google previews',exact:true}).click();await page.getByRole('button',{name:'Email draft · Version 1 · Outcome needs checking'}).click();
 await page.getByRole('button',{name:'Check outcome without writing'}).click();expect(reconciles).toBe(1);expect(writes).toBe(0);await expect(page.getByRole('button',{name:'Approve this action'})).toBeDisabled();
});
