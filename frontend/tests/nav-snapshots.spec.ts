import {test,expect} from '@playwright/test';
import type {Knowledge,Source} from '../src/lib/api';
const source:Source={id:'fixture-nav',url:'https://portal.amfiindia.com/spages/NAVAll.txt',date:'2026-12-18',checked_at:'2026-12-20T12:00:00Z',text:'Labelled NAV fixture',date_basis:'effective',unit:'INR'};
function fund(id:string,title:string,value:string,proof:Source=source):Knowledge{return {id,kind:'fund',title,topic:'nav',text:'Labelled fixture',source:proof,active:true,facts:{nav:value},field_sources:{nav:proof}};}
const items=[fund('old','Groww Earlier Direct Growth','9999',{...source,date:'2026-12-17'}),fund('groww','Groww Example Direct Growth','14.5017'),fund('hdfc','HDFC Example Direct Growth','23.2500')];

test('homepage uses latest dated evidence across houses and keeps exact precision without creating questions',async({page})=>{
 const writes:string[]=[];page.on('request',r=>{if(r.url().includes('/api/')&&r.method()!=='GET')writes.push(r.url());});
 await page.route('**/api/**',route=>route.fulfill({json:new URL(route.request().url()).pathname==='/api/knowledge'?items:[]}));
 await page.goto('/');const panel=page.getByRole('complementary',{name:'Reviewed NAV snapshots'});
 await expect(panel.locator('article')).toHaveCount(2);await expect(panel.getByText('₹14.5017',{exact:true})).toBeVisible();await expect(panel.getByText('₹23.2500',{exact:true})).toBeVisible();await expect(panel.getByText(/Earlier/)).toHaveCount(0);
 const focusBox=await page.locator('.hero-question-focus').boundingBox();const panelBox=await panel.boundingBox();expect(Math.abs(focusBox!.y-panelBox!.y)).toBeLessThan(2);
 await expect(panel.getByText('As of 2026-12-18 · Checked 2026-12-20',{exact:true})).toHaveCount(2);
 await expect(panel.getByRole('link',{name:/Official source/}).first()).toHaveAttribute('href',source.url);
 const navExample=page.getByRole('button',{name:'Latest reviewed NAV',exact:true});await navExample.click();
 await expect(page.getByRole('textbox',{name:'Your question'})).toHaveValue('What is the NAV of Groww Example Direct Growth?');
 await expect(page.getByRole('textbox',{name:'Your question'})).toBeFocused();
 await expect(panel.getByText('Dated snapshots · Not a live price feed',{exact:true})).toBeVisible();
 await panel.getByRole('link',{name:/Explore fund facts/}).click();await expect(page).toHaveURL(/\/learn$/);expect(writes).toEqual([]);
});

test('missing NAV proof, wrong units and snapshot dates omit cards while the question box stays usable',async({page})=>{
 const missing={...items[1],field_sources:{}};
 await page.route('**/api/**',route=>route.fulfill({json:[missing,fund('zero','Zero','0'),fund('unit','Wrong unit','12',{...source,unit:'percent'}),fund('date','Capture only','12',{...source,date_basis:'snapshot'})]}));
 await page.goto('/');await expect(page.getByRole('complementary',{name:'Reviewed NAV snapshots'})).toHaveCount(0);
 await expect(page.getByRole('button',{name:'Latest reviewed NAV',exact:true})).toHaveCount(0);
 const input=page.getByRole('textbox');await input.fill('What is exit load?');await expect(input).toHaveValue('What is exit load?');await expect(page.getByRole('button',{name:/Ask/})).toBeEnabled();
});

test('320px reduced-motion homepage keeps question first and NAV dates readable without overflow',async({page})=>{
 await page.setViewportSize({width:320,height:800});await page.emulateMedia({reducedMotion:'reduce'});
 await page.route('**/api/**',route=>route.fulfill({json:items}));await page.goto('/');
 const panel=page.getByRole('complementary',{name:'Reviewed NAV snapshots'});await expect(panel.locator('article')).toHaveCount(2);
 const input=await page.getByRole('textbox').boundingBox();const cards=await panel.boundingBox();expect(input!.y).toBeLessThan(cards!.y);
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();
});
