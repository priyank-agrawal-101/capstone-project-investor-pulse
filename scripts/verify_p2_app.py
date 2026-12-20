"""Real frontend/backend P2 journeys with isolated records and the verified provider profile."""
import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend/src'))
from dev import environment
from evaluate_p2 import isolate
from investorpulse.api import create_app
from investorpulse.config import Settings
import uvicorn


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True);args=parser.parse_args()
    import re
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',args.output_name):parser.error('Use a simple new output name.')
    output=ROOT/'data/evals'/args.output_name;output.mkdir(parents=True,exist_ok=False)
    env=environment();os.environ.update(env);settings=Settings.load()
    if not settings.provider.ready or not settings.provider.generated_qualified:raise RuntimeError('Verify and qualify the primary provider before this live journey.')
    with TemporaryDirectory(prefix='investorpulse-p2-browser-') as temp:
        directory=Path(temp);corpus,identity=isolate(settings.database,directory)
        settings=replace(settings,database=corpus.store.path,checkpoint=directory/'checkpoints.sqlite')
        app=create_app(settings);server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=8021,log_level='critical',access_log=False))
        thread=threading.Thread(target=server.run,daemon=True);thread.start()
        for _ in range(100):
            if server.started:break
            time.sleep(.1)
        frontend_env={k:v for k,v in env.items() if not k.startswith(('AZURE_OPENAI_','GROQ_','OPENAI_'))}
        frontend_env.update(INVESTORPULSE_BACKEND_URL='http://127.0.0.1:8021',INVESTORPULSE_DIST_DIR='.next-p2-journey')
        code=r'''
import { chromium } from 'playwright';
const browser=await chromium.launch();
const context=await browser.newContext();const page=await context.newPage();
const origin='http://localhost:3001';
let submits=0;page.on('request',request=>{if(request.url().endsWith('/api/questions')&&request.method()==='POST')submits++;});
await page.goto(origin);
await page.getByRole('textbox',{name:'Your question'}).fill('What is the expense ratio of HDFC Flexi Cap Direct Growth?');
await page.getByRole('button',{name:'Ask',exact:true}).click();
await page.waitForURL(/\/chat\//);
try { await page.locator('.answer').waitFor({timeout:20000}); } catch(error) { process.stderr.write(JSON.stringify({url:page.url(),body:await page.locator('body').innerText(),history:await (await page.request.get(origin+'/api/questions')).json()})); throw error; }
const first=(await (await page.request.get(origin+'/api/questions')).json())[0];
if(first.status!=='answered'||!first.reply.text.includes('BER')||!first.reply.text.includes('TER'))throw new Error('typed journey failed');
await page.reload();await page.locator('.answer').waitFor();
await page.getByRole('button',{name:'Connect with Human'}).click();
await page.getByRole('button',{name:'Human help requested'}).waitFor();
if(submits!==1)throw new Error('reload/handoff duplicated submission');
const other=await browser.newContext();const denied=await other.request.get(origin+'/api/questions/'+first.id);
if(denied.status()!==404)throw new Error('owner boundary failed');await other.close();
await page.goto(origin);
await page.getByRole('textbox',{name:'Your question'}).fill('Briefly summarize how UPI AutoPay works for Mutual Fund SIP payments on Groww.');
await page.getByRole('button',{name:'Ask',exact:true}).click();await page.waitForURL(/\/chat\//);
try { await page.locator('.answer').waitFor({timeout:20000}); } catch(error) { process.stderr.write(JSON.stringify({url:page.url(),body:await page.locator('body').innerText(),history:await (await page.request.get(origin+'/api/questions')).json()})); throw error; }
const rows=await (await page.request.get(origin+'/api/questions')).json();
const generated=rows.find(q=>q.id!==first.id);
if(!generated.reply||generated.status!=='answered'||generated.reply.method!=='automatic')throw new Error('generated journey failed');
if(submits!==2||rows.length!==2)throw new Error('saved question count failed');
await page.reload();await page.locator('.answer').waitFor();
await page.screenshot({path:process.env.INVESTORPULSE_JOURNEY_SCREENSHOT,fullPage:true});
const privateRead=await page.request.get(origin+'/api/internal/questions/'+generated.id+'/trace');
if(privateRead.status()!==401)throw new Error('private trace boundary failed');
process.stdout.write(JSON.stringify({typed_id:first.id,generated_id:generated.id,submissions:submits,owner_denial:denied.status(),private_trace_denial:privateRead.status(),generated_reply:generated.reply.text}));
await browser.close();
'''
        frontend_env['INVESTORPULSE_JOURNEY_SCREENSHOT']=str(output/'generated-answer.png')
        with (output/'frontend.log').open('w') as log:
            frontend=subprocess.Popen(['npm','run','dev','--','--port','3001'],cwd=ROOT/'frontend',env=frontend_env,stdout=log,stderr=subprocess.STDOUT)
            try:
                for _ in range(100):
                    try:
                        with urllib.request.urlopen('http://localhost:3001',timeout=2):break
                    except OSError:time.sleep(.2)
                result=subprocess.run(['node','--input-type=module','-'],input=code,text=True,cwd=ROOT/'frontend',env=frontend_env,capture_output=True,timeout=120)
                if result.returncode:
                    failure={'status':'failed','code':'browser_journey','error':result.stderr,'scope':'isolated labelled frontend/backend journey', 'questions':[json.loads(r['data']) for r in app.state.store.items('questions')], 'jobs':[]}
                    with app.state.store.connection() as db:failure['jobs']=[dict(r) for r in db.execute('SELECT state,fence FROM jobs')]
                    failure['traces']=[app.state.questions.workflow.trace(q['id']) for q in failure['questions']]
                    (output/'failure.json').write_text(json.dumps(failure,indent=2)+'\n')
                    raise RuntimeError('Browser journey failed; inspect its labelled local result.')
                browser=json.loads(result.stdout)
                trace=app.state.questions.workflow.trace(browser['generated_id'])
                with app.state.store.connection() as db:
                    counts={name:db.execute('SELECT COUNT(*) FROM '+name).fetchone()[0] for name in ('questions','jobs','question_signals','publications')}
                receipt={'status':'passed','corpus':identity,'scope':'real Next.js proxy + FastAPI managed worker + Azure generation/review; isolated questions/checkpoints, shared account ledger',
                         'browser':browser,'counts':counts,'generated_trace':trace,'model_calls':trace['run']['used']['calls'],'private_seed_imported':False,'external_effects':0}
                (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
                print(json.dumps({'status':'passed','submissions':browser['submissions'],'model_calls':receipt['model_calls'],'counts':counts}))
            finally:
                frontend.terminate();frontend.wait(timeout=10);server.should_exit=True;thread.join(timeout=10)


if __name__=='__main__':main()
