"""P4.3 local effects/recovery evidence; never dispatches a real Workspace write."""
import argparse
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'backend/src'),str(ROOT/'backend/tests')]
from test_weekly import system,imported,run,publish
from test_effects import FakeWorkspace,prepare,approve
from investorpulse.effects import Effects
from investorpulse.workspace import WorkspaceConfig


def journey():
    with tempfile.TemporaryDirectory(prefix='p43-effects-fixture-') as directory:
        fixture=system.__wrapped__(Path(directory));app,*_=next(fixture)
        try:
            imported(app);weekly=run(app);pulse=publish(app,app.state.weekly.get(weekly.pulse_id))
            client=FakeWorkspace();config=WorkspaceConfig(token='fixture',document_id='fixture_doc',recipients=('reviewer@example.com',),live_enabled=True)
            service=Effects(app.state.store,app.state.weekly,app.state.weekly_workflow.explainers,client,config)
            docs=prepare(service,pulse,'docs_append');mail=prepare(service,pulse)
            before={'pulse':app.state.weekly.get(pulse.id).status,'docs':docs.state,'mail':mail.state}
            approve(service,docs);confirmed=service.dispatch(docs.id)
            independent={'pulse':app.state.weekly.get(pulse.id).status,'docs':confirmed.state,'mail':service.get(mail.id).state}
            calls=len(client.calls);assert service.dispatch(docs.id).state=='confirmed' and len(client.calls)==calls
            approve(service,mail);client.failure='OUTCOME_UNKNOWN';unknown=service.dispatch(mail.id);assert unknown.state=='unknown'
            reconciled=service.reconcile(mail.id);assert reconciled.state=='confirmed' and reconciled.outcome['sent'] is False
            return {'mode':'Synthetic reviewed artifact, configured fake targets and recorded Workspace transport; no real human approval or provider effect',
                    'before':before,'after_docs_only':independent,'lost_response':'unknown','after_read_only_reconciliation':reconciled.state,
                    'tool_calls':[{'tool':name,'mode':'preview' if args.get('dry_run') else 'read' if name.endswith('status') or name.endswith('document') else 'simulated_write'} for name,args in client.calls],
                    'simulated_writes':sum(name in {'google_docs_append_text','gmail_create_draft'} and not args.get('dry_run') for name,args in client.calls),
                    'replay_created_no_call':True,'actual_external_effects':0,'model_calls':0,'email_sent':False,'source_pulse_preserved':True}
        finally:
            try:next(fixture)
            except StopIteration:pass


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True);args=parser.parse_args()
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,80}',args.output_name):parser.error('Use a new output name')
    output=ROOT/'data/evals'/args.output_name;output.mkdir(exist_ok=False);private=ROOT/'.local/evals'/args.output_name;private.mkdir(parents=True,exist_ok=False);private.chmod(0o700)
    xml=private/'software.xml';started=time.perf_counter()
    result=subprocess.run([sys.executable,'-m','pytest','-c','backend/pyproject.toml','backend/tests/test_effects.py','-q','--junitxml='+str(xml)],cwd=ROOT,capture_output=True,text=True)
    (private/'software.txt').write_text(result.stdout+result.stderr)
    cases=[{'name':c.attrib['name'],'state':'failed' if c.find('failure') is not None or c.find('error') is not None else 'skipped' if c.find('skipped') is not None else 'passed'} for c in ET.parse(xml).findall('.//testcase')]
    report={'scope':'Local software/fixture effect boundary; authenticated previews and Google authorization evidence linked separately','software':{'cases':cases,'exit_code':result.returncode,'elapsed_ms':round((time.perf_counter()-started)*1000,2)},
            'code_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'backend/src/investorpulse/effects.py',ROOT/'backend/src/investorpulse/workspace.py',ROOT/'backend/tests/test_effects.py']},
            'discovery':'../p43-20261221-sdk-verified/discovery.json','forced_previews':'../p43-20261221-forced-previews/preview-results.json','local_remote_authorization':'../p43-20261221-auth-refreshed/authorization.json','exact_real_gmail_preview':'../p43-20261221-exact-preview/preview.json',
            'remote_live_acceptance':'Deferred by user to Railway deployment; not executed','actual_external_effects':0}
    if result.returncode==0:report['fixture_journey']=journey()
    (output/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    (output/'README.md').write_text('# P4.3 local action boundary\n\n[Verification](verification.json) records exact-action software cases, code identities and independent state transitions. Its synthetic Workspace writes are not live Google effects. Authenticated deployed-schema discovery and forced previews are linked separately; Google target access and live acceptance remain deferred to deployment by the user. The configured exact Gmail package stays private and unapproved. No email was sent, no Gmail draft created and no Google Doc changed.\n\nReproduce local checks with `backend/.venv/bin/python scripts/evaluate_p43.py --output-name p43-next`. Raw diagnostic tracebacks remain in ignored local storage; exported results contain safe case/status metadata. Evaluation owns scores and limitations.\n')
    print(json.dumps({'output':str(output.relative_to(ROOT)),'tests':len(cases),'failed':sum(c['state']=='failed' for c in cases),'actual_external_effects':0}));raise SystemExit(result.returncode)

if __name__=='__main__':main()
