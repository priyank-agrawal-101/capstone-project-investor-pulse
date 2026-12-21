"""Protected local P3 acceptance with real cleared feedback and official evidence."""
import argparse
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'backend/src'), str(ROOT/'scripts')]
from dev import environment
from investorpulse.weekly import IST


class Backend:
    def __init__(self):
        self.env = environment(); self.owner = str(uuid.uuid4())
    def call(self, path, method='GET', data=None, *, reviewer=True):
        request = urllib.request.Request('http://127.0.0.1:8020'+path, method=method,
            data=json.dumps(data).encode() if data is not None else None,
            headers={'Authorization':'Bearer '+self.env['INVESTORPULSE_PROXY_TOKEN'], 'X-Owner':self.owner,
                     'X-Role':'reviewer' if reviewer else 'public', 'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(request,timeout=20) as response: return response.status,json.load(response)
        except urllib.error.HTTPError as error:
            return error.code,json.load(error)
    def ok(self,path,method='GET',data=None,**options):
        status,value = self.call(path,method,data,**options)
        if status not in (200,202): raise RuntimeError('Protected API stopped: '+str(status)+' '+value.get('code','unknown'))
        return value
    def wait(self,id):
        for _ in range(180):
            run = self.ok('/internal/weekly-runs/'+id)
            if run['state'] not in {'queued','running'}: return run
            time.sleep(2)
        raise RuntimeError('Saved weekly run remains pending; inspect its receipt before another enqueue.')


def write_new(path,value):
    with path.open('x') as stream: stream.write(json.dumps(value,indent=2)+'\n')


def prepare(output, resume=None):
    backend = Backend()
    backend.ok('/readyz')
    if resume is not None:
        prior=ROOT/'data/evals'/resume
        imported=json.loads((prior/'feedback-import.json').read_text())['receipt']
        seed=json.loads((prior/'feedback-import.json').read_text())['clearance']
        controlled=json.loads((prior/'controlled-questions.json').read_text());question_week=controlled['question_week']
        write_new(output/'resumed-inputs.json',{'prior_run':resume,'import_id':imported['id'],'controlled_question_ids':[r['id'] for r in controlled['records']],
                      'new_submissions':0,'reason':'New compact classifier prompt identity; original failed run and usage preserved.'})
    else:
        ids=['p3-expenses-context-2714598aa960c7c75b621e89','p3-autopay-definition-2a19ca6a4accccf5814eec38']
        decisions=[]
        for id in ids:
            preview = backend.ok('/internal/corpus/candidates/'+id)
            decision = {'candidate_hash':preview['candidate_hash'],'decision':'approve','role':preview['candidate']['role'],
                        'currency':'dated' if preview['candidate']['record'].get('document_date') else 'snapshot',
                        'reviewed':True,'reviewer':'implementation_review'}
            backend.ok('/internal/corpus/candidates/'+id+'/decision','POST',decision)
            decisions.append({'id':id,'candidate_hash':preview['candidate_hash'],'reviewer':'implementation_review',
                              'source':preview['candidate']['snapshot']['citation_url']})
        prior = backend.ok('/internal/corpus/builds')['active']; build = backend.ok('/internal/corpus/builds','POST',{})
        backend.ok('/internal/corpus/builds/'+build['id']+'/activation','POST',{'build_hash':build['build_hash'],'expected_active':prior})
        write_new(output/'source-admission.json',{'decisions':decisions,'previous_active':prior,'active':build['id'],'receipt':build['receipt']})
        private = ROOT/'data/private/p3-20261221-cleared-seed-final'
        seed = json.loads((private/'receipt.json').read_text()); csv = (private/'reviewed.csv').read_text()
        request={'csv':csv,'privacy_reviewed':True,'reuse_reviewed':True,'source_ref':seed['source_ref'],
                 'source_sha256':seed['source_sha256'],'source_count':seed['records'],'week':seed['week']['start'],
                 'expected_sha256':seed['import_sha256'],'expected_count':seed['records']}
        assert backend.call('/internal/review-imports','POST',request,reviewer=False)[0]==403
        assert backend.call('/internal/review-imports','POST',request|{'expected_sha256':'0'*64})[0]==409
        imported=backend.ok('/internal/review-imports','POST',request)
        assert imported['accepted']==830 and imported['excluded']==0 and imported['rows']==830
        assert backend.ok('/internal/review-imports','POST',request)==imported
        write_new(output/'feedback-import.json',{'receipt':imported,'clearance':seed,'denial':403,'wrong_hash':409,'duplicate':'same receipt'})
        funds=backend.ok('/funds',reviewer=False)
        fund=next(f for f in funds if 'hdfc flexi cap' in f['title'].lower())
        questions=[('expense',t) for t in [
            'What is the expense ratio for HDFC Flexi Cap Direct Growth?',
            'What are the BER and TER for HDFC Flexi Cap Direct Growth?',
            'Show the base expense ratio and total expense ratio for HDFC Flexi Cap Direct Growth.',
            'Explain the BER and TER for HDFC Flexi Cap Direct Growth.',
            'What are the base expense and total expense figures for HDFC Flexi Cap Direct Growth?']]
        questions += [('autopay',t) for t in [
            'What is UPI AutoPay?', 'How does UPI AutoPay work for mutual fund SIP payments on Groww?',
            'Explain UPI AutoPay for SIP payments.', 'What is the meaning of UPI AutoPay for mutual fund SIP payments?',
            'How does UPI AutoPay work?']]
        records=[]
        for kind,text in questions:
            payload={'text':text,'fund_id':fund['id'] if kind=='expense' else None,'key':str(uuid.uuid4())}
            q=backend.ok('/questions','POST',payload)
            assert backend.ok('/questions','POST',payload)['id']==q['id']
            for _ in range(80):
                q=backend.ok('/questions/'+q['id'])
                if q['status']!='queued': break
                time.sleep(.2)
            assert q['status']=='answered' and q['reply'] and q['origin']=='reviewer_validation', q['workflow_outcome']
            records.append({'id':q['id'],'key':q['signal_key'],'kind':kind,'created_at':q['created_at'],'origin':q['origin']})
        assert len({r['key'] for r in records})==2
        qid=records[0]['id'];first=backend.ok('/questions/'+qid)
        assert backend.ok('/questions/'+qid)['id']==first['id']
        current=datetime.now(IST); question_week=(current-timedelta(days=current.weekday())).date().isoformat()
        write_new(output/'controlled-questions.json',{'source':'Reviewer validation submissions, not organic investor usage. Accepted times are real, not backdated.',
                   'question_week':question_week,'records':records,'duplicate_and_reads':'no new question'})
    request={'week':seed['week']['start'],'question_week':question_week,'import_ids':[imported['id']],'mode':'model'}
    enqueued=backend.ok('/internal/weekly-runs','POST',request)
    assert backend.ok('/internal/weekly-runs','POST',request)['id']==enqueued['id']
    write_new(output/'enqueue.json',{'request':request,'run_id':enqueued['id'],'replay':'same pinned identity'})
    print(json.dumps({'stage':'enqueued','run_id':enqueued['id'],'imported':830,'controlled_submissions':10,'new_submissions':0 if resume else 10}),flush=True)
    run=backend.wait(enqueued['id']); write_new(output/'weekly-outcome.json',run)
    if not run['pulse_id']:
        source_run=run
        run=backend.ok('/internal/weekly-runs/'+run['id']+'/reviewable-draft','POST',{})
        write_new(output/'reviewable-fallback.json',{'source_run':source_run,'derived_run':run,'notice':'Rejected generated synthesis is not used; full checked live assignments and deterministic neutral actions form an explicitly partial human-review draft.'})
    pulse=backend.ok('/internal/pulses/'+run['pulse_id'])
    assert pulse['total']==830 and sum(pulse['counts'].values())==830
    assert len(pulse['signals'])==2 and all(s['count']==5 and s['week']==question_week and s['origin']=='reviewer_validation' for s in pulse['signals'])
    candidates=[backend.ok('/internal/explainers/'+id) for id in run['explainer_ids']]
    if len(candidates)!=2: raise RuntimeError('One official explainer branch needs more evidence; preserve its independent outcome.')
    evidence=backend.ok('/internal/weekly-runs/'+run['id']+'/evidence')
    contexts=[next(r for r in evidence if r['id']==q['review_id']) for q in pulse['quotes']]
    packet={'pulse':pulse,'quote_contexts':contexts,'explainers':candidates,'review_notice':'Source use was cleared separately. These exact public/activation versions still need the user’s own context/claim review. Question signals are labelled reviewer validation.'}
    packet_path=ROOT/'.local/p3-exact-review-package.json';packet_path.write_text(json.dumps(packet,indent=2)+'\n');packet_path.chmod(0o600)
    trace=backend.ok('/internal/weekly-runs/'+run['id']+'/trace')
    write_new(output/'weekly-evidence.json',{'id':run['id'],'total':pulse['total'],'classified':pulse['classified'],'counts':pulse['counts'],
      'quotes':len(pulse['quotes']),'partial':pulse['partial'],'failed_batches':len(pulse['failed_batches']),
      'pulse_hash':pulse['payload_hash'],'pulse_version':pulse['version'],'question_signals':pulse['signals'],
      'explainer_packages':[{'id':c['id'],'title':c['title'],'version':c['version'],'artifact_hash':c['artifact_hash'],'urls':[s['url'] for s in c['sources']]} for c in candidates],
      'used':trace['usage']['used'],'model':trace['inputs']['model'],'taxonomy':trace['inputs']['taxonomy'],
      'approvals':'pending exact human review; drafts not published or activated','external_effects':0})
    print(json.dumps({'stage':'review_ready','run_id':run['id'],'classified':pulse['classified'],'total':830,'partial':pulse['partial'],
                      'quotes':len(pulse['quotes']),'explainers':len(candidates),'model_calls':trace['usage']['used']['calls'],'private_packet':str(packet_path.relative_to(ROOT))}),flush=True)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output-name',required=True);parser.add_argument('--resume',default=None)
    args=parser.parse_args()
    if not __import__('re').fullmatch(r'[a-z0-9][a-z0-9-]{1,80}',args.output_name):parser.error('Use a new simple output name.')
    output=ROOT/'data/evals'/args.output_name;output.mkdir(parents=True,exist_ok=False)
    prepare(output,args.resume)


if __name__=='__main__':main()
