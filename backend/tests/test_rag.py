"""P2 software checks with labelled sources and deterministic provider transports."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import time
import uuid

import pytest
from pydantic import ValidationError
from langgraph.checkpoint.sqlite import SqliteSaver
from investorpulse.domain import Ask, CandidateDecision, DomainError, EvidenceRetirement
from investorpulse.evidence import EvidenceTools
from investorpulse.execution import Budget, Limits, initialize_run
from investorpulse.privacy import validate_evidence_reply
from investorpulse.provider import ModelGateway, ProviderConfig
from investorpulse.questions import Questions
from investorpulse.rag import Orchestrator, POLICY, PROMPT, RagService
from investorpulse.rag_models import (ExplainerRequest, FactRequest, PassageRequest, RagRequest, ReviewEvidenceRequest)
from investorpulse.store import digest
from investorpulse.workflow import ReleasePolicy, ResponseWorkflow
from test_corpus_versions import system,approve,activate,ask


class FixtureTransport:
    def __init__(self, *, invalid_review=False, bad_claim=False, private=False, reject_first=False):
        self.calls=[];self.invalid_review=invalid_review;self.bad_claim=bad_claim;self.private=private;self.reject_first=reject_first
    def structured(self,stage,payload,schema,max_tokens,*,timeout=20):
        self.calls.append(stage)
        if stage=='plan':return {'tool':'search_official_passages','topic':payload['topic'],'query':payload['question'],'role':'support','reason':'initial'},25
        if stage in {'generate','repair'}:
            text='Open the mandate section and select your bank. Confirm the mandate in your bank app.'
            if self.bad_claim:text='The mandate costs INR 999.'
            if self.private:text='My PAN is '+'ABCDE'+str(1234)+'F.'
            if stage=='repair' and not self.bad_claim:text='Confirm the mandate in your bank app.'
            return {'attempt_id':payload['attempt_id'],'claims':[{'id':'c1','text':text,'evidence_ids':[payload['evidence'][0]['id']]}]},30
        candidate=payload['candidate']
        reject=self.reject_first and self.calls.count('review')==1
        return {'attempt_id':'wrong' if self.invalid_review else candidate['attempt_id'],'supported_claim_ids':[] if reject else ['c1'],
                'unsupported_claim_ids':['c1'] if reject else [],'issues':['omitted_condition'] if reject else []},25


def build(system):
    app,*_=system;c=app.state.corpus.versions
    approve(c,'nav-fixture-a');approve(c,'fixture-procedure');activate(c)
    return app


def services(app, *, transport=None, limits=None, generated=True):
    config=ProviderConfig(key='fixture-key',enabled=transport is not None,verified=True,daily_calls=100,daily_tokens=100000,generated_qualified=generated)
    gateway=ModelGateway(config,transport)
    workflow=ResponseWorkflow(app.state.corpus,gateway,app.state.store.path.with_name('rag-checkpoints.sqlite'),limits,ReleasePolicy(generated=generated))
    return Questions(app.state.store,app.state.corpus,workflow),workflow,gateway


def accepted(questions,text='How can I set up a mandate?',fund=None):
    return questions.ask(str(uuid.uuid4()),Ask(text=text,fund_id=fund,key=str(uuid.uuid4())))


def tools(app,q,limits=None,access='investor'):
    initialize_run(app.state.store,q,app.state.corpus.versions.active_id(),'fixture',POLICY,PROMPT)
    budget=Budget(app.state.store,q.id,limits or Limits(daily_calls=100,daily_tokens=100000))
    return EvidenceTools(app.state.corpus,budget,access=access),budget


def test_exact_fact_and_plan_date_missing_values_and_scope_guards(system):
    app=build(system);q=accepted(app.state.questions);t,b=tools(app,q)
    version=app.state.corpus.versions.active_id()
    result=t.lookup_fund_facts(FactRequest(scheme_id='fixture-a',fields=['nav','ter'],corpus_version=version))
    assert result.evidence[0].value=='10.25' and result.evidence[0].unit=='INR'
    assert result.trace.gaps==['ter'] and result.trace.searched_source_ids==['fund']
    assert t.lookup_fund_facts(FactRequest(scheme_id='fixture-a',fields=['nav'],effective_date='2020-01-01',corpus_version=version)).evidence==[]
    with pytest.raises(ValidationError):FactRequest(scheme_id='fixture-a',fields=['nav'],corpus_version=version,plan='Regular')
    with pytest.raises(DomainError,match='INVALID_IDENTITY'):t.lookup_fund_facts(FactRequest(scheme_id='unknown',fields=['nav'],corpus_version=version))


def test_scoped_bm25_distractors_and_cached_index_cannot_return_retired_evidence(system):
    app=build(system);q=accepted(app.state.questions);t,b=tools(app,q);version=app.state.corpus.versions.active_id()
    request=PassageRequest(topic='SIP/AutoPay',query='mandate',corpus_version=version)
    assert t.search_official_passages(request).evidence[0].id=='fixture-procedure'
    assert t.search_official_passages(request).evidence[0].id=='fixture-procedure'
    assert t.index_loads==1
    c=app.state.corpus.versions;c.retire('fixture-procedure',EvidenceRetirement(candidate_hash=c.preview('fixture-procedure')['candidate_hash'],reason='superseded'))
    assert t.search_official_passages(request).evidence==[]


def test_paraphrase_support_and_useful_alternate_search_stop_on_missing_condition(system):
    app=build(system);questions,w,g=services(app)
    q=accepted(questions,'How can I setup a mandate?');questions.work_once();answer=questions.get(q.id)
    assert answer.reply and answer.status=='answered'
    q=accepted(questions,'How can I modify the mandate date?');questions.work_once();result=questions.get(q.id)
    assert result.reply is None
    traces=w.trace(q.id)['stages'][1]['traces']
    attempts=[t for t in traces if t['tool']=='search_official_passages']
    assert len(attempts)==2 and attempts[0]['filters']['query_hash']!=attempts[1]['filters']['query_hash']
    assert result.workflow_outcome=='evidence_gap'


def test_conditional_fee_gap_searches_scheme_terms_without_generic_help_fallback(system):
    app=build(system);questions,w,g=services(app)
    q=accepted(questions,'What is the exit load on day 7?','fixture-a');questions.work_once();result=questions.get(q.id)
    assert result.reply is None and result.workflow_outcome=='evidence_gap'
    search=w.trace(q.id)['stages'][1]['traces'][-1]
    assert search['tool']=='search_official_passages' and search['filters']['role']=='scheme_terms'
    assert search['filters']['scheme_id']=='fixture-a' and search['evidence_ids']==[]


def test_generated_reply_requires_current_independent_review_and_qualified_family(system):
    app=build(system);transport=FixtureTransport();questions,w,g=services(app,transport=transport)
    q=accepted(questions,'Briefly summarize how to set up a mandate');questions.work_once();result=questions.get(q.id)
    assert result.reply and result.reply.method=='automatic'
    assert transport.calls==['plan','generate','review']
    trace=w.trace(q.id);artifact=trace['checked_artifacts'][0]
    assert artifact['verifier']=='ai_review' and artifact['review']['supported_claim_ids']==['c1']
    assert trace['run']['used']['calls']==3
    with app.state.store.connection() as db:
        publication=json.loads(db.execute('SELECT data FROM publications WHERE question_id=?',(q.id,)).fetchone()[0])
        assert publication['release']['semantic_review_hash'] and publication['release']['family']=='generated-v1'
    transport=FixtureTransport();questions,w,g=services(app,transport=transport,generated=False)
    q=accepted(questions,'Briefly summarize how to set up a mandate');questions.work_once()
    assert questions.get(q.id).reply is None and w.trace(q.id)['checked_artifacts'][0]['candidate']


@pytest.mark.parametrize('mode',['wrong_review','unsupported_numeric','private'])
def test_failed_generated_checks_never_persist_free_text_or_approve(system,mode):
    app=build(system);transport=FixtureTransport(invalid_review=mode=='wrong_review',bad_claim=mode=='unsupported_numeric',private=mode=='private')
    questions,w,g=services(app,transport=transport)
    q=accepted(questions,'Briefly summarize how to set up a mandate');questions.work_once();assert questions.get(q.id).reply is None
    with app.state.store.connection() as db:
        assert db.execute('SELECT COUNT(*) FROM workflow_artifacts').fetchone()[0]==0
        persisted=' '.join(r[0] for table in ('workflow_stages','events','workflow_runs') for r in db.execute('SELECT data FROM '+table))
    assert 'INR 999' not in persisted and 'ABCDE'+str(1234)+'F' not in persisted
    assert 'INR 999' not in w.checkpoint.read_bytes().decode(errors='ignore')
    assert 'ABCDE'+str(1234)+'F' not in w.checkpoint.read_bytes().decode(errors='ignore')


def test_repair_is_bounded_and_gets_its_own_attempt_matched_review(system):
    app=build(system);transport=FixtureTransport(reject_first=True);questions,w,g=services(app,transport=transport)
    q=accepted(questions,'Briefly summarize how to set up a mandate');questions.work_once()
    assert questions.get(q.id).reply and transport.calls==['plan','generate','review','repair','review']
    assert w.trace(q.id)['run']['used']['repairs']==1


def test_grounding_repair_does_not_review_or_persist_the_invalid_candidate(system):
    app=build(system)
    class RepairGrounding(FixtureTransport):
        def structured(self,stage,payload,schema,max_tokens,*,timeout=20):
            value,usage=super().structured(stage,payload,schema,max_tokens,timeout=timeout)
            if stage=='generate':value['claims'][0]['text']='The mandate costs INR 999.'
            if stage=='repair':assert 'INR 999' not in json.dumps(payload)
            return value,usage
    transport=RepairGrounding();questions,w,_=services(app,transport=transport)
    q=accepted(questions,'Briefly summarize how to set up a mandate');questions.work_once()
    assert questions.get(q.id).reply and transport.calls==['plan','generate','repair','review']
    assert w.trace(q.id)['run']['used']['repairs']==1
    with app.state.store.connection() as db:
        assert all('INR 999' not in r[0] for r in db.execute('SELECT data FROM workflow_artifacts'))


def test_model_disabled_and_budget_exhaustion_are_distinct_zero_call_outcomes(system):
    app=build(system);questions,w,g=services(app)
    q=accepted(questions,'Briefly summarize how to set up a mandate');questions.work_once()
    assert questions.get(q.id).workflow_outcome=='service_failure' and w.trace(q.id)['run']['used']['calls']==0
    questions,w,g=services(app,limits=Limits(tools=1))
    q=accepted(questions,'How can I set up a mandate?');questions.work_once()
    assert questions.get(q.id).workflow_outcome=='budget_exhausted'


def test_provider_quota_is_shared_across_questions_and_failures_remain_charged(system):
    app=build(system);transport=FixtureTransport();questions,w,g=services(app,transport=transport,limits=Limits(daily_calls=1,daily_tokens=100000))
    for _ in range(2):
        q=accepted(questions,'Briefly summarize how to set up a mandate');questions.work_once()
        assert questions.get(q.id).reply is None
    assert transport.calls==['plan']
    with app.state.store.connection() as db:assert db.execute('SELECT COUNT(*) FROM usage_reservations').fetchone()[0]==1


def test_checkpoint_completed_artifact_resumes_without_repeating_provider_calls(system):
    app=build(system);transport=FixtureTransport();questions,w,g=services(app,transport=transport)
    q=accepted(questions,'Briefly summarize how to set up a mandate')
    candidate=w.run(q);assert candidate.reply and len(transport.calls)==3
    restarted=ResponseWorkflow(app.state.corpus,g,w.checkpoint,policy=w.policy)
    second=restarted.run(q)
    assert second.reply==candidate.reply and len(transport.calls)==3
    with closing(sqlite3.connect(w.checkpoint)) as connection:
        saved=SqliteSaver(connection).get_tuple({'configurable':{'thread_id':q.id+':1'}})
    assert set(saved.checkpoint['channel_values']) <= {'run_id','input_revision','route_ref','selection_ref','artifact_ref','__start__','__end__'}


def test_abandoned_usage_and_clarification_do_not_reset_parent_allowance(system):
    app=build(system);q=accepted(app.state.questions);t,b=tools(app,q)
    id=b.reserve_model('fixture',100)
    data=initialize_run(app.state.store,q,app.state.corpus.versions.active_id(),'fixture',POLICY,PROMPT)
    assert data['used']['calls']==1 and data['used']['active_seconds']>=20
    q.version+=1
    data=initialize_run(app.state.store,q,app.state.corpus.versions.active_id(),'fixture',POLICY,PROMPT)
    assert data['used']['calls']==1 and data['used']['active_seconds']>=20
    with app.state.store.connection() as db:assert db.execute('SELECT state FROM usage_reservations WHERE id=?',(id,)).fetchone()[0]=='unknown'


def test_lease_fence_prevents_stale_worker_reservations(system):
    app=build(system);q=accepted(app.state.questions);t,b=tools(app,q)
    with app.state.store.connection() as db:
        job=db.execute('SELECT id FROM jobs WHERE question_id=?',(q.id,)).fetchone()[0]
        db.execute("UPDATE jobs SET state='running',fence=2 WHERE id=?",(job,))
    stale=Budget(app.state.store,q.id,Limits(),job_id=job,fence=1)
    with pytest.raises(DomainError,match='LEASE_LOST'):stale.reserve_tool('fixture')


def test_review_evidence_is_import_scoped_private_and_exact(system):
    app,client,h,r,_=system
    text='The payment status remains confusing and needs clearer guidance for people waiting for confirmations.'
    receipt=client.post('/internal/review-imports',headers=r,json={'csv':'date,rating,text\n2026-12-08,2,'+text+'\n','privacy_reviewed':True,'reuse_reviewed':True}).json()
    q=accepted(app.state.questions);t,b=tools(app,q)
    request=ReviewEvidenceRequest(import_id=receipt['id'],start='2026-12-07T00:00:00+05:30',end='2026-12-14T00:00:00+05:30')
    with pytest.raises(DomainError,match='ACCESS_DENIED'):t.get_review_evidence(request)
    t,b=tools(app,q,access='weekly');result=t.get_review_evidence(request)
    assert len(result.spans)==1 and result.spans[0].text==text[result.spans[0].start:result.spans[0].end]
    assert result.trace.searched_source_ids==[receipt['id']]
    assert client.get('/internal/questions/'+q.id+'/trace',headers=h).status_code==403


def test_approved_excerpt_reuse_and_dependency_retirement_remain_separate_from_answers(system):
    app=build(system);q=accepted(app.state.questions);t,b=tools(app,q);version=app.state.corpus.versions.active_id()
    facts=t.lookup_fund_facts(FactRequest(scheme_id='fixture-a',fields=['nav'],corpus_version=version)).evidence
    passage=t.search_official_passages(PassageRequest(topic='SIP/AutoPay',query='mandate',corpus_version=version)).evidence
    sources=[e.source for e in [*facts,*passage]];key='support:sip-autopay:setup-mandate'
    data={'policy_version':POLICY,'sources':[s.model_dump() for s in sources],'excerpt':'Open the mandate section and select your bank. Confirm the mandate in your bank app.','excerpt_source_ids':[sources[1].id]}
    approval={'artifact_hash':digest(data),'version':1,'excerpt_hash':digest(data['excerpt']),'decision':'approve'}
    with app.state.store.connection() as db:db.execute('INSERT INTO approved_explainers VALUES(?,?,?,?,?,?,?)',('fixture-explainer',key,1,digest(data),json.dumps(data),'active',json.dumps(approval)))
    result=t.get_approved_explainer(ExplainerRequest(canonical_key=key,corpus_version=version,policy_version=POLICY))
    assert result.evidence[0].role=='approved_excerpt'
    questions,w,g=services(app);q=accepted(questions)
    while questions.get(q.id).status=='queued':assert questions.work_once()
    assert questions.get(q.id).reply
    assert w.trace(q.id)['checked_artifacts'][0]['family']=='approved-reuse-v1'
    c=app.state.corpus.versions;c.retire('nav-fixture-a',EvidenceRetirement(candidate_hash=c.preview('nav-fixture-a')['candidate_hash'],reason='superseded'))
    assert questions.get(q.id).reply is None
    q=accepted(questions);t,b=tools(app,q)
    result=t.get_approved_explainer(ExplainerRequest(canonical_key=key,corpus_version=version,policy_version=POLICY))
    assert result.trace.outcome=='stale' and not result.evidence


def test_basis_labels_freshness_and_single_url_are_hard_gates(system):
    app=build(system);q=accepted(app.state.questions);t,b=tools(app,q);version=app.state.corpus.versions.active_id()
    source=t.lookup_fund_facts(FactRequest(scheme_id='fixture-a',fields=['nav'],corpus_version=version)).evidence[0].source
    with pytest.raises(DomainError,match='SOURCE_STALE'):validate_evidence_reply('The current NAV is INR 10.25.',[source])
    with pytest.raises(DomainError,match='GROUNDING_BLOCKED'):validate_evidence_reply('The BER is 10.25%.',[source])
    other=t.search_official_passages(PassageRequest(topic='SIP/AutoPay',query='mandate',corpus_version=version)).evidence[0].source
    with pytest.raises(DomainError,match='CITATION_SCOPE'):validate_evidence_reply('A reply.',[source,other])


def test_account_ledger_is_shared_across_isolated_application_stores(tmp_path):
    from investorpulse.execution import QuotaLedger
    ledger=QuotaLedger(tmp_path/'account.sqlite');limits=Limits(daily_calls=1,daily_tokens=1000)
    ledger.reserve('fixture-a','run-a','2026-12-20','generate',500,limits)
    with pytest.raises(DomainError,match='PROVIDER_QUOTA'):
        QuotaLedger(tmp_path/'account.sqlite').reserve('fixture-b','run-b','2026-12-20','review',100,limits)
    ledger.reconcile('fixture-a',None)
    with sqlite3.connect(ledger.path) as db:
        assert db.execute('SELECT tokens,actual,state FROM reservations').fetchone()==(500,None,'unknown')


def test_live_family_and_provider_flags_require_matching_local_evidence(tmp_path):
    from investorpulse.provider import capability_verified,family_qualified
    config=ProviderConfig(key='fixture-key',enabled=True,verified=False,daily_calls=10,daily_tokens=10000,generated_qualified=True)
    missing=tmp_path/'missing.json'
    assert not capability_verified(config,missing) and not family_qualified(config,missing)
    assert 'fixture-key' not in repr(config)
    missing.write_text(json.dumps({'status':'passed','mode':'fixture','audited_claims':99,'failed_claims':0}))
    assert not family_qualified(config,missing)


def test_disable_switch_withholds_an_already_checked_artifact(system):
    app=build(system);questions,w,g=services(app)
    q=accepted(questions,'What is the NAV?','fixture-a')
    checked=w.run(q);assert checked.reply
    w.policy.disabled=frozenset({'typed-v2'})
    assert w.run(q).reply is None


def test_deadline_is_cumulative_and_checked_before_more_work(system):
    app=build(system);q=accepted(app.state.questions);t,b=tools(app,q,Limits(active_seconds=.01))
    b.clock-=1
    with pytest.raises(DomainError,match='BUDGET_EXHAUSTED'):b.reserve_tool('lookup_fund_facts')
    assert b.used()['active_seconds']>=1


def test_azure_adapter_uses_deployment_and_strict_json_schema(system):
    from types import SimpleNamespace
    from investorpulse.provider import AzureOpenAITransport
    from investorpulse.rag_models import RouteDecision
    class SDK:
        def __init__(self):self.chat=SimpleNamespace(completions=self);self.request=None
        def create(self,**kwargs):
            self.request=kwargs
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps({'intent':'unsupported','reason':'fixture'})))],usage=SimpleNamespace(total_tokens=15))
    sdk=SDK();config=ProviderConfig(key='fixture-key',kind='azure_openai',endpoint='https://fixture.openai.azure.com',deployment='fixture-deployment',model='fixture-deployment')
    result,usage=AzureOpenAITransport(config,client=sdk).structured('route',{},RouteDecision.model_json_schema(),100)
    assert sdk.request['model']=='fixture-deployment' and sdk.request['max_completion_tokens']==100
    schema=sdk.request['response_format']['json_schema']['schema']
    assert set(schema['required'])==set(schema['properties']) and schema['additionalProperties'] is False
    assert usage['total_tokens']==15 and result['intent']=='unsupported'


def test_azure_resource_endpoint_modes_and_invalid_urls_are_checked():
    from investorpulse.provider import AzureOpenAITransport
    config=ProviderConfig(key='fixture-key',kind='azure_openai',endpoint='https://fixture.openai.azure.com',deployment='fixture',model='fixture',api_mode='v1')
    adapter=AzureOpenAITransport(config)
    assert str(adapter.client.base_url)=='https://fixture.openai.azure.com/openai/v1/'
    adapter.client.close()
    for endpoint in ['http://fixture.openai.azure.com','https://evil.example','https://fixture.openai.azure.com?api-key=secret']:
        with pytest.raises(ValueError):ProviderConfig(kind='azure_openai',endpoint=endpoint)


def test_explicit_groq_fallback_shares_parent_budget_and_records_both_attempts(system):
    from investorpulse.rag_models import RouteDecision
    app=build(system);q=accepted(app.state.questions);t,b=tools(app,q)
    class Broken:
        def structured(self,*args,**kwargs):raise TimeoutError()
    class Fallback:
        def structured(self,*args,**kwargs):return {'intent':'unsupported','reason':'fixture'},10
    primary=ProviderConfig(key='fixture-azure',kind='azure_openai',model='fixture',deployment='fixture',endpoint='https://fixture.openai.azure.com',enabled=True,verified=True,daily_calls=100,daily_tokens=100000)
    fallback=ModelGateway(ProviderConfig(key='fixture-groq',enabled=True,verified=True,daily_calls=100,daily_tokens=100000),Fallback())
    gateway=ModelGateway(primary,Broken(),fallback=fallback)
    result=gateway.structured('route',{},RouteDecision,b)
    assert result.intent=='unsupported' and b.used()['calls']==2
    with app.state.store.connection() as db:
        rows=db.execute('SELECT provider,state,actual FROM usage_reservations ORDER BY rowid').fetchall()
        assert rows[0]['provider'].startswith('azure_openai:') and rows[0]['state']=='unknown'
        assert rows[1]['provider']=='groq' and rows[1]['actual']==10
        assert db.execute("SELECT COUNT(*) FROM events WHERE kind='provider_fallback'").fetchone()[0]==1


def test_fallback_does_not_bypass_invalid_structured_output_or_parent_limit(system):
    from investorpulse.rag_models import RouteDecision
    app=build(system);q=accepted(app.state.questions);t,b=tools(app,q,Limits(model_calls=1,daily_calls=100,daily_tokens=100000))
    class Broken:
        def structured(self,*args,**kwargs):raise TimeoutError()
    class Invalid:
        def structured(self,*args,**kwargs):return {'secret':'invalid'},10
    fallback=ModelGateway(ProviderConfig(key='fixture',enabled=True,verified=True,daily_calls=100,daily_tokens=100000),Invalid())
    primary=ModelGateway(ProviderConfig(key='fixture',enabled=True,verified=True,daily_calls=100,daily_tokens=100000),Broken(),fallback=fallback)
    with pytest.raises(DomainError,match='BUDGET_EXHAUSTED'):primary.structured('route',{},RouteDecision,b)
    q=accepted(app.state.questions);t,b=tools(app,q)
    primary=ModelGateway(ProviderConfig(key='fixture',enabled=True,verified=True,daily_calls=100,daily_tokens=100000),Invalid(),fallback=fallback)
    with pytest.raises(DomainError,match='PROVIDER_RESPONSE_INVALID'):primary.structured('route',{},RouteDecision,b)
    assert b.used()['calls']==1


def test_passage_allowance_is_shared_across_tool_attempts(system):
    app=build(system);q=accepted(app.state.questions);t,b=tools(app,q,Limits(passages=1))
    version=app.state.corpus.versions.active_id()
    t.search_official_passages(PassageRequest(topic='SIP/AutoPay',query='mandate',corpus_version=version))
    with pytest.raises(DomainError,match='BUDGET_EXHAUSTED'):
        t.search_official_passages(PassageRequest(topic='SIP/AutoPay',query='bank',corpus_version=version))


def test_explicit_unlimited_daily_allowance_keeps_per_response_ceiling(system):
    from investorpulse.config import ceiling
    app=build(system);q=accepted(app.state.questions);t,b=tools(app,q,Limits(model_calls=1,daily_calls=-1,daily_tokens=-1))
    assert ceiling('unlimited')==-1
    b.reserve_model('fixture',1000000)
    with pytest.raises(DomainError,match='BUDGET_EXHAUSTED'):b.reserve_model('fixture',1)


def test_human_edits_cannot_select_another_scheme_source(system):
    from investorpulse.domain import HumanReply
    app=build(system);approve(app.state.corpus.versions,'nav-fixture-b');activate(app.state.corpus.versions)
    questions,w,g=services(app);q=accepted(questions,'What is the NAV?','fixture-a');questions.work_once()
    with pytest.raises(DomainError,match='SOURCE_SCOPE'):
        questions.edit(q.id,HumanReply(version=1,text='The NAV is INR 10.25.',source_id='nav-fixture-b',verified_claims=True))


def test_human_edits_cannot_replace_a_requested_year_with_another_snapshot(system):
    from investorpulse.domain import HumanReply
    app=build(system);questions,w,g=services(app);q=accepted(questions,'What is the NAV as of 2020?','fixture-a');questions.work_once()
    with pytest.raises(DomainError,match='SOURCE_DATE_SCOPE'):
        questions.edit(q.id,HumanReply(version=1,text='The NAV is INR 10.25.',source_id='nav-fixture-a',verified_claims=True))


def test_future_nav_request_is_limited_without_a_model_call(system):
    app=build(system);questions,w,g=services(app)
    q=accepted(questions,'What will the NAV be tomorrow?','fixture-a');questions.work_once()
    assert questions.get(q.id).status=='policy_limited' and questions.get(q.id).reply is None



def test_provider_timeout_is_capped_by_remaining_parent_deadline(system):
    from investorpulse.rag_models import RouteDecision
    app=build(system);q=accepted(app.state.questions);t,b=tools(app,q,Limits(active_seconds=5,daily_calls=100,daily_tokens=100000))
    class Transport:
        def structured(self,stage,payload,schema,max_tokens,*,timeout):
            self.timeout=timeout;return {'intent':'unsupported','reason':'fixture'},10
    transport=Transport();gateway=ModelGateway(ProviderConfig(key='fixture',enabled=True,verified=True,daily_calls=100,daily_tokens=100000),transport)
    gateway.structured('route',{},RouteDecision,b)
    assert 0<transport.timeout<=5


@pytest.mark.parametrize('kind',['password','pin','api_key','name'])
def test_credentials_and_explicit_identity_are_blocked_before_storage(system,kind):
    app,*_=system
    values={'password':'my password is '+'fixture-secret','pin':'my UPI PIN is '+str(1234),'api_key':'my key is gsk_'+'F'*24,'name':'my name is '+'FixturePerson'}
    with pytest.raises(DomainError,match='PRIVACY_BLOCKED'):accepted(app.state.questions,values[kind])
    with app.state.store.connection() as db:
        assert db.execute('SELECT COUNT(*) FROM questions').fetchone()[0]==0


@pytest.fixture
def exit_terms_system(tmp_path):
    """The shared fixture plus one labelled exit-load passage for fixture-b (fixture-a deliberately has none)."""
    import dataclasses
    import test_corpus_versions as base
    from fastapi.testclient import TestClient
    from investorpulse.api import create_app
    from investorpulse.config import Settings
    preparation,research=base.prepared(tmp_path);passages=json.loads((preparation/'passages.json').read_text())
    passages.append(dict(passage_id='fixture-exit',role='scheme_terms',scheme_ids=['fixture-b'],topic_tags=['Exit load'],text='Exit load is 1% if redeemed within 7 days; nil after 7 days.',
        heading_ancestry=['Exit load'],source_id='help',location={'format':'html','section':3},document_date=None,effective_dates=[],checked_at='2026-12-20',disposition='reviewable',quality_reasons=[]))
    passages.append(dict(passage_id='fixture-exit-definition',role='education',scheme_ids=[],topic_tags=['MF expenses'],
        text='Exit load is a fee charged when mutual fund units are redeemed before the specified period.',
        heading_ancestry=['What is exit load?'],source_id='help',location={'format':'html','section':4},document_date=None,
        effective_dates=[],checked_at='2026-12-20',disposition='reviewable',quality_reasons=[]))
    (preparation/'passages.json').write_text(json.dumps(passages));receipt=json.loads((preparation/'receipt.json').read_text())
    receipt['output_hashes']['passages.json']=hashlib.sha256((preparation/'passages.json').read_bytes()).hexdigest();(preparation/'receipt.json').write_text(json.dumps(receipt))
    settings=Settings(tmp_path/'app.sqlite',research,'fixture-'+uuid.uuid4().hex,preparation)
    app=create_app(settings,worker=False)
    with TestClient(app) as client:yield app,client,{},{},settings


def exit_select(app,text,scheme):
    c=app.state.corpus.versions;approve(c,'nav-'+scheme);approve(c,'fixture-exit');activate(c)
    q=accepted(app.state.questions);t,b=tools(app,q);version=c.active_id()
    gateway=ModelGateway(ProviderConfig());route=Orchestrator(t,gateway).route(text,scheme,version,b)
    return route,RagService(t,gateway,b).select(RagRequest(question_id=q.id,input_revision=1,text=text,corpus_version=version,route=route))


def test_compound_exit_load_with_terms_reports_every_other_requested_field(exit_terms_system):
    route,selection=exit_select(exit_terms_system[0],'What is the NAV and exit load of fixture-b?','fixture-b')
    assert route.fields==['nav','exit_load']
    # The scheme-terms passage answers the condition; the NAV that was also asked is explicit, never dropped.
    assert selection.evidence_ids==['fixture-exit'] and selection.outcome=='partial' and selection.unresolved_scopes==['nav']


def test_single_exit_load_question_stays_fully_supported_by_terms(exit_terms_system):
    route,selection=exit_select(exit_terms_system[0],'What is the exit load of fixture-b on day 7?','fixture-b')
    assert route.fields==['exit_load']
    assert selection.outcome=='supported' and selection.unresolved_scopes==[] and selection.evidence_ids==['fixture-exit']


def test_compound_exit_load_without_terms_releases_only_the_verified_part_as_partial(exit_terms_system):
    app,*_=exit_terms_system;c=app.state.corpus.versions;approve(c,'nav-fixture-a');activate(c)
    questions,w,g=services(app);q=accepted(questions,'What is the NAV and exit load of fixture-a?','fixture-a');questions.work_once();result=questions.get(q.id)
    assert result.reply and 'INR 10.25' in result.reply.text and 'exit' not in result.reply.text.lower()
    assert result.workflow_outcome=='partial' and result.coverage=='partial' and result.unresolved_scopes==['exit_load']
    assert result.status=='needs_review' and 'remaining details' in result.notice
    artifact=w.trace(q.id)['checked_artifacts'][0];assert artifact['family']=='typed-v2' and artifact['reason']=='conditional_term_needs_complete_evidence'


def test_compound_exit_load_with_no_evidence_at_all_is_a_gap_for_every_field(exit_terms_system):
    app,*_=exit_terms_system;c=app.state.corpus.versions;approve(c,'nav-fixture-b');activate(c)   # identity exists; no BER fact and no admitted terms
    questions,w,g=services(app);q=accepted(questions,'What is the BER and exit load of fixture-b?','fixture-b');questions.work_once();result=questions.get(q.id)
    assert result.reply is None and result.workflow_outcome=='evidence_gap' and result.unresolved_scopes==['ber','exit_load']


def test_approved_explainer_tool_is_read_only_even_when_the_excerpt_is_invalid(system):
    app=build(system);q=accepted(app.state.questions);t,b=tools(app,q);version=app.state.corpus.versions.active_id()
    source=t.search_official_passages(PassageRequest(topic='SIP/AutoPay',query='mandate',corpus_version=version)).evidence[0].source;key='support:sip-autopay:setup-mandate'
    data={'policy_version':POLICY,'sources':[source.model_dump()],'excerpt':'Confirm the mandate in your bank app.','excerpt_source_ids':[source.id]}
    approval={'artifact_hash':'tampered','version':1,'excerpt_hash':digest(data['excerpt']),'decision':'approve'}
    with app.state.store.connection() as db:db.execute('INSERT INTO approved_explainers VALUES(?,?,?,?,?,?,?)',('tampered-explainer',key,1,digest(data),json.dumps(data),'active',json.dumps(approval)))
    def snapshot():
        with app.state.store.connection() as db:return tuple(db.execute('SELECT status,hash,data,approval FROM approved_explainers WHERE id=?',('tampered-explainer',)).fetchone())
    before=snapshot()
    result=t.get_approved_explainer(ExplainerRequest(canonical_key=key,corpus_version=version,policy_version=POLICY))
    assert result.trace.outcome=='stale' and result.trace.gaps==['stale_approved_excerpt'] and not result.evidence
    assert snapshot()==before and before[0]=='active'


def test_family_disable_switch_is_configured_validated_and_recorded(system,monkeypatch,tmp_path):
    import dataclasses
    from fastapi.testclient import TestClient
    from investorpulse.api import create_app
    from investorpulse.config import Settings
    app,_,_,_,settings=system
    monkeypatch.setenv('INVESTORPULSE_PROXY_TOKEN','t'*32);monkeypatch.setenv('INVESTORPULSE_DB_PATH',str(tmp_path/'switch.sqlite'))
    monkeypatch.setenv('INVESTORPULSE_DISABLED_FAMILIES','typed-v2, generated-v1')
    assert Settings.load().disabled_families=={'typed-v2','generated-v1'}
    monkeypatch.setenv('INVESTORPULSE_DISABLED_FAMILIES','typed-v2,not-a-family')
    with pytest.raises(ValueError,match='unknown reply family'):Settings.load()
    monkeypatch.delenv('INVESTORPULSE_DISABLED_FAMILIES');assert Settings.load().disabled_families==frozenset()
    # The production composition root hands the configured switch to the workflow that gates publication.
    off=create_app(dataclasses.replace(settings,disabled_families=frozenset({'typed-v2'})),worker=False)
    with TestClient(off):
        assert off.state.questions.workflow.policy.disabled=={'typed-v2'}
        c=off.state.corpus.versions;approve(c,'nav-fixture-a');activate(c)
        q=accepted(off.state.questions,'What is the NAV?','fixture-a');off.state.questions.work_once();withheld=off.state.questions.get(q.id)
        assert withheld.reply is None and withheld.status=='needs_review'
        with off.state.store.connection() as db:assert db.execute('SELECT COUNT(*) FROM publications WHERE question_id=?',(q.id,)).fetchone()[0]==0
    # An enabled family records the (empty) switch state in its release decision.
    on=build(system);questions,w,g=services(on);q=accepted(questions,'What is the NAV?','fixture-a');questions.work_once()
    with on.state.store.connection() as db:
        release=json.loads(db.execute('SELECT data FROM publications WHERE question_id=?',(q.id,)).fetchone()[0])['release']
    assert release['disabled_families']==[]

@pytest.mark.parametrize('selected', [None, 'fixture-a', 'fixture-b'])
@pytest.mark.parametrize('text', ['What does exit load mean?', 'what does exit load means', 'What do you mean by exit load?',
    'Define exit load.', 'What is an exit load?', 'What is the meaning of exit load?', 'How does exit load work?',
    'Explain exit load in mutual funds.'])
def test_general_exit_load_definition_does_not_require_a_scheme(system,text,selected):
    app=build(system);q=accepted(app.state.questions,text);t,b=tools(app,q)
    route=Orchestrator(t,ModelGateway(ProviderConfig())).route(text,selected,app.state.corpus.versions.active_id(),b)
    assert route.intent=='support' and route.scheme_id is None and route.topic=='MF expenses'
    assert route.procedure=='What is exit load?' and route.reason=='fund_concept_scope'


def test_exit_load_rate_still_needs_a_verified_scheme(system):
    app=build(system);q=accepted(app.state.questions,'What is the exit load rate?');t,b=tools(app,q)
    route=Orchestrator(t,ModelGateway(ProviderConfig())).route(q.text,None,app.state.corpus.versions.active_id(),b)
    assert route.intent=='clarification' and route.reason=='scheme_required'

@pytest.mark.parametrize('text', ['What does exit load mean after ten days?', 'What does exit load mean for an unknown scheme?',
    'How does exit load work after 7 days?', 'Explain exit load and NAV.', 'What does exit load mean for my fund?'])
def test_exit_load_definition_does_not_silently_drop_conditions_or_unknown_scheme(system,text):
    app=build(system);q=accepted(app.state.questions,text);t,b=tools(app,q)
    route=Orchestrator(t,ModelGateway(ProviderConfig())).route(text,None,app.state.corpus.versions.active_id(),b)
    assert route.intent=='clarification' and route.reason=='scheme_required'


def test_exit_load_definition_recovers_after_an_old_fund_clarification(exit_terms_system):
    from investorpulse.domain import Clarification, QuestionStatus
    app=exit_terms_system[0];c=app.state.corpus.versions
    approve(c,'nav-fixture-a');approve(c,'fixture-exit-definition');activate(c)
    questions,_,gateway=services(app,generated=False)
    owner=str(uuid.uuid4());q=questions.ask(owner,Ask(text='what does exit load means',key=str(uuid.uuid4())))
    # Reproduce an existing thread saved by the former router, then select a registered fund with no admitted terms.
    q.status=QuestionStatus.CLARIFICATION
    with app.state.store.connection() as db:
        db.execute('DELETE FROM jobs WHERE question_id=?',(q.id,))
        db.execute('UPDATE questions SET data=? WHERE id=?',(q.model_dump_json(),q.id))
    questions.clarify(q.id,owner,Clarification(fund_id='fixture-a',version=q.version));questions.work_once()
    result=questions.get(q.id,owner)
    assert result.status=='answered' and result.reply.source.location=={'format':'html','section':4}
    assert 'fee charged' in result.reply.text and result.reply.method=='automatic'
    assert not gateway.enabled
    c.retire('fixture-exit-definition',EvidenceRetirement(candidate_hash=c.preview('fixture-exit-definition')['candidate_hash'],reason='superseded'))
    assert questions.get(q.id,owner).reply is None
