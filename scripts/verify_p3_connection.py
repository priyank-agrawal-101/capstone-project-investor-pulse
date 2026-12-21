"""Finish exact approved P3 actions and verify reuse/recovery without external effects."""
import argparse
from datetime import datetime, timedelta
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'backend/src'),str(ROOT/'scripts')]
from complete_p3_live import Backend,write_new
from investorpulse.corpus import Corpus
from investorpulse.domain import EvidenceRetirement
from investorpulse.store import Store
from investorpulse.weekly import Weekly
from investorpulse.explainers import Explainers
from investorpulse.provider import ModelGateway,ProviderConfig


def approve(output, packet, *, pulse_approved, explainers_approved):
    backend=Backend();result={'human_decision':'Exact-version review explicitly confirmed by the user in this session.'}
    if explainers_approved:
        result['activations']=[]
        for candidate in packet['explainers']:
            request={'version':candidate['version'],'artifact_hash':candidate['artifact_hash'],'sources_reviewed':True,'excerpt_reviewed':True}
            value=backend.ok('/internal/explainers/'+candidate['id']+'/activation','POST',request)
            assert value['status']=='active'
            result['activations'].append({'id':value['id'],'version':value['version'],'artifact_hash':value['artifact_hash']})
    if pulse_approved:
        pulse=packet['pulse'];request={'version':pulse['version'],'payload_hash':pulse['payload_hash'],'quotes_reviewed':True,'public_reuse_reviewed':True}
        value=backend.ok('/internal/pulses/'+pulse['id']+'/publication','POST',request)
        assert value['status']=='published'; public=backend.ok('/pulses/'+pulse['id'],reviewer=False)
        assert not {'review_ids','payload_hash','failed_batches'} & public.keys() and all(isinstance(q,str) for q in public['quotes'])
        result['public_projection']=public
    write_new(output/'human-actions.json',result)
    print(json.dumps({'approved_pulse':pulse_approved,'activated_explainers':len(result.get('activations',[]))}),flush=True)


def reuse(output,packet):
    backend=Backend();candidate=next(c for c in packet['explainers'] if c['canonical_key'].startswith('support:'))
    payload={'text':'Explain UPI AutoPay for SIP payments.','key':str(uuid.uuid4())}
    q=backend.ok('/questions','POST',payload,reviewer=False)
    assert backend.ok('/questions','POST',payload,reviewer=False)['id']==q['id']
    for _ in range(80):
        q=backend.ok('/questions/'+q['id'],reviewer=False)
        if q['status']!='queued':break
        time.sleep(.2)
    trace=backend.ok('/internal/questions/'+q['id']+'/trace')
    assert q['reply'] and q['reply']['text']==candidate['excerpt'] and q['origin']=='investor'
    assert trace['checked_artifacts'][-1]['family']=='approved-reuse-v1' and trace['run']['used']['calls']==0
    for _ in range(2): assert backend.ok('/questions/'+q['id'],reviewer=False)['id'] == q['id']
    assert backend.ok('/questions/'+q['id'],reviewer=False)['reply']['text']==candidate['excerpt']
    write_new(output/'actual-reuse.json',{'question_id':q['id'],'origin':q['origin'],'family':'approved-reuse-v1','model_calls':0,
               'excerpt_id':candidate['id'],'excerpt_version':candidate['version'],'source_urls':[s['url'] for s in candidate['sources']],
               'reads_retry':'same question, no generation'})
    # Retire only an isolated copy; keep the reviewed live corpus available to the user.
    with TemporaryDirectory(prefix='investorpulse-p3-retirement-') as temp:
        path=Path(temp)/'app.sqlite'
        with sqlite3.connect('file:'+str(ROOT/'.local/app.sqlite')+'?mode=ro',uri=True) as source,sqlite3.connect(path) as target:source.backup(target)
        corpus=Corpus(Store(path),ROOT/'data/research');service=Explainers(corpus,ModelGateway(ProviderConfig()))
        dependency=next(s for s in candidate['sources'] if s['id'] not in candidate['excerpt_source_ids'])
        c=corpus.versions.preview(dependency['id'])
        corpus.versions.retire(dependency['id'],EvidenceRetirement(candidate_hash=c['candidate_hash'],reason='superseded'))
        assert candidate['id'] not in {c.id for c in service.public()}
        from investorpulse.questions import Questions
        assert Questions(corpus.store,corpus).get(q['id']).reply is None
        write_new(output/'stale-withholding.json',{'scope':'isolated copy of actual activated source/answer state','retired_dependency':dependency['id'],
                        'active_excerpt_withheld':True,'saved_reuse_withheld':True,'live_corpus_changed':False})
    print(json.dumps({'actual_reuse':'approved-reuse-v1','model_calls':0,'stale_withholding':'passed in isolated copy'}),flush=True)


def schedule(output,packet,*,before_approval=False):
    backend=Backend();week=packet['pulse']['week']
    # Use the real scheduler/worker with deterministic processing; the live weekly-role run is separately recorded.
    imports=backend.ok('/internal/review-imports');id=next(i['id'] for i in imports if i['source_sha256']=='de0f248331adb1d4e97a9d08eac08b27e55f4366ec7ad33aa51a99353f1f7534')
    request={'enabled':True,'first_week':week,'import_ids':[id],'mode':'baseline'}
    backend.ok('/internal/weekly-schedule','POST',request)
    cursor=datetime.strptime(week,'%Y-%m-%d').replace(tzinfo=__import__('zoneinfo').ZoneInfo('Asia/Kolkata'));now=datetime.now(cursor.tzinfo);due_weeks=[]
    for _ in range(12):
        if cursor+timedelta(days=7,hours=9)>now:break
        due_weeks.append(cursor.date().isoformat());cursor+=timedelta(days=7)
    expected=None
    for _ in range(100):
        with sqlite3.connect('file:'+str(ROOT/'.local/app.sqlite')+'?mode=ro',uri=True) as db:
            rows=list(db.execute('SELECT week,run_id FROM weekly_due ORDER BY week'))
        if all(w in {r[0] for r in rows} for w in due_weeks): expected=[r for r in rows if r[0] in due_weeks];break
        time.sleep(.2)
    if not expected:raise RuntimeError('Scheduler has not yet recovered due keys; inspect before enqueueing again.')
    backend.ok('/internal/weekly-schedule','POST',request|{'enabled':False})
    runs=[backend.wait(id) for _,id in expected]
    assert all(r['state']=='completed' and r['pulse_id'] for r in runs)
    first=next(r for r in runs if r['week']==week);draft=backend.ok('/internal/pulses/'+first['pulse_id'])
    assert draft['total']==830 and draft['status']=='draft'
    # Manual request and recovered scheduled request resolve to one pinned run identity.
    manual=backend.ok('/internal/weekly-runs','POST',{'week':week,'import_ids':[id],'mode':'baseline'})
    assert manual['id']==first['id']
    published=backend.ok('/pulses',reviewer=False)
    if not before_approval: assert next(p for p in published if p['week']==week)['id']==packet['pulse']['id']
    write_new(output/('scheduled-before-approval.json' if before_approval else 'scheduled-recovery.json'),{'due_keys':[{'week':w,'run_id':id} for w,id in expected],
          'states':[r['state'] for r in runs],'headline_total':draft['total'],'manual_matches_scheduled':True,
          'prior_published_preserved':not before_approval,'model_calls':0,'schedule_disabled_after_acceptance':True})
    print(json.dumps({'scheduled_recovery':'passed','due_keys':len(expected),'manual_same_identity':True,'publication_check_pending':before_approval}),flush=True)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output-name',required=True)
    parser.add_argument('--stage',choices=['approve','reuse','schedule'],required=True)
    parser.add_argument('--before-approval',action='store_true');parser.add_argument('--pulse-approved',action='store_true');parser.add_argument('--explainers-approved',action='store_true')
    args=parser.parse_args();output=ROOT/'data/evals'/args.output_name
    if not output.is_dir():parser.error('Use the existing named acceptance directory; each stage creates a new evidence file.')
    packet=json.loads((ROOT/'.local/p3-exact-review-package.json').read_text())
    if args.stage=='approve':approve(output,packet,pulse_approved=args.pulse_approved,explainers_approved=args.explainers_approved)
    elif args.stage=='reuse':reuse(output,packet)
    else:schedule(output,packet,before_approval=args.before_approval)


if __name__=='__main__':main()
