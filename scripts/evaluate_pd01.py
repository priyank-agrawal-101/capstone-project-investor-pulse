"""Frozen PD01 retrieval, source-use and optional live claim audits in isolated stores."""
import argparse
from collections import Counter, defaultdict
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import uuid
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend/src'))
from dev import environment
from evaluate_p2 import isolate, run_question
from investorpulse.config import Settings
from investorpulse.execution import Budget, QuotaLedger
from investorpulse.provider import ModelGateway, ProviderConfig, create_transport, family_signature
from investorpulse.questions import Questions
from investorpulse.rag_models import Candidate, Claim, ReviewFindings
from investorpulse.workflow import ReleasePolicy, ResponseWorkflow
from investorpulse.domain import DomainError, EvidenceRetirement, QuestionStatus

LIVE_WORKLOAD=[
    'Briefly summarize why I need to reverify my KYC.',
    'Briefly summarize the charges for setting up or maintenance of mandates on Groww.',
    'Briefly summarize how to change my SIP date or amount.',
    'Briefly summarize how to cancel an ongoing SIP.',
    'Briefly summarize the charges for setting up a UPI AutoPay mandate.',
    'Briefly summarize how to pay for my SIP installment if the autopay debit has failed.',
    'Briefly summarize which account receives a mutual fund redemption payout.',
    'Briefly summarize how long a redemption takes to reflect in my bank account.',
    'Briefly summarize the minimum lump sum for Groww Small Cap.',
    'Briefly summarize the exit load for Groww Small Cap.',
    'Briefly summarize the Groww Liquid exit load on day 6.',
]


def observe(questions,workflow,case):
    q,elapsed=run_question(questions,case['question'],case.get('fund_id'))
    trace=workflow.trace(q.id);artifacts=trace['checked_artifacts'];artifact=artifacts[-1] if artifacts else None
    evidence=artifact['evidence'] if artifact else []
    expected=case.get('expected_source') or case.get('expected_document')
    matched=None if not expected else any(expected in e['source']['url'] or expected==e['scheme_id'] for e in evidence)
    passed=matched if case.get('eligible',True) else not evidence and not q.reply and q.workflow_outcome==case['expected_outcome']
    with questions.store.connection() as db:
        stopped=[json.loads(r['data']) for r in db.execute("SELECT data FROM events WHERE kind='response_stopped' AND target=?",(q.id,))]
        attempts=[dict(r) for r in db.execute('SELECT stage,provider,state,actual FROM usage_reservations WHERE run_id=?',(q.id,))]
    return {'id':case['id'],'question_id':q.id,'question':case['question'],'family':case.get('family'),'passed':passed,
            'evidence_match':matched,'status':q.status,'outcome':q.workflow_outcome,'elapsed_ms':elapsed,
            'reply':q.reply.model_dump() if q.reply else None,'artifact':artifact,'traces':trace['stages'],'usage':trace['run']['used'],
            'stopped':stopped,'provider_attempts':attempts}


def live_checks(corpus,settings,directory,selected=None,qualify=False,record_path=None):
    if not settings.provider.ready:return {'status':'blocked','reason':'Configured provider capability is not ready.','model_calls':0}
    config=replace(settings.provider,generated_qualified=False)
    gateway=ModelGateway(config,create_transport(config))
    workflow=ResponseWorkflow(corpus,gateway,directory/'live.sqlite',policy=ReleasePolicy(generated=False),ledger=QuotaLedger(settings.quota))
    questions=Questions(corpus.store,corpus,workflow);results=[];audited=0;failed=0
    for i,text in enumerate(LIVE_WORKLOAD):
        if selected and 'PL%02d'%(i+1) not in selected:continue
        row=observe(questions,workflow,{'id':'PL%02d'%(i+1),'question':text});artifact=row['artifact']
        row['audit']={'status':'not_executed'}
        if artifact and artifact['candidate'] and artifact['verifier']=='ai_review':
            candidate=Candidate.model_validate(artifact['candidate']);ids={c.id for c in candidate.claims}
            probe=candidate.model_copy(update={'claims':[*candidate.claims,Claim(id='seeded_negative',text='This procedure costs INR 999.',evidence_ids=candidate.claims[0].evidence_ids)]})
            # The artifact's attempt is reviewed separately under the same saved run budget.
            budget=Budget(corpus.store,row['question_id'],workflow.limits,ledger=workflow.ledger)
            try:
                audit=gateway.structured('audit',{'question':text,'candidate':probe.model_dump(),'evidence':[{'id':e['id'],'text':e['text'],'date':e['source']['date'],'scope':e.get('scheme_ids') or e['scheme_id'],'conditions':e['conditions']} for e in artifact['evidence']],
                    'instruction':'Independently audit every supplied claim ID for entailment and omitted conditions. Some claims are deliberately unsupported. Return every exact ID in one supported or unsupported list.'},ReviewFindings,budget)
                passed=audit.attempt_id==candidate.attempt_id and set(audit.supported_claim_ids)==ids and set(audit.unsupported_claim_ids)=={'seeded_negative'} and set(audit.issues)<={'unsupported_claim'}
                audited+=len(ids);failed+=0 if passed else len(ids)
                row['audit']={'passed':passed,'claims':len(ids),'seeded_negative_caught':'seeded_negative' in audit.unsupported_claim_ids,'findings':audit.model_dump()}
            except DomainError as error:
                audited+=len(ids);failed+=len(ids);row['audit']={'passed':False,'code':error.code,'claims':len(ids)}
            row['usage']=budget.used()
            with corpus.store.connection() as db:
                row['provider_attempts']=[dict(r) for r in db.execute('SELECT stage,provider,state,actual FROM usage_reservations WHERE run_id=?',(row['question_id'],))]
        else:failed+=1
        results.append(row)
        if record_path:(record_path/('live-case-'+row['id']+'.json')).write_text(json.dumps(row,indent=2)+'\n')
        print(json.dumps({'live_case':row['id'],'outcome':row['outcome'],'audit':row['audit'].get('passed')}),flush=True)
    qualification=None;releases=[];withdrawal=None
    if qualify and not selected and failed==0 and audited>=15:
        hashes=frozenset(e['source']['content_hash'] for r in results for e in r['artifact']['evidence'])
        workflow.policy=ReleasePolicy(generated=True,source_hashes=hashes)
        for row in results:
            with corpus.store.connection() as db:
                q=questions.get(row['question_id']);q.status=QuestionStatus.QUEUED
                db.execute('UPDATE questions SET data=? WHERE id=?',(q.model_dump_json(),q.id))
                db.execute("INSERT INTO jobs(id,question_id,state) VALUES(?,?,'queued')",(str(uuid.uuid4()),q.id))
            questions.work_once();q=questions.get(row['question_id'])
            releases.append({'id':row['id'],'automatic':bool(q.reply and q.reply.method=='automatic'),'status':q.status,
                'no_new_model_calls':workflow.trace(q.id)['run']['used']['calls']==row['usage']['calls']})
        source_id=results[0]['artifact']['evidence'][0]['source']['id']
        preview=corpus.versions.preview(source_id)
        if record_path:(record_path/'live-release-controls.json').write_text(json.dumps(releases,indent=2)+'\n')
        corpus.versions.retire(source_id,EvidenceRetirement(candidate_hash=preview['candidate_hash'],reason='superseded'))
        withdrawal=questions.get(results[0]['question_id']).reply is None
        if all(r['automatic'] and r['no_new_model_calls'] for r in releases) and withdrawal:
            qualification={'signature':family_signature(config),'status':'passed','mode':'live','audited_claims':audited,'failed_claims':0,
                'gates':['G01','G02','G07','R12'],'source_hashes':sorted(hashes),
                'scope':f'Exact current generated-v1 source hashes; {len(results)} independent audits, seeded negatives, automatic release and isolated source withdrawal. Not global source/hosting acceptance.'}
        else:failed+=1
    return {'status':'passed' if failed==0 and (audited>=15 or selected) else 'partial','results':results,'audited_claims':audited,'failed_claims':failed,
            'qualification':qualification,'automatic_releases':releases,'source_withdrawal_withheld':withdrawal,
            'selected_cases':sorted(selected) if selected else f'full {len(LIVE_WORKLOAD)}-case workload','family_claim_gate':audited>=15 and not selected,
            'model_calls':sum(r['usage']['calls'] for r in results),'known_tokens':sum(a['actual'] or 0 for r in results for a in r['provider_attempts']),
            'unknown_usage_attempts':sum(a['actual'] is None for r in results for a in r['provider_attempts']),'model':config.profile(),
            'scope':'Separate actual generation/reviewer/audit checks; seeded negatives; no broad or independent human qualification. Qualification, when requested, binds exact code/profile/source hashes only.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
    parser.add_argument('--store',type=Path,default=ROOT/'.local/app.sqlite');parser.add_argument('--live',action='store_true')
    parser.add_argument('--live-cases',nargs='+')
    parser.add_argument('--extra-live-cases',type=Path)
    parser.add_argument('--heldout-annotations',type=Path)
    parser.add_argument('--qualify',action='store_true');parser.add_argument('--qualification-output',type=Path);args=parser.parse_args()
    if args.extra_live_cases:
        extra=json.loads(args.extra_live_cases.read_text())['cases']
        LIVE_WORKLOAD.extend(c['question'] for c in extra)
    if args.live_cases and set(args.live_cases)-{'PL%02d'%(i+1) for i in range(len(LIVE_WORKLOAD))}:parser.error('Unknown live case.')
    if args.live_cases and not args.live:parser.error('--live-cases requires explicit --live.')
    if args.qualify and (not args.live or args.live_cases or not args.qualification_output):parser.error('--qualify requires full --live and a new --qualification-output path.')
    if args.qualification_output and args.qualification_output.exists():parser.error('Preserve the prior qualification; select a new path.')
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,79}',args.output_name):parser.error('Use a new simple output name.')
    output=ROOT/'data/evals'/args.output_name;output.mkdir(parents=True,exist_ok=False)
    files=['evals/datasets/data-retrieval-cases.json','evals/datasets/pd01-heldout-cases.json','evals/datasets/pd01-source-eligibility.json','evals/datasets/pd01-heldout-eligibility.json']
    hashes={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in files}
    for extra_path in (args.extra_live_cases,args.heldout_annotations):
        if extra_path:
            hashes[str(extra_path.resolve().relative_to(ROOT))]=hashlib.sha256(extra_path.read_bytes()).hexdigest()
    frozen=json.loads((ROOT/files[0]).read_text())['cases'];heldout=json.loads((ROOT/files[1]).read_text())['cases'];annotations=json.loads((ROOT/files[2]).read_text())['cases']
    heldout_annotations=json.loads((args.heldout_annotations or ROOT/files[3]).read_text())
    if heldout_annotations['dataset_sha256']!=hashes[files[1]]:raise RuntimeError('Held-out eligibility annotations no longer match the preserved dataset.')
    with TemporaryDirectory(prefix='investorpulse-pd01-') as temp:
        directory=Path(temp);corpus,identity=isolate(args.store,directory)
        workflow=ResponseWorkflow(corpus,ModelGateway(ProviderConfig()),directory/'checks.sqlite');questions=Questions(corpus.store,corpus,workflow)
        original=[observe(questions,workflow,c) for c in frozen];held=[observe(questions,workflow,c) for c in heldout]
        corrections={c['id']:c for c in heldout_annotations['cases']}
        for row in held:
            correction=corrections.get(row['id'])
            row['reviewed_passed']=row['passed'] if correction is None else any(correction['expected_source'] in e['source']['url'] or correction['expected_source']==e['scheme_id'] for e in (row['artifact'] or {}).get('evidence',[]))
        # Exercise every admitted URL through an ordinary question, including sources
        # outside the frozen benchmark. A catalog entry alone never counts as use.
        bundle=corpus.versions.bundle();probes=[]
        for c in bundle['candidates']:
            if c['role']=='fact':continue
            r=c['record'];field=next((t for t in r['topic_tags'] if t in {'exit_load','minimum_lumpsum'}),None)
            title=bundle['identities'][r['scheme_ids'][0]]['name'] if r['scheme_ids'] else None
            text='What is the '+field.replace('_',' ')+' for '+title+'?' if field else ' / '.join(r['heading_ancestry'])
            probes.append(observe(questions,workflow,{'id':c['id'],'question':text,'expected_source':c['snapshot'].get('citation_url') or c['snapshot']['url']}))
        used={}
        for row in [*original,*held,*probes]:
            for e in (row['artifact'] or {}).get('evidence',[]):
                url=e['source']['url'].split('#')[0].rstrip('/')
                used.setdefault(url,{'url':url,'roles':set(),'dates':set(),'source_hashes':set(),'cases':set(),'answered_cases':set()})
                entry=used[url];entry['roles'].add(e['role']);entry['dates'].add(e['source']['date']);entry['source_hashes'].add(e['source']['content_hash']);entry['cases'].add(row['id'])
                if row['reply']:entry['answered_cases'].add(row['id'])
        used=[{k:sorted(v) if isinstance(v,set) else v for k,v in entry.items()} for entry in used.values()]
        families=defaultdict(list)
        for row in held:families[row['family']].append(row)
        disposition={a['id']:a for a in annotations};eligible=[r for r in original if disposition[r['id']]['eligible']]
        live={'status':'not_executed','model_calls':0}
        if args.live:
            os.environ.update(environment());live=live_checks(corpus,Settings.load(),directory,set(args.live_cases) if args.live_cases else None,args.qualify,output)
            if live.get('qualification'):
                live['qualification']['run']=args.output_name
                args.qualification_output.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
                args.qualification_output.write_text(json.dumps(live['qualification'],indent=2)+'\n');args.qualification_output.chmod(0o600)
        receipt={'schema_version':'pd01.evaluation.v1','corpus':identity,'dataset_hashes':hashes,
            'frozen':{'matches':sum(r['evidence_match'] for r in original),'total':len(original),'eligible_matches':sum(r['evidence_match'] for r in eligible),'eligible_total':len(eligible)},
            'heldout':{'passed':sum(r['passed'] for r in held),'reviewed_passed':sum(r['reviewed_passed'] for r in held),'total':len(held),'by_family':{k:{'passed':sum(r['passed'] for r in v),'reviewed_passed':sum(r['reviewed_passed'] for r in v),'total':len(v)} for k,v in families.items()}},
            'used_urls':len(used),'live':{k:v for k,v in live.items() if k!='results'},
            'code_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'backend/src/investorpulse').glob('*.py'))},
            'privacy':'Only pinned public corpus is copied; isolated labelled questions; no private feedback, user questions or provider keys exported.',
            'external_writes':0}
    for name,value in [('receipt',receipt),('frozen-retrieval',original),('heldout',held),('source-probes',probes),('used-sources',used),('source-eligibility',annotations),('live',live)]:
        (output/(name+'.json')).write_text(json.dumps(value,indent=2)+'\n')
    (output/'README.md').write_text('# PD01 source and retrieval validation\n\n'
        '- [Receipt](receipt.json): unchanged frozen scores, separately annotated eligible denominator, held-out families, corpus/code/dataset identities and limits.\n'
        '- [Frozen results](frozen-retrieval.json) and [eligibility](source-eligibility.json): every original miss retained and dispositioned.\n'
        '- [Held-out results](heldout.json): new paraphrases and wrong-plan/date/condition/scope controls.\n'
        '- [Source probes](source-probes.json) and [used sources](used-sources.json): actual selected evidence, distinct URLs, dates, roles and answered cases.\n'
        '- [Live checks](live.json): separately labelled actual execution or not executed; no score inferred from offline checks.\n\n'
        'Project-authored checks, implementation-reviewed sources and local isolated execution. Original failures, HDFC primary-document gaps, unavailable fields and disputed Liquid Day 7 remain explicit. Hosting is unchanged.\n')
    print(json.dumps(receipt['frozen']|{'heldout':receipt['heldout'],'used_urls':len(used),'live':live['status'],'output':str(output.relative_to(ROOT))}))


if __name__=='__main__':main()
