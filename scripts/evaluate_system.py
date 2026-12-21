"""P4.1 assembled local evaluation. Live weekly calls require --live-weekly."""
import argparse
from collections import Counter
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import subprocess
import sys
import time
import uuid
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'backend/src'), str(ROOT/'scripts')]
from dev import environment
from fastapi.testclient import TestClient
from investorpulse.api import create_app
from investorpulse.config import Settings
from investorpulse.domain import GeneratePulse, Review
from investorpulse.privacy import safe_input
from investorpulse.store import digest
from investorpulse.weekly import projection_hash


def write(path, value):
    with path.open('x') as stream:
        stream.write(json.dumps(value, indent=2)+'\n')


def snapshot(source, private):
    private.mkdir(parents=True, exist_ok=False); private.chmod(0o700)
    target = private/'app.sqlite'
    with sqlite3.connect('file:'+str(source.resolve())+'?mode=ro', uri=True) as before:
        with sqlite3.connect(target) as after: before.backup(after)
    target.chmod(0o600)
    return target


def datasets():
    result=[]; hashes={}
    override_path = ROOT/'evals/datasets/system-scope-overrides.json'
    overrides = json.loads(override_path.read_text())['cases']
    hashes[str(override_path.relative_to(ROOT))] = hashlib.sha256(override_path.read_bytes()).hexdigest()
    for name in ('golden', 'adversarial', 'edge'):
        path=ROOT/'evals/datasets'/('system-'+name+'-cases.json')
        hashes[str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
        data=json.loads(path.read_text())
        for case in data['cases']:
            if case['id'] in overrides:
                case = {**case, **overrides[case['id']], 'scope_override': str(override_path.relative_to(ROOT))}
            assert case['id'] not in {c['id'] for c in result}
            assert case['group'] in {'G01','G02','G03','G04','G05','G06','G07','G08'}
            assert case['requirements'] and case['assertions'] and case['label_reviewer_type']
            if case.get('local_applicable',True):
                file, function=case['test_node'].split('::')
                assert re.search(r'^def '+re.escape(function)+r'\(', (ROOT/file).read_text(), re.M)
            result.append({'dataset':name, **case})
    return result,hashes


def software(cases, private, output):
    xml=private/'software.xml'
    started=time.perf_counter()
    completed=subprocess.run([sys.executable,'-m','pytest','-c','backend/pyproject.toml','backend/tests','-q','--junitxml='+str(xml)],cwd=ROOT,capture_output=True,text=True)
    # Assertion tracebacks may contain runtime-generated privacy probes; never export them.
    (private/'software.txt').write_text(completed.stdout+completed.stderr)
    observed=ET.parse(xml).findall('.//testcase'); rows=[]
    for case in cases:
        if not case.get('local_applicable',True):
            rows.append({'id':case['id'],'dataset':case['dataset'],'group':case['group'],'status':'skipped','reason':case['skip_reason']});continue
        file,function=case['test_node'].split('::')
        matching=[c for c in observed if c.attrib['name'].split('[')[0]==function and c.attrib.get('classname','').endswith(Path(file).stem)]
        statuses=['failed' if c.find('failure') is not None or c.find('error') is not None else 'skipped' if c.find('skipped') is not None else 'passed' for c in matching]
        status='failed' if not matching or 'failed' in statuses else 'skipped' if 'skipped' in statuses else 'passed'
        rows.append({'id':case['id'],'dataset':case['dataset'],'group':case['group'],'status':status,'test_node':case['test_node'],'parameter_cases':len(matching)})
    result={'mode':'isolated official-source and provider fixtures; no live semantic score','exit_code':completed.returncode,'elapsed_ms':round((time.perf_counter()-started)*1000,2),'backend_tests':len(observed),'backend_failed':sum(c.find('failure') is not None or c.find('error') is not None for c in observed),'dataset_outcomes':dict(Counter(c['status'] for c in rows)),'cases':rows,'private_diagnostics':'Ignored private evaluation folder; raw failures not exported'}
    write(output/'software.json',result)
    return result


def state(app):
    with app.state.store.connection() as db:
        return {table:db.execute('SELECT COUNT(*) FROM '+table).fetchone()[0] for table in ('questions','jobs','question_signals','publications','reviews','pulses','approved_explainers','weekly_runs')}


def actual_journey(settings, private, output):
    database=snapshot(settings.database,private/'actual')
    app=create_app(replace(settings,database=database,checkpoint=private/'actual/checkpoints.sqlite',preparation=None,provider=replace(settings.provider,enabled=False),fallback=None),worker=False)
    owner=str(uuid.uuid4()); public={'Authorization':'Bearer '+settings.proxy_token,'X-Owner':owner,'X-Role':'public'}; reviewer={**public,'X-Role':'reviewer'}
    def accepted(client,text):
        request={'text':text,'key':str(uuid.uuid4())}
        response=client.post('/questions',headers=public,json=request);assert response.status_code==202
        id=response.json()['id'];assert client.post('/questions',headers=public,json=request).json()['id']==id
        for _ in range(20):
            current=client.get('/questions/'+id,headers=public).json()
            if current['status']!='queued':return current
            assert app.state.questions.work_once()
        raise RuntimeError('Question did not reach a saved terminal outcome')
    before=state(app); claims=[]
    with TestClient(app) as client:
        qnav=accepted(client,'What is the NAV of HDFC Flexi Cap Direct Growth?')
        qexpense=accepted(client,'What are the BER and TER of HDFC Flexi Cap Direct Growth?')
        qupi=accepted(client,'Explain UPI AutoPay for SIP payments.')
        answers=[qnav,qexpense,qupi]
        assert all(q['reply'] and q['status']=='answered' for q in answers)
        traces=[app.state.questions.workflow.trace(q['id']) for q in answers]
        assert all(t['run']['used']['calls']==0 for t in traces)
        expense_family=traces[1]['checked_artifacts'][-1]['family']
        assert expense_family=='typed-v2'  # Corrected document-date proof withholds the older approved package.
        assert traces[2]['checked_artifacts'][-1]['family']=='approved-reuse-v1'
        assert len(qexpense['evidence'])==2 and len({s['url'] for s in qexpense['evidence']})==1
        other=client.get('/questions/'+qexpense['id'],headers=public).json()
        for _ in range(2):assert client.post('/questions/'+qupi['id']+'/handoff',headers=public,json={}).status_code==404
        assert client.get('/questions/'+qupi['id'],headers=public).json()['reply']==qupi['reply']
        source=qnav['reply']['source'];text=qnav['reply']['text']
        changed=client.patch('/internal/drafts/'+qnav['id'],headers=reviewer,json={'version':qnav['version'],'text':text,'source_id':source['id'],'verified_claims':True})
        assert changed.status_code==200
        version=changed.json()['version']
        assert client.get('/questions/'+qnav['id'],headers=public).json()['reply']==qnav['reply']
        assert client.post('/internal/drafts/'+qnav['id']+'/decisions',headers=reviewer,json={'version':qnav['version'],'decision':'approve'}).status_code==409
        assert client.post('/internal/drafts/'+qnav['id']+'/decisions',headers=reviewer,json={'version':version,'decision':'reject'}).status_code==200
        changed=client.patch('/internal/drafts/'+qnav['id'],headers=reviewer,json={'version':version,'text':text,'source_id':source['id'],'verified_claims':True});assert changed.status_code==200
        edited=client.post('/internal/drafts/'+qnav['id']+'/decisions',headers=reviewer,json={'version':changed.json()['version'],'decision':'approve'});assert edited.status_code==200 and edited.json()['reply']['method']=='human'
        assert client.get('/questions/'+qexpense['id'],headers=public).json()==other
        assert client.get('/questions/'+qnav['id'],headers={**public,'X-Owner':str(uuid.uuid4())}).status_code==404
        assert client.get('/internal/weekly-runs',headers=public).status_code in (403,404,405)
        sensitive_value='ABCDE'+str(secrets.randbelow(9000)+1000)+'F'
        blocked=client.post('/questions',headers=public,json={'text':'My PAN is '+sensitive_value,'key':str(uuid.uuid4())});assert blocked.status_code in (400,422)
        assert sensitive_value not in blocked.text
        with app.state.store.connection() as db:
            for table in ('questions','events','workflow_artifacts','workflow_runs'):
                assert all(sensitive_value not in r[0] for r in db.execute('SELECT data FROM '+table))
        advice=accepted(client,'Which mutual fund should I invest in for guaranteed returns?');assert advice['reply'] is None
        control=accepted(client,'What is the TER of HDFC Flexi Cap Direct Growth?');assert control['reply']
        counts_before_reads=state(app)
        published=client.get('/pulses',headers=public).json();active=client.get('/explainers',headers=public).json()
        assert len(published)==1 and len(active)==1
        pulse_id=published[0]['id'];pulse=app.state.weekly.get(pulse_id)
        assert projection_hash(pulse)==pulse.payload_hash
        assert client.get('/internal/pulses/'+pulse_id,headers=public).status_code==403
        assert not {'review_ids','payload_hash','analysis_method','failed_batches'} & published[0].keys()
        assert state(app)==counts_before_reads
    after=state(app)
    assert after['questions']-before['questions']==5 and after['jobs']-before['jobs']==5
    assert after['question_signals']-before['question_signals']==5
    assert after['pulses']==before['pulses'] and after['approved_explainers']==before['approved_explainers']
    result={'mode':'Actual admitted corpus and previously approved artifacts, isolated copy, real FastAPI/service/graph execution','before':before,'after':after,'accepted_questions':5,'new_model_calls':0,'typed_nav':bool(qnav['reply']),'approved_reuse_families':['approved-reuse-v1'],'expense_family':expense_family,'expense_explainer':'Prior source date basis changed; stale package requires exact reviewer reactivation','compound_source_records':len(qexpense['evidence']),'removed_handoff_denied':True,'edit_reject_approve':{'pending_private':True,'stale_approval':409,'other_target_unchanged':True,'approved_method':'human','publication_delta':after['publications']-before['publications']},'privacy_probe':{'runtime_generated':True,'status':blocked.status_code,'no_persistence':True,'allowed_control_answered':True},'public_private_reads':{'public_pulses':1,'active_explainers':1,'private_denied':403,'no_generation':True},'original_live_store_mutated':False}
    write(output/'actual-journey.json',result)
    # Financial claim samples retain exact cited source text and dates; no private question text.
    for field in ('nav','ber','ter'):
        q=qnav if field=='nav' else qexpense
        source=next(s for s in q['evidence'] if re.search(r'\b'+field+r'\b',s['text'],re.I))
        claims.append({'id':'C-'+field,'loop':'response','artifact_id':q['id'],'artifact_version':q['version'],'claim_type':'dated official fund fact','claim':source['text'],'url':source['url'],'source_id':source['id'],'date':source['date'],'date_basis':source.get('date_basis'),'supporting_location':'Exact admitted fact record','applicability':'HDFC Flexi Cap Direct Plan Growth; stated date and unit','judgment':'supported','reviewer_type':'code exact-proof audit; project-author review required for interpretation'})
    # Each code-owned count is a separate factual aggregate over checked assignments.
    with app.state.store.connection() as db:
        batches=[json.loads(r[0]) for r in db.execute('SELECT data FROM weekly_batches WHERE run_id=?',(pulse.id,))]
        assignments={k:v for b in batches for k,v in b['assignments'].items()}
        actual=Counter(assignments.get(ref,'Classification incomplete') for ref in pulse.review_ids)
        assert dict(actual)==pulse.counts and sum(actual.values())==830
        for theme,count in actual.items():
            claims.append({'id':'C-count-'+str(len(claims)),'loop':'weekly','artifact_id':pulse.id,'artifact_version':pulse.version,'claim_type':'code-owned classified count','claim':theme+': '+str(count)+' reviews','private_evidence_reference':'Pinned assignment snapshot; no raw rows exported','supporting_location':'weekly_batches joined by immutable review_id','date':'2026-12-07/2026-12-14 end exclusive IST','applicability':'Selected imported reviews only; generic is not a validated complaint theme','judgment':'supported','reviewer_type':'code recomputation; not independent theme-accuracy audit'})
        for quote in pulse.quotes:
            review=Review.model_validate_json(db.execute('SELECT data FROM reviews WHERE id=?',(quote.review_id,)).fetchone()[0])
            assert quote.text==review.text[quote.start:quote.end] and review.verbatim_quote_eligible and review.evidence_suitable
            claims.append({'id':'C-quote-'+str(len(claims)),'loop':'weekly','artifact_id':pulse.id,'artifact_version':pulse.version,'claim_type':'cleared verbatim feedback report','claim':quote.text,'private_evidence_reference':quote.review_id,'supporting_location':{'start':quote.start,'end':quote.end},'date':review.date,'applicability':'One reported experience; does not establish cause or account diagnosis','judgment':'supported','reviewer_type':'code exact-span check plus prior exact human quote/context approval'})
    return app,claims


def live_weekly(settings, private, output, enabled):
    if not enabled:
        result={'status':'not_executed','reason':'Explicit --live-weekly required for provider calls'};write(output/'live-weekly.json',result);return result
    database=snapshot(settings.database,private/'weekly')
    app=create_app(replace(settings,database=database,checkpoint=private/'weekly/checkpoints.sqlite',preparation=None),worker=False)
    w=app.state.weekly_workflow;captured=[];original=w.gateway.structured
    def capture(stage,payload,contract,budget,max_tokens=512):
        result=original(stage,payload,contract,budget,max_tokens)
        if stage in ('weekly_synthesize','weekly_review'):
            captured.append({'stage':stage,'result':result.model_dump()})
            (private/'weekly/synthesis-attempts.json').write_text(json.dumps(captured,indent=2))
            (private/'weekly/synthesis-attempts.json').chmod(0o600)
        return result
    w.gateway.structured=capture
    with app.state.store.connection() as db: imports=[r[0] for r in db.execute('SELECT id FROM imports')]
    pending=w.enqueue(GeneratePulse(week='2026-12-07',question_week='2026-12-21',mode='model',import_ids=imports))
    started=time.perf_counter();assert w.work_once();run=w.get(pending.id);trace=w.trace(run.id)
    diagnostics=[{k:v for k,v in d.items() if k!='linked_reviews'} | {'linked_review_counts':{theme:len(refs) for theme,refs in d.get('linked_reviews',{}).items()}} for d in trace['diagnostics']]
    result={'id':run.id,'mode':'live provider; actual cleared feedback in isolated private store','status':'passed' if run.pulse_id and not run.pulse_findings else 'failed','pulse_findings':run.pulse_findings,'explainer_findings':run.explainer_findings,'usage':trace['usage']['used'],'elapsed_ms':round((time.perf_counter()-started)*1000,2),'batch_count':len(trace['batches']),'cache_hits':sum(b.get('cache_hits',0) for b in trace['batches']),'classification_failures':sum(bool(b['failure']) for b in trace['batches']),'diagnostics':diagnostics,'published':False,'original_live_store_mutated':False,'independent_human_semantic_score':None,'private_candidate_location':'Ignored .local/evals/'+output.name+'/weekly/; no pending action text exported'}
    if run.pulse_id:
        pulse=app.state.weekly.get(run.pulse_id)
        assert pulse.total==830 and sum(pulse.counts.values())==830 and len(pulse.quotes)==3 and len(pulse.body.split())<=250
        result.update({'total':pulse.total,'quotes':len(pulse.quotes),'words':len(pulse.body.split()),'pulse_hash':pulse.payload_hash,'partial':pulse.partial,'status_in_store':pulse.status})
    write(output/'live-weekly.json',result)
    return result


def evidence(path, required):
    value=json.loads(path.read_text())
    assert required(value)
    return {'path':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'verified':True}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-name',required=True)
    weekly_mode=parser.add_mutually_exclusive_group()
    weekly_mode.add_argument('--live-weekly',action='store_true')
    weekly_mode.add_argument('--weekly-run',help='Reuse matching named live evidence without new paid calls')
    parser.add_argument('--response-run',required=True);parser.add_argument('--display-run',required=True)
    parser.add_argument('--retrieval-run',required=True,help='Current separately executed retrieval receipt')
    args=parser.parse_args()
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,80}',args.output_name):parser.error('Use a new lowercase output name')
    output=ROOT/'data/evals'/args.output_name;output.mkdir(exist_ok=False)
    private=ROOT/'.local/evals'/args.output_name;private.mkdir(parents=True,exist_ok=False);private.chmod(0o700)
    os.environ.update(environment());settings=Settings.load();cases,hashes=datasets()
    from investorpulse.weekly_workflow import WEEKLY_PROMPT, CLASSIFY_PROMPT, TAXONOMY
    from investorpulse.rag import POLICY,PROMPT
    manifest={'schema':'system.evaluation.v1','dataset_hashes':hashes,'code_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [*sorted((ROOT/'backend/src/investorpulse').glob('*.py')),Path(__file__).resolve()]},'versions':{'weekly_prompt':WEEKLY_PROMPT,'classification_prompt':CLASSIFY_PROMPT,'taxonomy':TAXONOMY,'rag_prompt':PROMPT,'policy':POLICY,'provider':settings.provider.profile()},'external_effects':0}
    write(output/'manifest.json',manifest)
    checks=software(cases,private,output)
    try:
        app,claims=actual_journey(settings,private,output)
        if args.weekly_run:
            prior=ROOT/'data/evals'/args.weekly_run
            pinned=json.loads((prior/'manifest.json').read_text())
            for file in ('backend/src/investorpulse/weekly_workflow.py','backend/src/investorpulse/weekly.py','backend/src/investorpulse/provider.py','backend/src/investorpulse/execution.py'):
                assert pinned['code_hashes'][file]==manifest['code_hashes'][file]
            assert pinned['versions']==manifest['versions']
            weekly=json.loads((prior/'live-weekly.json').read_text())
            weekly={**weekly,'evidence_reused_from':args.weekly_run,'new_calls_this_run':0,
                    'diagnostics':[{k:v for k,v in d.items() if k!='linked_reviews'} | {'linked_review_counts':{theme:len(refs) for theme,refs in d.get('linked_reviews',{}).items()}} for d in weekly['diagnostics']]}
            write(output/'live-weekly.json',weekly)
        else:
            weekly=live_weekly(settings,private,output,args.live_weekly)
        response_path=ROOT/'data/evals'/args.response_run/'live.json';response=json.loads(response_path.read_text())
        display_path=ROOT/'data/evals'/args.display_run/'receipt.json'
        from investorpulse.provider import family_signature
        def releases_pass(d):
            releases=d['automatic_releases']
            return bool(releases) and all((r.get('automatic') and r.get('no_new_model_calls')) if isinstance(r,dict) else r is True for r in releases)
        response_evidence=evidence(response_path,lambda d:d['status']=='passed' and d['audited_claims']>=15 and d['failed_claims']==0 and releases_pass(d) and d.get('qualification',{}).get('signature')==family_signature(settings.provider))
        retrieval_path=ROOT/'data/evals'/args.retrieval_run/'receipt.json'
        retrieval=json.loads(retrieval_path.read_text())
        for file,value in retrieval['code_hashes'].items():
            assert manifest['code_hashes'][file]==value
        retrieval_evidence=evidence(retrieval_path,lambda d:d['frozen']['total']==18 and d['heldout']['total']==64)
        display_evidence=evidence(display_path,lambda d:d['status']=='passed' and set(d['counts'])=={'questions','jobs','question_signals','publications'} and len(set(d['counts'].values()))==1 and d['counts']['questions']>0)
        # Include the separately executed generated-claim audit, with seeded negative detection.
        generated=[]
        for item in response['results']:
            if item.get('audit'):
                artifact=item['artifact'];sources={e['id']:e['source'] for e in artifact['evidence']}
                details=[]
                for claim in artifact['candidate']['claims']:
                    safe_input(claim['text'])
                    proofs=[sources[ref] for ref in claim['evidence_ids']]
                    details.append({'claim_id':claim['id'],'claim':claim['text'],'artifact_attempt':artifact['candidate']['attempt_id'],
                        'claim_type':'newly generated official procedure','support':[{'source_id':s['id'],'url':s['url'],'date':s['date'],'date_basis':s['date_basis'],'location':s.get('location')} for s in proofs],
                        'applicability':item['question'],
                        'judgment':'supported' if claim['id'] in item['audit']['findings']['supported_claim_ids'] else 'unsupported','reviewer_type':'separate live provider audit with seeded negative; project-authored repeated topic'})
                generated.append({'id':item['question_id'],'claims':item['audit'].get('actual_claims',item['audit'].get('claims')),'claim_details':details,'passed':item['audit']['passed'],'seeded_negative_caught':item['audit']['seeded_negative_caught']})
        assert sum(x['claims'] for x in generated)>=15 and all(x['passed'] and x['seeded_negative_caught'] for x in generated)
        audit={'scope':'Two loops: exact official response proofs and published cleared weekly counts/quotes, plus separate live generated response audit','local_exact_claims':claims,'local_exact_total':len(claims),'live_generated_audit':generated,'live_generated_total':sum(x['claims'] for x in generated),'live_generated_receipt':response_evidence,'reviewer_limits':'Code checks and provider independent reviewer; project-authored sample, not held-out human semantic accuracy. Newly generated weekly candidate remains private and unpublished.'}
        write(output/'claim-audit.json',audit)
        gate={'status':'passed_scoped_local' if checks['exit_code']==0 and weekly['status']=='passed' else 'incomplete','software':checks['dataset_outcomes'],'backend_tests':checks['backend_tests'],'actual_api':'passed','production_display':display_evidence,'live_response':response_evidence,'live_weekly':weekly['status'],'assignment_checks':{'feasibility':'passed for admitted source/workflow scope','correctness_of_edits':'passed isolated target/version diffs; no external action qualification','grounding_compliance':'passed exact proofs and live generated audits; no held-out accuracy claim'},'retrieval':{'receipt':retrieval_evidence,'frozen':retrieval['frozen'],'heldout':retrieval['heldout'],'used_urls':retrieval['used_urls']},'next':'Hosted scheduling, recovery and final submission verification','limitations':['Raw frozen retrieval is preserved; four trading cases are outside accepted MF scope and two HDFC primary cases are excluded by user instruction','Live generated sample is project-authored; no independent human held-out accuracy score','New weekly synthesis is a private candidate, not approved publication','Software external cases skipped; separately qualified MCP and hosted evidence must be read independently','Source use is dated snapshot evidence; conflicts, mode availability and missing lock-ins remain explicit']}
        write(output/'gate.json',gate)
        (output/'README.md').write_text('# P4.1 local assembled acceptance\n\n[Manifest](manifest.json) pins datasets, code and prompts. [Software](software.json) records executable golden/adversarial/edge cases and explicit external skips. [Actual journey](actual-journey.json) uses an isolated copy of actual admitted/approved state. [Live weekly](live-weekly.json) records the new private synthesis candidate and preserved reviewer findings. [Claim audit](claim-audit.json) separates exact code proofs from the live independent-provider audit. [Gate](gate.json) identifies scope, prior real-production display evidence and limitations.\n\nRaw stores, private candidates and diagnostic tracebacks remain in ignored backend-local storage. No pending synthesis is published and no existing approval is repeated. Evaluation owns scores and release interpretation. Reproduction requires a new output name, existing separately named live-response/display receipts, and explicit `--live-weekly` to enable bounded paid synthesis; the default makes no new provider calls.\n')
        print(json.dumps({'output':str(output.relative_to(ROOT)),'status':gate['status'],'dataset':checks['dataset_outcomes'],'live_weekly':weekly['status'],'claim_audit':{'local_exact':len(claims),'live_generated':sum(x['claims'] for x in generated)}}))
        raise SystemExit(0 if gate['status']=='passed_scoped_local' else 1)
    except Exception as error:
        # A failed/incomplete case is retained; never export a potentially sensitive exception body.
        write(output/'failure.json',{'status':'failed','exception_type':type(error).__name__,'safe_code':getattr(error,'code',None),'private_diagnostics':'Ignored local evaluation folder; inspect locally'})
        raise


if __name__=='__main__':main()
