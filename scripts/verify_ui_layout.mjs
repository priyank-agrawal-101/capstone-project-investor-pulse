/** Read-only P4.2 viewport/screenshot checks; no submission or reviewer writes. */
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { resolve, dirname } from 'node:path';
import { mkdirSync, writeFileSync } from 'node:fs';
const require=createRequire(new URL('../frontend/package.json',import.meta.url));
const {chromium}=require('@playwright/test');
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const [name,origin='http://localhost:3000']=process.argv.slice(2);
if(!/^[a-z0-9][a-z0-9-]{1,80}$/.test(name||'') || !/^http:\/\/(localhost|127\.0\.0\.1):\d+$/.test(origin))throw new Error('Use a new output name and local app origin');
const output=resolve(root,'data/evals',name);mkdirSync(output);const browser=await chromium.launch();const results=[];
try{
 for(const [mode,width,height,zoom] of [['desktop',1440,1000,1],['mobile',320,800,1],['zoom',1440,1000,2]]){
  const page=await browser.newPage({viewport:{width,height},reducedMotion:'reduce'});let errors=[];page.on('pageerror',error=>errors.push(error.name));
  for(const [screen,path] of [['home','/'],['chat','/chat'],['learn','/learn'],['pulse','/pulse'],['support','/groww-support'],['about','/about'],['reviewer','/reviewer']]){
   await page.goto(origin+path);await page.waitForTimeout(350);
   if(zoom===2)await page.evaluate(()=>document.documentElement.style.zoom='2');
   const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth);
   const h1=await page.getByRole('heading',{level:1}).count();
   await page.screenshot({path:resolve(output,screen+'-'+mode+'.png'),fullPage:true});
   results.push({screen,mode,overflow,h1,pageErrors:errors.length});errors=[];
  }
  await page.close();
 }
 writeFileSync(resolve(output,'layout-checks.json'),JSON.stringify({scope:'Actual public pages and reviewer login; desktop, 320px, CSS 200% zoom; reduced motion',origin,checks:results},null,2)+'\n');
 const failed=results.filter(row=>row.overflow||row.h1!==1||row.pageErrors);
 console.log(JSON.stringify({screens:results.length,failed:failed.length,output:name}));if(failed.length)process.exitCode=1;
}finally{await browser.close();}
