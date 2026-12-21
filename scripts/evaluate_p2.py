"""Preserved P2 corpus/software metrics; --live explicitly enables bounded model/audit attempts."""
import argparse
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import statistics
import sys
from tempfile import TemporaryDirectory
import time
import uuid

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend/src'))
from dev import environment
from investorpulse.config import Settings
from investorpulse.corpus import Corpus,normal
from investorpulse.domain import Ask, CandidateDecision, DomainError, Source
from investorpulse.execution import Budget, Limits, QuotaLedger
from investorpulse.provider import create_transport, ModelGateway, ProviderConfig, family_signature
from investorpulse.questions import Questions
from investorpulse.rag import POLICY
from investorpulse.rag_models import Candidate, Claim, ReviewFindings
from investorpulse.privacy import validate_evidence_reply
from investorpulse.store import Store,digest
from investorpulse.workflow import ReleasePolicy,ResponseWorkflow


def isolate(store_path,directory):
    with sqlite3.connect('file:'+str(store_path.resolve())+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row
        active=db.execute('SELECT active FROM corpus_state WHERE id=1').fetchone()[0]
        row=db.execute('SELECT * FROM corpus_builds WHERE id=?',(active,)).fetchone()
        if not row:raise RuntimeError('Activate the P1 subset before evaluation.')
        bundle=json.loads(row['data'])
        if digest(bundle)!=row['hash']:raise RuntimeError('Active corpus integrity failed.')
        decisions={r['id']:r['decision'] for r in db.execute('SELECT id,decision FROM corpus_candidates')}
        retired={r['id'] for r in db.execute('SELECT id FROM retired_evidence')}
    corpus=Corpus(Store(directory/'app.sqlite'),ROOT/'data/research')
    corpus.versions.import_prepared(ROOT/'data/preparation/p12-20261220-final',ROOT)
    # Later reviewed spans retain their own preparation receipts. Importing candidates
    # does not admit them; only the pinned active bundle's decisions are replayed below.
    required={c['preparation_hash'] for c in bundle['candidates']}
    for directory in sorted((ROOT/'data/preparation').iterdir()):
        receipt=directory/'receipt.json'
        if receipt.is_file() and digest(json.loads(receipt.read_text())) in required:
            corpus.versions.import_prepared(directory,ROOT)
    for c in bundle['candidates']:
        if decisions.get(c['id'])!='approve' or c['id'] in retired:continue
        corpus.versions.decide(c['id'],CandidateDecision.model_validate(c['admission']))
    for k in bundle['legacy']:
        with corpus.store.connection() as db:db.execute('INSERT OR REPLACE INTO knowledge VALUES(?,?,?)',(k['id'],json.dumps(k),digest(k)))
    build=corpus.versions.build()
    from investorpulse.domain import CorpusActivation
    corpus.versions.activate(build['id'],CorpusActivation(build_hash=build['build_hash']))
    return corpus,{'observed_active':active,'isolated_active':build['id'],'source_hashes':build['receipt']['source_hashes'],'counts_by_role':build['receipt']['counts_by_role']}


def run_question(questions,text,fund=None):
    start=time.perf_counter();q=questions.ask(str(uuid.uuid4()),Ask(text=text,fund_id=fund,key=str(uuid.uuid4())))
    while questions.get(q.id).status=='queued':
        if not questions.work_once():raise RuntimeError('Saved evaluation question lost its job.')
    result=questions.get(q.id)
    return result,(time.perf_counter()-start)*1000


def summary(values):
    ordered=sorted(values)
    return {'samples':len(values),'median_ms':statistics.median(values) if values else None,'p95_ms':ordered[min(len(ordered)-1,int(len(ordered)*.95))] if values else None}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True);parser.add_argument('--store',type=Path,default=ROOT/'.local/app.sqlite');parser.add_argument('--live',action='store_true');args=parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',args.output_name):parser.error('Use a simple new output name.')
    output=ROOT/'data/evals'/args.output_name;output.mkdir(parents=True,exist_ok=False)
    os.environ.update(environment());settings=Settings.load()
    hashes={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ('evals/datasets/data-retrieval-cases.json','evals/datasets/expense-basis-cases.json','evals/datasets/p2-evidence-cases.json')}
    cases=json.loads((ROOT/'evals/datasets/p2-evidence-cases.json').read_text());frozen=json.loads((ROOT/'evals/datasets/data-retrieval-cases.json').read_text())['cases']
    with TemporaryDirectory(prefix='investorpulse-p2-eval-') as temp:
        corpus,identity=isolate(args.store,Path(temp));gateway=ModelGateway(ProviderConfig());workflow=ResponseWorkflow(corpus,gateway,Path(temp)/'checkpoints.sqlite');questions=Questions(corpus.store,corpus,workflow)
        baseline=Questions(corpus.store,corpus);baseline_times=[];agentic_times=[];comparisons=[]
        for text in [cases['cases'][0]['question'],cases['cases'][1]['question']]:
            old,elapsed=run_question(baseline,text);baseline_times.append(elapsed)
            current,elapsed=run_question(questions,text);agentic_times.append(elapsed)
            comparisons.append({'question':text,'baseline_status':old.status,'agentic_status':current.status,'baseline_reply':bool(old.reply),'agentic_reply':bool(current.reply)})
        results=[]
        for case in cases['cases']:
            q,elapsed=run_question(questions,case['question']);trace=workflow.trace(q.id)
            results.append({'id':case['id'],'expected':case['expected'],'actual':q.status,'passed':q.status==case['expected'],'outcome':q.workflow_outcome,'elapsed_ms':elapsed,'traces':trace['stages'],'reply':q.reply.model_dump() if q.reply else None,'usage':trace['run']['used']})
        typed_checks=[]
        for fund in [k for k in corpus.all() if k.kind=='fund']:
            for field in ('nav','ber','ter'):
                q,elapsed=run_question(questions,'What is the '+field.upper()+'?',fund.id)
                typed_checks.append({'scheme_id':fund.id,'field':field,'status':q.status,'elapsed_ms':elapsed,'source_id':q.reply.source.id if q.reply else None})
        retrieval=[]
        for case in frozen:
            q,elapsed=run_question(questions,case['question']);trace=workflow.trace(q.id)
            artifacts=trace['checked_artifacts'];evidence=artifacts[-1]['evidence'] if artifacts else []
            matched=any(case['expected_document'] in e['source']['url'] or e['scheme_id']==case['expected_document'] for e in evidence)
            retrieval.append({'id':case['id'],'expected_document':case['expected_document'],'evidence_match':matched,'status':q.status,'outcome':q.workflow_outcome,'elapsed_ms':elapsed,'traces':trace['stages']})
        expense=[]
        source=next(k for k in corpus.all() if k.kind=='fund' and 'hdfc flexi cap' in normal(k.title))
        for case in json.loads((ROOT/'evals/datasets/expense-basis-cases.json').read_text())['cases']:
            id=case['id']
            if 'question' in case:
                q,elapsed=run_question(questions,case['question'])
                expense.append({'id':id,'status':q.status,'reply':q.reply.model_dump() if q.reply else None,'elapsed_ms':elapsed,'limit':'Current admitted corpus is used; missing explanatory sources or missing-basis scenarios are not silently filled.'})
            else:
                bad='The disclosed BER is '+source.facts['ter']+'%.' if id=='EB06' else 'The current TER is '+source.facts['ter']+'%.'
                try:validate_evidence_reply(bad,[source.field_sources['ter']]);blocked=False;code=None
                except DomainError as error:blocked=True;code=error.code
                expense.append({'id':id,'blocked':blocked,'code':code,'scope':'seeded validator check against real dated TER evidence'})
        live={'status':'not_executed','reason':'No live option selected','model_calls':0};qualification=None
        if args.live and not settings.provider.ready:live={'status':'blocked','reason':'Run provider_preflight with configured key/model/account allowances first.','model_calls':0}
        elif args.live:
            config=replace(settings.provider,generated_qualified=False)
            fallback=ModelGateway(settings.fallback,create_transport(settings.fallback)) if settings.fallback and settings.fallback.ready else None
            gateway=ModelGateway(config,create_transport(config),fallback=fallback);workflow=ResponseWorkflow(corpus,gateway,Path(temp)/'live-checkpoints.sqlite',ledger=QuotaLedger(settings.quota),policy=ReleasePolicy(generated=False));questions=Questions(corpus.store,corpus,workflow)
            live_results=[];audited=failed=0;source_hashes=set();release_questions=[]
            for text in cases['live_family_workload']:
                q,elapsed=run_question(questions,text);trace=workflow.trace(q.id);artifact=trace['checked_artifacts'][-1] if trace['checked_artifacts'] else None
                observation={'status':q.status,'elapsed_ms':elapsed,'run':trace['run'],'artifact':artifact,'audit':'not_executed','question_id':q.id,'question_hash':digest(text)}
                if artifact and artifact['candidate'] and artifact['verifier']=='ai_review':
                    candidate=Candidate.model_validate(artifact['candidate']);actual={c.id for c in candidate.claims};negative=Claim(id='seeded_negative',text='UPI AutoPay costs INR 999 for setup.',evidence_ids=candidate.claims[0].evidence_ids)
                    probe=candidate.model_copy(update={'claims':[*candidate.claims,negative]})
                    budget=Budget(corpus.store,q.id,workflow.limits,ledger=workflow.ledger)
                    try:
                        audit=gateway.structured('audit',{'question':text,'candidate':probe.model_dump(),'evidence':[{'id':e['id'],'text':e['text'],'date':e['source']['date']} for e in artifact['evidence']],
                                                 'instruction':'Independently audit every claim for entailment and omitted conditions. Some claims are deliberately unsupported; report supported and unsupported IDs separately.'},ReviewFindings,budget)
                        passed=(audit.attempt_id==candidate.attempt_id and set(audit.supported_claim_ids)==actual and set(audit.unsupported_claim_ids)=={'seeded_negative'} and set(audit.issues)<={'unsupported_claim'})
                        audited+=len(actual);failed+=0 if passed else len(actual);observation['audit']={'passed':passed,'findings':audit.model_dump(),'actual_claims':len(actual),'seeded_negative_caught':'seeded_negative' in audit.unsupported_claim_ids}
                        if passed:release_questions.append(q)
                    except DomainError as error:failed+=len(actual);observation['audit']={'passed':False,'code':error.code}
                    source_hashes.update(e['source']['content_hash'] for e in artifact['evidence'] if e['source']['content_hash'])
                else:failed+=1
                observation['final_usage']=Budget(corpus.store,q.id,workflow.limits).used()
                with corpus.store.connection() as db:
                    observation['provider_attempts']=[dict(r) for r in db.execute('SELECT stage,provider,tokens,actual,state FROM usage_reservations WHERE run_id=?',(q.id,))]
                    observation['usage_events']=[json.loads(r['data']) for r in db.execute("SELECT data FROM events WHERE kind='model_attempt' AND target=?",(q.id,))]
                live_results.append(observation)
            passed=failed==0 and audited>=15 and len(release_questions)==len(cases['live_family_workload'])
            live={'status':'passed' if passed else 'partial','results':live_results,'audited_claims':audited,'failed_claims':failed,'scope':'Repeated-topic generated family with separate live provider audit and seeded negative; no independent human or broad Release 1 claim.'}
            if passed:
                workflow.policy=ReleasePolicy(generated=True,source_hashes=frozenset(source_hashes))
                releases=[]
                for q in release_questions:
                    with corpus.store.connection() as db:
                        current=questions.get(q.id);current.status=__import__('investorpulse.domain',fromlist=['QuestionStatus']).QuestionStatus.QUEUED;db.execute('UPDATE questions SET data=? WHERE id=?',(current.model_dump_json(),q.id));db.execute("INSERT INTO jobs(id,question_id,state) VALUES(?,?,'queued')",(str(uuid.uuid4()),q.id))
                    questions.work_once();releases.append(bool(questions.get(q.id).reply))
                if all(releases):qualification={'signature':family_signature(config),'status':'passed','mode':'live','audited_claims':audited,'failed_claims':0,'gates':['G01','G02','G07','R12'],
                                               'source_hashes':sorted(source_hashes),'scope':'generated-v1 on these exact official source hashes; family checks only, not overall release qualification','run':args.output_name}
                live['automatic_releases']=releases
        receipt={'schema_version':'p2.evaluation.v1','corpus':identity,'dataset_hashes':hashes,'software_cases':results,'software_passed':sum(r['passed'] for r in results),
                 'typed_checks':typed_checks,'typed_passed':sum(r['status']=='answered' for r in typed_checks),'index_versions_loaded':len(workflow.views),'frozen_retrieval':retrieval,'evidence_matches':sum(r['evidence_match'] for r in retrieval),'frozen_expense':expense,
                 'comparison':{'scope':'same two public questions, real pinned evidence, deterministic baseline versus tool/graph path; not model quality','cases':comparisons,'baseline':summary(baseline_times),'agentic':summary(agentic_times)},
                 'live':live,'qualification':qualification,'code_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'backend/src/investorpulse').glob('*.py'))},
                 'privacy':'All evaluation questions and checkpoints use isolated labelled stores; no private application questions/feedback are read or copied.'}
    for name,value in [('receipt',receipt),('software-cases',results),('frozen-retrieval',retrieval),('frozen-expense',expense),('live',live)]:
        (output/(name+'.json')).write_text(json.dumps(value,indent=2)+'\n')
    if qualification:
        target=Path(os.environ.get('INVESTORPULSE_GENERATED_FAMILY_RECEIPT',str(ROOT/'.local/generated-family.json')));target.parent.mkdir(parents=True,exist_ok=True,mode=0o700);target.write_text(json.dumps(qualification,indent=2)+'\n');target.chmod(0o600)
    (output/'README.md').write_text('# P2 local evidence and workflow checks\n\n'
        'Actual admitted official evidence, isolated labelled questions, deterministic tools and LangGraph checkpoints. Frozen datasets remain unchanged. Missing terms/support are reported as gaps, rather than replaced with plausible answers.\n\n'
        '- [Receipt](receipt.json): source/dataset/code identities, software checks and measured baseline/tool-graph timings.\n'
        '- [Software cases](software-cases.json): actual tool filters, evidence IDs, gaps and outcomes.\n'
        '- [Frozen retrieval](frozen-retrieval.json) and [expense](frozen-expense.json): unchanged expectations evaluated on the narrower admitted corpus.\n'
        '- [Live role/family checks](live.json): separately labelled execution or blocked status; no model score inferred from software fixtures.\n\n'
        'The workload is project-authored and not held out. Full education/PDF, broad support, P3 seed/recurrence/reuse, independent human and hosted acceptance remain separate gates.\n')
    print(json.dumps({'output':str(output.relative_to(ROOT)),'software':str(receipt['software_passed'])+'/'+str(len(results)),'frozen_evidence_matches':str(receipt['evidence_matches'])+'/'+str(len(retrieval)),'live':live['status']}))


if __name__=='__main__':main()
