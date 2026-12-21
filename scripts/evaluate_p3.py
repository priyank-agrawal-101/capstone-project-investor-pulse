"""Reproducible P3 fixture evidence; never imports the uncleared feedback seed."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'backend/src'), str(ROOT/'backend/tests')]
from investorpulse.domain import ActivateExplainer, Ask
from test_weekly import system, imported, historical_questions, run, publish, TEXT


def journey():
    with tempfile.TemporaryDirectory(prefix='investorpulse-p3-fixture-') as directory:
        fixture = system.__wrapped__(Path(directory))
        app, client, public, reviewer, _ = next(fixture)
        try:
            for text, ref in [(TEXT,'payment'),
                              ('The KYC verification steps were unclear and the application should explain the onboarding checks more clearly.','kyc'),
                              ('The withdrawal screen was confusing and users need clearer guidance about redemption status and the supported next steps.','withdrawal')]:
                imported(app,text,ref)
            historical_questions(app)
            started = time.perf_counter(); weekly = run(app)
            pulse = app.state.weekly.get(weekly.pulse_id)
            assert pulse.total==3 and len(pulse.quotes)==3 and len(pulse.themes)==3 and not pulse.partial
            candidate = app.state.weekly_workflow.explainers.get(weekly.explainer_ids[0])
            before = {'pulse_status':pulse.status,'public_pulses':len(app.state.weekly.published()),'public_explainers':len(app.state.weekly_workflow.explainers.public())}
            activated = app.state.weekly_workflow.explainers.activate(candidate.id, ActivateExplainer(version=candidate.version,
                         artifact_hash=candidate.artifact_hash, sources_reviewed=True, excerpt_reviewed=True))
            assert activated.status=='active' and app.state.weekly.published()==[]
            published = publish(app,pulse)
            later = app.state.questions.ask('fixture-later',Ask(text='How do I create a mandate?',key='00000000-0000-4000-8000-000000000001'))
            assert app.state.questions.work_once()
            answer = app.state.questions.get(later.id)
            trace = app.state.questions.workflow.trace(later.id)
            assert answer.reply and trace['checked_artifacts'][0]['family']=='approved-reuse-v1'
            after = {'pulse_status':published.status,'public_pulses':len(app.state.weekly.published()),'public_explainers':len(app.state.weekly_workflow.explainers.public()),'actual_reuse_family':trace['checked_artifacts'][0]['family']}
            with app.state.store.connection() as db:
                db.execute("UPDATE knowledge SET data=json_set(data,'$.active',json('false')) WHERE id='two'")
            assert app.state.weekly_workflow.explainers.public()==[] and app.state.questions.get(later.id).reply is None
            return {'scope':'labelled synthetic feedback and official-source fixtures; actual service/graph execution',
                    'week':pulse.week, 'public_projection':app.state.weekly.public(pulse.id).model_dump(),
                    'run_identity':weekly.id,'artifact_hash':candidate.artifact_hash,'reviewer_type':'fixture human-decision requests',
                    'before':before,'after':after,'source_retirement':{'active_explainers':0,'reused_answer_withheld':True},
                    'code_owned_total':pulse.total,'exact_quote_count':len(pulse.quotes),'recurrence_submissions':pulse.signals[0].count,
                    'elapsed_ms':round((time.perf_counter()-started)*1000,2),
                    'weekly_usage':app.state.weekly_workflow.trace(weekly.id)['usage']['used'],
                    'reuse_usage':trace['run']['used']}
        finally:
            try: next(fixture)
            except StopIteration: pass


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output-name',required=True)
    args=parser.parse_args()
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,80}',args.output_name):parser.error('Use a new lowercase output name.')
    output=ROOT/'data/evals'/args.output_name;output.mkdir(parents=True,exist_ok=False)
    result=subprocess.run([sys.executable,'-m','pytest','-c','backend/pyproject.toml','backend/tests','-q',
                            '--junitxml='+str(output/'software.xml')],cwd=ROOT,capture_output=True,text=True)
    # JUnit contains test names/outcomes; failure messages use labelled synthetic fixtures.
    (output/'software.txt').write_text(result.stdout+result.stderr)
    report=ET.parse(output/'software.xml')
    suites=report.findall('.//testsuite')
    cases=[{'name':case.attrib['name'],'status':'failed' if case.find('failure') is not None or case.find('error') is not None else 'skipped' if case.find('skipped') is not None else 'passed'} for case in report.findall('.//testcase')]
    receipt={'scope':'software + synthetic assembled weekly/reuse journey; no live provider or genuine-seed score',
             'software':{'tests':sum(int(s.attrib.get('tests',0)) for s in suites),'failures':sum(int(s.attrib.get('failures',0))+int(s.attrib.get('errors',0)) for s in suites),'cases':cases},
             'identities':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [*sorted((ROOT/'backend/src/investorpulse').glob('*.py')),ROOT/'backend/tests/test_weekly.py']},
             'live_weekly':'not_executed: seed privacy/context and intended-use clearance remain pending',
             'external_effects':0,'feedback_seed_imported':False}
    if result.returncode==0:receipt['journey']=journey()
    (output/'verification.json').write_text(json.dumps(receipt,indent=2)+'\n')
    (output/'README.md').write_text('''# P3 local implementation evidence

Reproduce with `backend/.venv/bin/python scripts/evaluate_p3.py --output-name p3-next`.

- [Verification](verification.json): actual local graph/service journey, code identities, publication/activation state diff, recurrence and later sourced reuse, then stale withholding.
- [Software checks](software.xml): isolated backend tests, including bounded model-transport fixtures and failed/recovered weekly runs.
- [Test output](software.txt): preserved software outcome.

These are synthetic fixture checks. No private seed was imported, no genuine reviewer clearance or live weekly-model score is claimed, and no external effect was dispatched. See Evaluation for frontend checks and remaining acceptance dependencies.
''')
    print(json.dumps({'output':str(output.relative_to(ROOT)),'tests':receipt['software']['tests'],'failures':receipt['software']['failures'],'journey':'executed' if 'journey' in receipt else 'blocked'}))
    raise SystemExit(result.returncode)


if __name__=='__main__':main()
