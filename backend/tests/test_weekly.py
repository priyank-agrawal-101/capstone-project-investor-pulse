"""P3 ordinary, failure and recovery cases; labelled fixtures, never live scores."""
from datetime import datetime
import hashlib
import json
import time
import uuid
import pytest
from fastapi.testclient import TestClient
from investorpulse.api import create_app
from investorpulse.config import Settings
from investorpulse.domain import ActivateExplainer, Ask, DomainError, GeneratePulse, ImportReviews, Knowledge, Source, PublishPulse, WeeklySchedule
from investorpulse.provider import ModelGateway, ProviderConfig
from investorpulse.rag import canonical_key
from investorpulse.store import Store, digest
from investorpulse.weekly import IST, THEMES, Weekly
from investorpulse.weekly_workflow import WeeklyWorkflow

WEEK = '2026-12-07'
TEXT = 'The payment status remains confusing and needs clearer guidance for people waiting for confirmations.'


@pytest.fixture
def system(tmp_path):
    research = tmp_path/'research'; research.mkdir()
    settings = Settings(tmp_path/'app.sqlite', research, 'fixture-token-'+uuid.uuid4().hex)
    app = create_app(settings, worker=False)
    source_text = 'Open the mandate section and select your bank. Confirm the mandate in your bank app.'
    with app.state.store.connection() as db:
        for id, url in [('one','https://groww.in/help/fixture-mandate'),('two','https://www.amfiindia.com/fixture-mandate')]:
            source = Source(id=id, url=url, date='2026-12-07', checked_at='2026-12-20', text=source_text, date_basis='snapshot')
            item = Knowledge(id=id, kind='faq', title='How can I set up a mandate?', topic='SIP/AutoPay', text=source_text, source=source, active=True)
            db.execute('INSERT INTO knowledge VALUES(?,?,?)', (id,item.model_dump_json(),digest(source.model_dump())))
    public = {'Authorization':'Bearer '+settings.proxy_token,'X-Owner':str(uuid.uuid4())}
    with TestClient(app) as client:
        yield app,client,public,{**public,'X-Role':'reviewer'},settings


def imported(app, text=TEXT, ref='review-one'):
    return app.state.weekly.import_reviews(ImportReviews(csv='date,rating,text,review_id\n2026-12-08,2,'+text+','+ref+'\n',
                    privacy_reviewed=True, reuse_reviewed=True, week=WEEK))


def run(app, mode='baseline', imports=None):
    w = app.state.weekly_workflow
    result = w.enqueue(GeneratePulse(week=WEEK, mode=mode, import_ids=imports))
    assert w.work_once()
    return w.get(result.id)


def publish(app, pulse):
    return app.state.weekly.publish(pulse.id, PublishPulse(version=pulse.version, payload_hash=pulse.payload_hash,
                                       quotes_reviewed=True, public_reuse_reviewed=True))


def historical_questions(app):
    qservice = app.state.questions
    questions = []
    for wording in ['How can I set up a mandate?', 'How do I create a mandate?', 'How can I set up a mandate?', 'How do I create a mandate?', 'How can I set up a mandate?']:
        request = Ask(text=wording, key=str(uuid.uuid4()))
        q = qservice.ask('fixture-owner', request)
        assert qservice.ask('fixture-owner',request).id == q.id
        assert qservice.work_once()
        assert qservice.get(q.id, 'fixture-owner').id == q.id
        assert qservice.get(q.id, 'fixture-owner').id == q.id
        with app.state.store.connection() as db:
            db.execute("UPDATE questions SET created_at='2026-12-08T00:00:00+00:00' WHERE id=?", (q.id,))
        questions.append(q)
    return questions


class WeeklyTransport:
    def __init__(self, fail_first=False, bad_synthesis=False, review_issues=False):
        self.calls=[]; self.fail_first=fail_first; self.bad_synthesis=bad_synthesis; self.review_issues=review_issues
    def structured(self,stage,payload,schema,max_tokens,*,timeout=20):
        self.calls.append(stage)
        if stage=='weekly_classify':
            if self.fail_first and self.calls.count(stage)==1: return {'assignments':[]}, None
            return {'assignments':[{'review_id':r['review_id'],'theme':THEMES[1][0]} for r in payload['reviews']]}, 50
        if stage=='weekly_synthesize':
            return {'actions':[{'theme':t,'text':'A guaranteed return awaits users.' if self.bad_synthesis else 'Inspect the payment status messages reported by users.',
                               'evidence_ids':[next(r['review_id'] for r in payload['reviews'] if r['theme']==t)]} for t in payload['themes']]},40
        if stage=='weekly_review': return {'candidate_hash':payload['candidate_hash'],'issues':['unsupported'] if self.review_issues else []},30
        raise AssertionError(stage)


def model_workflow(app, transport):
    gateway = ModelGateway(ProviderConfig(key='fixture',model='fixture-model',enabled=True,verified=True,daily_calls=100,daily_tokens=1000000),transport)
    w = WeeklyWorkflow(app.state.weekly, app.state.corpus, gateway, app.state.weekly_workflow.checkpoint)
    app.state.weekly_workflow = w
    return w


def test_reviewed_import_manifest_hash_count_period_and_privacy(system):
    app,client,h,r,_ = system
    csv='date,rating,text\n2026-12-08,2,'+TEXT+'\n2026-12-08,5,Great\n'
    request=dict(csv=csv,privacy_reviewed=True,reuse_reviewed=True,week=WEEK,source_ref='fixture-source',
                 expected_count=2,expected_sha256=hashlib.sha256(csv.encode()).hexdigest())
    assert client.post('/internal/review-imports',headers=h,json=request).status_code==403
    assert client.post('/internal/review-imports',headers=r,json=request|{'reuse_reviewed':False}).status_code==422
    assert client.post('/internal/review-imports',headers=r,json=request|{'expected_count':3}).status_code==409
    assert client.post('/internal/review-imports',headers=r,json=request|{'expected_sha256':'wrong'}).status_code==409
    first=client.post('/internal/review-imports',headers=r,json=request).json()
    assert first['accepted']==2 and first['rows']==2 and first['week']==WEEK
    Store(app.state.store.path)
    assert client.post('/internal/review-imports',headers=r,json=request).json()==first
    assert client.post('/internal/review-imports',headers=r,json=request|{'source_ref':'changed'}).status_code==409
    assert client.post('/internal/review-imports',headers=r,json=request|{'week':'2026-11-30'}).status_code==409


def test_pinned_counts_exact_spans_generic_and_prior_publication(system):
    app,client,h,r,_ = system
    first=imported(app); imported(app,'Great','generic')
    result=run(app); pulse=app.state.weekly.get(result.pulse_id)
    assert pulse.total==2 and pulse.counts['Generic / unclassified']==1 and sum(pulse.counts.values())==2 and pulse.partial
    evidence=app.state.weekly.evidence(pulse.id)
    for q in pulse.quotes:
        review=next(x for x in evidence if x.id==q.review_id)
        assert q.text==review.text[q.start:q.end] and len(q.text.split())<=30
    publish(app,pulse)
    changed=imported(app,TEXT.replace('confusing','unclear'))
    newer=run(app)
    assert newer.id!=result.id and app.state.weekly.get(newer.pulse_id).total==2
    assert app.state.weekly.evidence(result.id)[0].id in pulse.review_ids
    assert app.state.weekly.published()[0].id==pulse.id
    assert app.state.weekly_workflow.enqueue(GeneratePulse(week=WEEK)).id==newer.id
    old=app.state.weekly_workflow.enqueue(GeneratePulse(week=WEEK,import_ids=[first.id]))
    assert old.id!=newer.id and changed.id!=first.id
    assert client.get('/internal/weekly-runs/'+result.id+'/trace',headers=h).status_code==403
    assert client.get('/pulses/'+pulse.id,headers=h).json()['counts']==pulse.counts


def test_failed_batch_keeps_whole_denominator_and_durable_usage(system):
    app,*_=system
    rows=['2026-12-08,2,'+TEXT+',fixture-'+str(i) for i in range(41)]
    app.state.weekly.import_reviews(ImportReviews(csv='date,rating,text,review_id\n'+'\n'.join(rows),privacy_reviewed=True,reuse_reviewed=True))
    t=WeeklyTransport(fail_first=True); w=model_workflow(app,t)
    result=run(app,'model'); pulse=app.state.weekly.get(result.pulse_id)
    assert pulse.total==41 and pulse.classified==1 and pulse.counts['Classification incomplete']==40 and pulse.partial
    assert len(w.trace(result.id)['batches'])==2 and len(pulse.failed_batches)==1
    assert result.pulse_findings==['classification_incomplete']
    assert w.trace(result.id)['usage']['used']['calls']==4
    with app.state.store.connection() as db:
        assert db.execute("SELECT COUNT(*) FROM usage_reservations WHERE state='unknown'").fetchone()[0]==1
    assert not w.work_once()


def test_semantic_failure_withholds_pulse_but_keeps_explainer_branch(system):
    app,*_=system
    imported(app); historical_questions(app)
    t=WeeklyTransport(review_issues=True); w=model_workflow(app,t)
    result=run(app,'model')
    assert result.pulse_id is None and result.pulse_findings==['SEMANTIC_REVIEW_FAILED']
    assert result.explainer_ids and result.state=='completed'
    assert t.calls.count('weekly_review')==2 and w.trace(result.id)['usage']['used']['repairs']==1


def test_recurrence_human_activation_actual_later_reuse_and_stale_withholding(system):
    app,client,h,r,_=system
    imported(app); historical_questions(app)
    result=run(app); pulse=app.state.weekly.get(result.pulse_id)
    assert pulse.signals[0].count==5 and pulse.total==1 and pulse.signals[0].title=='Mandate setup'
    service=app.state.weekly_workflow.explainers
    assert result.explainer_ids, result.explainer_findings
    candidate=service.get(result.explainer_ids[0])
    assert len({s.url for s in candidate.sources})==2 and len(candidate.bullets)<=6
    assert client.get('/explainers',headers=h).json()==[]
    request=ActivateExplainer(version=candidate.version,artifact_hash=candidate.artifact_hash,sources_reviewed=True,excerpt_reviewed=True)
    with pytest.raises(DomainError,match='VERSION_CONFLICT'): service.activate(candidate.id,request.model_copy(update={'artifact_hash':'wrong'}))
    with pytest.raises(DomainError,match='REVIEW_REQUIRED'): service.activate(candidate.id,request.model_copy(update={'excerpt_reviewed':False}))
    active=service.activate(candidate.id,request); assert active.status=='active'
    assert client.get('/explainers',headers=h).json()[0]['id']==candidate.id
    assert 'canonical_key' not in client.get('/explainers',headers=h).json()[0]
    q=app.state.questions.ask('later',Ask(text='How do I create a mandate?',key=str(uuid.uuid4())))
    assert app.state.questions.work_once()
    assert app.state.questions.get(q.id).reply.text==candidate.excerpt
    trace=app.state.questions.workflow.trace(q.id)
    assert trace['checked_artifacts'][0]['family']=='approved-reuse-v1'
    with app.state.store.connection() as db:
        assert db.execute('SELECT COUNT(*) FROM question_signals WHERE signal_key=?',(candidate.canonical_key,)).fetchone()[0]==6
        db.execute("UPDATE knowledge SET data=json_set(data,'$.active',json('false')) WHERE id='two'")
    assert service.public()==[] and app.state.questions.get(q.id).reply is None
    with pytest.raises(DomainError,match='SOURCE_RETIRED'): service.activate(candidate.id,request)
    later=app.state.questions.ask('later',Ask(text='How do I create a mandate?',key=str(uuid.uuid4())))
    assert app.state.questions.work_once()
    assert app.state.questions.workflow.trace(later.id)['checked_artifacts'][0]['family']!='approved-reuse-v1'


def test_restart_resumes_pulse_without_repeating_model_calls(system,monkeypatch):
    app,*_=system
    imported(app); historical_questions(app)
    t=WeeklyTransport();w=model_workflow(app,t)
    original=w.explainers.propose
    def crash(*args): raise RuntimeError('labelled worker crash')
    monkeypatch.setattr(w.explainers,'propose',crash)
    pending=w.enqueue(GeneratePulse(week=WEEK,mode='model'))
    with pytest.raises(RuntimeError):w.work_once()
    calls=list(t.calls)
    with app.state.store.connection() as db:db.execute('UPDATE weekly_jobs SET lease_until=0 WHERE id=?',(pending.id,))
    monkeypatch.setattr(w.explainers,'propose',original)
    restarted=WeeklyWorkflow(Weekly(Store(app.state.store.path)),app.state.corpus,w.gateway,w.checkpoint)
    assert restarted.work_once()
    assert restarted.get(pending.id).state=='completed' and t.calls==calls
    assert app.state.weekly.get(pending.id).total==1
    assert not restarted.work_once()


def test_missed_due_schedule_uses_same_enqueue_and_survives_cursor_restart(system):
    app,*_=system;receipt=imported(app);w=app.state.weekly_workflow
    w.schedule(WeeklySchedule(enabled=True,first_week='2026-11-30',import_ids=[receipt.id]))
    assert w.recover_due(datetime(2026,12,7,8,59,tzinfo=IST))==[]
    due=w.recover_due(datetime(2026,12,14,10,tzinfo=IST))
    assert len(due)==2
    assert due[1].id==w.enqueue(GeneratePulse(week=WEEK,import_ids=[receipt.id])).id
    assert w.recover_due(datetime(2026,12,14,10,tzinfo=IST))==[]
    assert w.work_once() and w.work_once() and not w.work_once()
    reopened=WeeklyWorkflow(Weekly(Store(app.state.store.path)),app.state.corpus,w.gateway,w.checkpoint)
    assert reopened.recover_due(datetime(2026,12,14,10,tzinfo=IST))==[]


def test_equivalence_keeps_specific_scopes_distinct():
    assert canonical_key('How can I set up a mandate?')==canonical_key('How do I create a mandate?')
    assert canonical_key('How do I create a mandate?')!=canonical_key('How do I set up a mandate for INR 100?')
    assert canonical_key('How do I set up a mandate using SBI?')!=canonical_key('How do I create a mandate?')
    assert canonical_key('How do I cancel a mandate?')!=canonical_key('How do I create a mandate?')
    assert canonical_key('expense','scheme',['ber'])!=canonical_key('expense','scheme',['ter'])


def test_publication_rejects_tampered_projection_and_cross_approval(system):
    app,client,h,r,_=system;imported(app);result=run(app)
    pulse=app.state.weekly.get(result.pulse_id)
    request=dict(version=1,payload_hash=pulse.payload_hash,quotes_reviewed=True,public_reuse_reviewed=True)
    assert client.post('/internal/pulses/'+pulse.id+'/publication',headers=h,json=request).status_code==403
    assert client.post('/internal/pulses/'+pulse.id+'/publication',headers=r,json=request|{'quotes_reviewed':False}).status_code==422
    assert client.get('/pulses/'+pulse.id,headers=h).status_code==404
    with app.state.store.connection() as db:
        db.execute("UPDATE pulses SET data=json_set(data,'$.body','tampered') WHERE id=?",(pulse.id,))
    assert client.post('/internal/pulses/'+pulse.id+'/publication',headers=r,json=request).status_code==409


def test_cache_reuses_assignments_and_fences_old_workers(system):
    from investorpulse.execution import Budget
    app,*_=system;imported(app);transport=WeeklyTransport();w=model_workflow(app,transport)
    first=run(app,'model');assert transport.calls.count('weekly_classify')==1
    historical_questions(app)
    second=run(app,'model');assert second.id!=first.id
    assert transport.calls.count('weekly_classify')==1 and len(second.explainer_ids)==1
    with app.state.store.connection() as db:
        fence=db.execute('SELECT fence FROM weekly_jobs WHERE id=?',(second.id,)).fetchone()[0]
        db.execute("UPDATE weekly_jobs SET state='running',fence=fence+1 WHERE id=?",(second.id,))
    budget=Budget(w.store,second.id,w.limits,job_id=second.id,fence=fence,job_table='weekly_jobs')
    with pytest.raises(DomainError,match='LEASE_LOST'):w._save(w.get(second.id),budget)


def test_model_financial_claim_is_blocked_before_public_projection(system):
    app,*_=system;imported(app);w=model_workflow(app,WeeklyTransport(bad_synthesis=True))
    result=run(app,'model')
    assert result.pulse_id is None and result.pulse_findings==['SYNTHESIS_BLOCKED']
    assert app.state.weekly.published()==[]


def test_v4_usage_migration_preserves_response_runs_and_accepts_weekly_runs(system):
    app,*_=system
    q=app.state.questions.ask('fixture',Ask(text='How can I set up a mandate?',key=str(uuid.uuid4())))
    assert app.state.questions.work_once()
    with app.state.store.connection() as db:
        original=db.execute('SELECT data FROM workflow_runs WHERE id=?',(q.id,)).fetchone()[0]
        db.execute('ALTER TABLE workflow_runs RENAME TO workflow_saved')
        db.execute('CREATE TABLE workflow_runs(id TEXT PRIMARY KEY REFERENCES questions(id),data TEXT NOT NULL)')
        db.execute('INSERT INTO workflow_runs SELECT * FROM workflow_saved')
        db.execute('DROP TABLE workflow_saved')
        db.execute('PRAGMA user_version=4')
    migrated=Store(app.state.store.path)
    with migrated.connection() as db:
        assert db.execute('PRAGMA user_version').fetchone()[0]==5
        assert db.execute('SELECT data FROM workflow_runs WHERE id=?',(q.id,)).fetchone()[0]==original
        assert db.execute('PRAGMA foreign_key_list(workflow_runs)').fetchall()==[]
    imported(app)
    assert run(app).pulse_id


def test_support_overviews_group_equivalent_wording_without_merging_details():
    from investorpulse.support_scopes import support_scope
    questions=['What is UPI AutoPay?', 'How does UPI AutoPay work for mutual fund SIP payments on Groww?', 'Explain UPI AutoPay for SIP payments.']
    assert {canonical_key(q) for q in questions}=={'support:sip-autopay:overview'}
    for detail in ['How do I cancel UPI AutoPay?', 'What is the UPI AutoPay maximum limit?', 'How do I set up UPI AutoPay for INR 100?']:
        assert support_scope(detail) is None
        assert canonical_key(detail)!='support:sip-autopay:overview'
    assert canonical_key('What is a SIP?')==canonical_key('Explain a systematic investment plan.')
    assert canonical_key('What is the difference between BER and TER?')==canonical_key('Explain base expense ratio and total expense ratio.')


def test_historical_reviews_and_current_question_week_remain_separate(system):
    app,*_=system; imported(app)
    from datetime import timedelta
    current=(datetime.now(IST)-timedelta(days=datetime.now(IST).weekday())).date().isoformat()
    for _ in range(5):
        q=app.state.questions.ask('current',Ask(text='How can I set up a mandate?',key=str(uuid.uuid4())))
        assert app.state.questions.work_once()
    w=app.state.weekly_workflow
    result=w.enqueue(GeneratePulse(week=WEEK,question_week=current));assert w.work_once()
    pulse=app.state.weekly.get(result.id)
    assert pulse.week==WEEK and pulse.signals[0].week==current and pulse.signals[0].count==5
    assert current in pulse.body and pulse.total==1


def test_quote_eligibility_revision_preserves_denominator_without_quote_reuse(system):
    app,*_=system
    for value in ['true','false']:
        app.state.weekly.import_reviews(ImportReviews(csv='date,rating,text,review_id,quote_eligible\n2026-12-08,2,'+TEXT+',same,'+value,
                              privacy_reviewed=True,reuse_reviewed=True))
    result=run(app);pulse=app.state.weekly.get(result.id)
    assert pulse.total==1 and not pulse.quotes
    review=app.state.weekly.evidence(pulse.id)[0]
    assert review.evidence_suitable and not review.verbatim_quote_eligible


def test_fund_fact_explainer_uses_relevant_education_and_excludes_other_scheme(system):
    app,*_=system
    source=Source(id='fund-fact',url='https://www.amfiindia.com/ter-of-mf-schemes',date='2026-12-18',checked_at='2026-12-20',text='Example Direct Growth: base expense ratio (BER) 0.55%.')
    fund=Knowledge(id='example',kind='fund',title='Example Direct Growth',topic='Fund facts',text=source.text,source=source,active=True,
                   facts={'ber':'0.55'},field_sources={'ber':source})
    education=Source(id='expense-definition',url='https://groww.in/updates/fixture-expenses',date='2026-10-01',checked_at='2026-12-20',text='The base expense ratio (BER) is reflected in NAV.')
    context=Knowledge(id='expense-definition',kind='faq',title='BER definition',topic='MF expenses',text=education.text,source=education,active=True)
    with app.state.store.connection() as db:
        for item in [fund,context]:db.execute('INSERT INTO knowledge VALUES(?,?,?)',(item.id,item.model_dump_json(),digest(item.source.model_dump())))
    # Legacy fixtures expose general FAQ context through the support role; real prepared context uses education.
    from investorpulse.execution import initialize_run,Budget,Limits
    from investorpulse.evidence import EvidenceTools
    from investorpulse.rag import RagService,POLICY,PROMPT
    from investorpulse.rag_models import RagRequest,RouteDecision
    q=app.state.questions.ask('fixture',Ask(text='What is the BER?',fund_id='example',key=str(uuid.uuid4())))
    initialize_run(app.state.store,q,None,'disabled',POLICY,PROMPT)
    budget=Budget(app.state.store,q.id,Limits(daily_calls=0,daily_tokens=0))
    tools=EvidenceTools(app.state.corpus,budget);rag=RagService(tools,app.state.weekly_workflow.gateway,budget)
    request=RagRequest(question_id=q.id,input_revision=1,text=q.text,corpus_version=None,route=RouteDecision(intent='fund_facts',scheme_id='example',fields=['ber'],reason='fixture'))
    result=rag.agentic_rag(request)
    assert result.candidate and result.evidence[0].source.id==source.id
    # No unrelated mandate passage is allowed merely to satisfy the second-source count.
    assert rag.explainer_context(request,result)==[]


def test_prepared_fund_fact_explainer_has_two_scoped_sources_and_withholds_retired_context(tmp_path):
    from test_corpus_versions import prepared,approve,activate
    from investorpulse.domain import EvidenceRetirement
    from investorpulse.execution import Budget,Limits,initialize_run
    from investorpulse.rag import POLICY,PROMPT
    preparation,research=prepared(tmp_path)
    passages_path=preparation/'passages.json'; passages=json.loads(passages_path.read_text())
    template=passages[0]
    passages.extend([{**template,'passage_id':'nav-context','role':'education','topic_tags':['NAV'],
                      'text':'Net asset value (NAV) is the per-unit value of a mutual fund scheme.','heading_ancestry':['NAV definition']},
                     {**template,'passage_id':'wrong-scheme-nav','role':'scheme_terms','scheme_ids':['fixture-b'],'topic_tags':['NAV'],
                      'text':'The NAV definition applies only to fixture B.','heading_ancestry':['NAV']}])
    passages_path.write_text(json.dumps(passages))
    receipt_path=preparation/'receipt.json';receipt=json.loads(receipt_path.read_text())
    receipt['output_hashes']['passages.json']=hashlib.sha256(passages_path.read_bytes()).hexdigest();receipt_path.write_text(json.dumps(receipt))
    app=create_app(Settings(tmp_path/'app.sqlite',research,'fixture-token',preparation),worker=False)
    c=app.state.corpus.versions
    for id in ['nav-fixture-a','nav-context','wrong-scheme-nav']:approve(c,id)
    activate(c)
    q=app.state.questions.ask('fixture',Ask(text='What is the NAV?',fund_id='fixture-a',key=str(uuid.uuid4())))
    initialize_run(app.state.store,q,c.active_id(),'disabled',POLICY,PROMPT)
    budget=Budget(app.state.store,q.id,Limits())
    service=app.state.weekly_workflow.explainers
    signal={'text':q.text,'fund_id':q.fund_id,'key':'fixture-a:nav','title':'Fixture A NAV'}
    candidate=service.propose(q.id,signal,c.active_id(),budget)
    assert len(candidate.sources)==2 and candidate.excerpt_source_ids==['nav-fixture-a']
    assert all('fixture B' not in bullet for bullet in candidate.bullets)
    c.retire('nav-context',EvidenceRetirement(candidate_hash=c.preview('nav-context')['candidate_hash'],reason='superseded'))
    later=app.state.questions.ask('fixture',Ask(text='What is the NAV?',fund_id='fixture-a',key=str(uuid.uuid4())))
    initialize_run(app.state.store,later,c.active_id(),'disabled',POLICY,PROMPT)
    budget=Budget(app.state.store,later.id,Limits())
    with pytest.raises(DomainError,match='EXPLAINER_TWO_SOURCES'):
        service.propose(later.id,signal,c.active_id(),budget)


def test_reviewer_validation_counts_do_not_inflate_investor_recurrence(system):
    from datetime import timedelta
    app,client,h,r,_=system;imported(app)
    for headers in [r,r,r,r,r,h,h,h,h]:
        q=client.post('/questions',headers=headers,json={'text':'How can I set up a mandate?','key':str(uuid.uuid4())}).json()
        assert app.state.questions.work_once()
    current=(datetime.now(IST)-timedelta(days=datetime.now(IST).weekday())).date().isoformat()
    w=app.state.weekly_workflow;result=w.enqueue(GeneratePulse(week=WEEK,question_week=current));assert w.work_once()
    pulse=app.state.weekly.get(result.id)
    assert len(pulse.signals)==1 and pulse.signals[0].origin=='reviewer_validation' and pulse.signals[0].count==5
    assert 'Validation submissions' in pulse.body
    assert client.post('/questions',headers=h,json={'text':'How can I set up a mandate?','key':str(uuid.uuid4()),'origin':'reviewer_validation'}).status_code==422


def test_synthesis_context_covers_every_selected_theme_without_changing_denominator():
    from investorpulse.domain import Review
    from investorpulse.weekly_workflow import synthesis_examples
    reviews=[Review(id=str(i),date='2026-12-08',rating=2,text=TEXT,theme='App experience') for i in range(80)]
    reviews += [Review(id='kyc',date='2026-12-08',rating=1,text='The KYC verification screen stays stuck after the document upload and needs clearer guidance.',theme='KYC & onboarding')]
    assignments={r.id:r.theme for r in reviews}
    result=synthesis_examples(reviews,assignments,['App experience','KYC & onboarding'])
    assert len(result)<=40 and any(r.id=='kyc' for r in result)
    assert len(assignments)==81 and all(r.text==next(x.text for x in reviews if x.id==r.id) for r in result)


def test_reused_two_field_excerpt_retains_both_proofs_under_one_official_url(system):
    from investorpulse.domain import Explainer
    from investorpulse.explainers import package
    app,*_=system
    sources=[Source(id='ber',url='https://www.amfiindia.com/ter-of-mf-schemes',date='2026-12-18',checked_at='2026-12-20',text='Example Direct Growth: base expense ratio (BER) 0.55%.'),
             Source(id='ter',url='https://www.amfiindia.com/ter-of-mf-schemes',date='2026-12-18',checked_at='2026-12-20',text='Example Direct Growth: total expense ratio (TER) 0.73%.'),
             Source(id='education',url='https://groww.in/updates/fixture',date='2026-10-01',checked_at='2026-12-20',text='TER includes BER and other expenses.')]
    fund=Knowledge(id='expense-fund',kind='fund',title='Example Direct Growth',topic='Fund facts',text=sources[0].text,source=sources[0],active=True,
                    facts={'ber':'0.55','ter':'0.73'},field_sources={'ber':sources[0],'ter':sources[1]})
    context=Knowledge(id='education',kind='faq',title='Expenses',topic='MF expenses',text=sources[2].text,source=sources[2],active=True)
    excerpt='The disclosed BER is 0.55%. The disclosed TER is 0.73%.'
    candidate=Explainer(id='two-field-explainer',canonical_key='expense-fund:ber,ter',version=1,title='Expense explanation',
       bullets=[excerpt,sources[2].text],sources=sources,excerpt=excerpt,excerpt_source_ids=['ber','ter'],policy_version='reply-gate-v2',
       claim_map=[{'text':excerpt,'source_ids':['ber','ter']},{'text':sources[2].text,'source_ids':['education']}],triggering_run='fixture',artifact_hash='')
    candidate.artifact_hash=digest(package(candidate))
    with app.state.store.connection() as db:
        for item in [fund,context]:db.execute('INSERT INTO knowledge VALUES(?,?,?)',(item.id,item.model_dump_json(),digest(item.source.model_dump())))
        db.execute('INSERT INTO explainer_candidates VALUES(?,?)',(candidate.id,candidate.model_dump_json()))
    app.state.weekly_workflow.explainers.activate(candidate.id,ActivateExplainer(version=1,artifact_hash=candidate.artifact_hash,sources_reviewed=True,excerpt_reviewed=True))
    q=app.state.questions.ask('fixture',Ask(text='What are the BER and TER?',fund_id=fund.id,key=str(uuid.uuid4())))
    assert app.state.questions.work_once()
    result=app.state.questions.get(q.id)
    assert result.reply and result.reply.text==excerpt and {s.id for s in result.evidence}=={'ber','ter'}
    assert app.state.questions.workflow.trace(q.id)['checked_artifacts'][0]['family']=='approved-reuse-v1'
    assert len({s.url for s in result.evidence})==1


def test_failed_semantic_synthesis_has_explicit_new_partial_review_artifact(system):
    app,*_=system;imported(app);historical_questions(app)
    transport=WeeklyTransport(review_issues=True);w=model_workflow(app,transport)
    source=run(app,'model');calls=len(transport.calls)
    assert source.pulse_id is None
    derived=w.reviewable_draft(source.id);pulse=app.state.weekly.get(derived.id)
    assert derived.id!=source.id and pulse.partial and pulse.total==1 and sum(pulse.counts.values())==1
    assert len(transport.calls)==calls and 'richer synthesis needs further review' in pulse.body
    assert w.get(source.id).pulse_id is None and derived.explainer_ids==source.explainer_ids
    assert w.reviewable_draft(source.id).id==derived.id and app.state.weekly.published()==[]


@pytest.mark.parametrize('failure', ['unlinked', 'cross_theme', 'too_many_words'])
def test_action_grounding_and_brevity_are_checked_before_semantic_review(system, failure):
    app,*_=system;imported(app)
    class InvalidAction(WeeklyTransport):
        def structured(self, stage, payload, schema, max_tokens, *, timeout=20):
            value,usage=super().structured(stage,payload,schema,max_tokens,timeout=timeout)
            if stage=='weekly_synthesize':
                action=value['actions'][0]
                if failure=='unlinked': action['evidence_ids']=['unavailable']
                if failure=='cross_theme': action['theme']='Withdrawals'
                if failure=='too_many_words': action['text']='Inspect '+('a '*21)
            return value,usage
    transport=InvalidAction();w=model_workflow(app,transport);result=run(app,'model')
    assert result.pulse_id is None and result.pulse_findings==['SYNTHESIS_BLOCKED']
    assert 'weekly_review' not in transport.calls and transport.calls.count('weekly_synthesize')==2


def test_weekly_review_diagnostics_store_codes_and_links_without_model_prose(system):
    app,*_=system;imported(app)
    transport=WeeklyTransport(review_issues=True);w=model_workflow(app,transport);result=run(app,'model')
    diagnostics=w.trace(result.id)['diagnostics']
    assert len(diagnostics)==2 and all(d['issues']==['other_review_issue'] for d in diagnostics)
    assert all(d['linked_reviews'] and 'candidate_hash' in d for d in diagnostics)
    assert TEXT not in json.dumps(diagnostics) and 'unsupported' not in json.dumps(diagnostics)


def test_navigation_return_reaches_independent_evidence_review(system):
    app,*_=system
    imported(app, 'The chart closes when users return to the app after minimizing it and the app needs clearer recovery.', 'navigation-fixture')
    class Navigation(WeeklyTransport):
        def structured(self, stage, payload, schema, max_tokens, *, timeout=20):
            value, usage = super().structured(stage,payload,schema,max_tokens,timeout=timeout)
            if stage == 'weekly_classify':
                for item in value['assignments']: item['theme'] = 'App experience'
            if stage == 'weekly_synthesize':
                value['actions'][0]['text'] = 'Inspect reported chart closure when users return to the app after minimizing it.'
            return value, usage
    transport=Navigation();model_workflow(app,transport);result=run(app,'model')
    assert result.pulse_id and not result.pulse_findings and 'weekly_review' in transport.calls


@pytest.mark.parametrize('text', ['Inspect investment returns to the app.', 'Inspect profits when users return to the app.',
                                'Inspect NAV when users return to the app.', 'Inspect guaranteed returns when users return to the app.',
                                'Inspect a 10% return when users reopen the app.'])
def test_navigation_context_does_not_admit_financial_claims(text):
    from investorpulse.weekly_workflow import financial_action
    assert financial_action(text)
