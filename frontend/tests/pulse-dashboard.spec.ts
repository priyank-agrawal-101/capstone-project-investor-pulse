import {test,expect} from '@playwright/test';
import type {PublicPulse} from '../src/lib/api';
const current:PublicPulse={id:'fixture-current',week:'2026-12-07',end:'2026-12-14',version:1,total:10,counts:{'App experience':4,'Payments & SIPs':2,'Generic / unclassified':3,'Classification incomplete':1},classified:9,themes:[{name:'App experience',count:4,action:'Inspect the reported loading issue.'},{name:'Payments & SIPs',count:2,action:'Review the reported payment status.'}],quotes:['A labelled published quote.','Another labelled published quote.'],signals:[{title:'UPI overview',count:5,origin:'reviewer_validation',week:'2026-12-21'}],partial:true,body:'Labelled exact published fixture summary.',published_at:'2026-12-21T00:00:00Z'};

test('dashboard separates processing coverage, topic counts and validation signals without private reads',async({page})=>{
 const requests:string[]=[];page.on('request',r=>{if(r.url().includes('/api/'))requests.push(r.method()+' '+new URL(r.url()).pathname);});
 await page.route('**/api/**',route=>route.fulfill({json:new URL(route.request().url()).pathname==='/api/pulses'?[current]:[]}));
 await page.goto('/pulse');
 await expect(page.locator('.pulse-metric').filter({has:page.getByRole('heading',{name:'Reviews included',exact:true})}).locator('strong')).toHaveText('10');
 await expect(page.locator('.pulse-metric').filter({has:page.getByRole('heading',{name:'Reviews linked to topics',exact:true})}).locator('strong')).toHaveText('6');
 await expect(page.getByText('60.0% of included reviews',{exact:true})).toBeVisible();await expect(page.getByText('90.0% · includes generic labels',{exact:true})).toBeVisible();
 await expect(page.getByText('3 · 30.0%',{exact:true})).toBeVisible();await expect(page.getByText('1 · 10.0%',{exact:true})).toBeVisible();
 await expect(page.getByText('5 reviewer-validation submissions in shown groups',{exact:true})).toBeVisible();await expect(page.getByText(/Question week 2026-12-21/)).toBeVisible();
 await page.getByRole('tab',{name:'Weekly report',exact:true}).click();await expect(page.getByText(current.body,{exact:true})).not.toBeVisible();await page.getByText('Read the reviewed summary',{exact:true}).click();await expect(page.getByText(current.body,{exact:true})).toBeVisible();
 expect(requests.every(r=>r.startsWith('GET ')&&!r.includes('/internal/'))).toBeTruthy();
});

test('single published week has an honest trend state and week switches reset the view',async({page})=>{
 let weeks=[current];await page.route('**/api/**',route=>route.fulfill({json:new URL(route.request().url()).pathname==='/api/pulses'?weeks:[]}));
 await page.goto('/pulse');await page.getByRole('tab',{name:'Trends',exact:true}).click();await expect(page.getByText(/Only one published week/)).toBeVisible();
 weeks=[current,{...current,id:'fixture-previous',week:'2026-11-30',end:'2026-12-07',total:8,counts:{'App experience':5,'Generic / unclassified':3},classified:8}];
 await page.reload();await page.getByRole('tab',{name:'Weekly report',exact:true}).click();await page.getByRole('button',{name:/2026-11-30/}).click();
 await expect(page.getByRole('tab',{name:'Overview',exact:true})).toHaveAttribute('aria-selected','true');await expect(page.getByRole('heading',{name:'Week of 2026-11-30'})).toBeVisible();
 await page.getByRole('tab',{name:'Trends',exact:true}).click();await expect(page.getByText('8 reviews',{exact:true})).toBeVisible();await expect(page.getByText('10 reviews',{exact:true})).toBeVisible();await expect(page.getByText(/Only one published week/)).toHaveCount(0);
});

test('missing count metadata and zero-review reports do not invent topic shares',async({page})=>{
 let pulse={...current,counts:{}};await page.route('**/api/**',route=>route.fulfill({json:new URL(route.request().url()).pathname==='/api/pulses'?[pulse]:[]}));
 await page.goto('/pulse');await expect(page.locator('.pulse-metric').filter({has:page.getByRole('heading',{name:'Reviews linked to topics',exact:true})}).locator('strong')).toHaveText('—');
 await expect(page.getByText('Verified count breakdown unavailable',{exact:true})).toBeVisible();
 pulse={...pulse,total:0,classified:0,themes:[],quotes:[],signals:[]};await page.reload();await expect(page.getByText('No reviews were assigned to a topic in this report.',{exact:true})).toBeVisible();
 expect(await page.locator('body').innerText()).not.toMatch(/NaN|Infinity/);
});

test('dashboard keyboard tabs and 320px layout preserve the selected report',async({page})=>{
 await page.setViewportSize({width:320,height:800});await page.emulateMedia({reducedMotion:'reduce'});await page.route('**/api/**',route=>route.fulfill({json:new URL(route.request().url()).pathname==='/api/pulses'?[current]:[]}));
 await page.goto('/pulse');const tab=page.getByRole('tab',{name:'Overview',exact:true});await tab.focus();await tab.press('End');await expect(page.getByRole('tab',{name:'Trends',exact:true})).toBeFocused();
 await page.getByRole('tab',{name:'Trends',exact:true}).press('Home');await expect(tab).toBeFocused();await expect(page.getByRole('heading',{name:'Week of 2026-12-07'})).toBeVisible();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();
});
