"""Action-specific approvals/recovery with synthetic targets and transport fixtures."""
from dataclasses import replace
import hashlib
import json
import time
import pytest
from investorpulse.domain import DomainError
from investorpulse.effects import Effects, EffectDecision, PrepareEffect
from investorpulse.workspace import WorkspaceConfig,WorkspaceClient,GuardedTransport
from test_weekly import system,imported,run,publish

class FakeWorkspace:
    def __init__(self, failure=None):self.calls=[];self.failure=failure;self.records={};self.body=''
    def discover(self):return {'authorization':{'connected':True,'dry_run':False,'docs_append_enabled':True,'gmail_draft_enabled':True,'granted_scopes':['https://www.googleapis.com/auth/documents','https://www.googleapis.com/auth/gmail.compose']}}
    def call(self,name,args):
        self.calls.append((name,args))
        if args.get('dry_run'):
            assert not args.get('confirm_append') and not args.get('confirm_create_draft')
            if name=='google_docs_append_text':
                text={'none':'','newline':'\n','blank_line':'\n\n'}[args['separator']]+args['text']
                return {'status':'dry_run','target_access_checked':False,'document_id':args['document_id'],'preview':text,'characters_added':len(text)}
            return {'status':'dry_run','target_access_checked':False,'preview':{k:args[k] for k in ('to','subject','body')} | {'cc':[],'bcc':[]}}
        if name=='gmail_get_operation_status':return self.records.get(args['idempotency_key'],{'status':'ok','operation_state':'not_found'})
        if name=='google_docs_read_document':return {'status':'ok','document_id':args['document_id'],'text':self.body,'tab_id':args.get('tab_id')}
        assert args['dry_run'] is False and (args.get('confirm_append') or args.get('confirm_create_draft'))
        if name=='google_docs_append_text':
            self.body+='\n\n'+args['text'];result={'status':'appended','document_id':args['document_id'],'characters_added':len({'none':'','newline':'\n','blank_line':'\n\n'}[args['separator']]+args['text'])}
        else:
            assert name=='gmail_create_draft';result={'status':'draft_created','draft_id':'fixture_draft'}
            normalized={k:args[k] for k in ('to','subject','body')} | {'cc':[],'bcc':[]}
            hash=hashlib.sha256(json.dumps(normalized,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
            self.records[args['idempotency_key']]={'status':'ok','operation_state':'succeeded','payload_hash':hash,'draft_id':'fixture_draft'}
        if self.failure:raise DomainError(self.failure,'Labelled transport fixture')
        return result

@pytest.fixture
def effects(system):
    app,client,public,reviewer,settings=system;imported(app);weekly=run(app);pulse=publish(app,app.state.weekly.get(weekly.pulse_id))
    config=WorkspaceConfig(token='fixture-token',document_id='fixture_doc',recipients=('reviewer@example.com',),live_enabled=True)
    transport=FakeWorkspace();service=Effects(app.state.store,app.state.weekly,app.state.weekly_workflow.explainers,transport,config)
    return service,pulse,transport,app,client,public,reviewer

def prepare(service,pulse,kind='gmail_draft'):
    return service.prepare(PrepareEffect(kind=kind,artifact_kind='pulse',artifact_id=pulse.id,artifact_version=pulse.version))

def approve(service,effect):
    return service.decide(effect.id,EffectDecision(version=effect.version,payload_hash=effect.payload_hash,decision='approve',exact_preview_reviewed=True))

def test_previews_are_immutable_and_action_approvals_are_independent(effects):
    s,p,t,*_=effects;docs=prepare(s,p,'docs_append');mail=prepare(s,p)
    assert prepare(s,p).id==mail.id and len(t.calls)==2
    assert docs.state==mail.state=='prepared' and docs.payload['text'].startswith('[InvestorPulse action ')
    assert approve(s,docs).state=='approved' and s.get(mail.id).state=='prepared'
    confirmed=s.dispatch(docs.id);assert confirmed.state=='confirmed' and s.get(mail.id).state=='prepared'
    calls=len(t.calls);assert s.dispatch(docs.id).state=='confirmed' and len(t.calls)==calls

@pytest.mark.parametrize('change',['hash','version','review'])
def test_stale_or_unreviewed_action_decision_cannot_dispatch(effects,change):
    s,p,t,*_=effects;e=prepare(s,p);args={'version':e.version,'payload_hash':e.payload_hash,'decision':'approve','exact_preview_reviewed':True}
    args.update({'payload_hash':'wrong'} if change=='hash' else {'version':99} if change=='version' else {'exact_preview_reviewed':False})
    with pytest.raises(DomainError):s.decide(e.id,EffectDecision(**args))
    with pytest.raises(DomainError):s.dispatch(e.id)
    assert len(t.calls)==1 and s.get(e.id).state=='prepared'

@pytest.mark.parametrize('kind',['docs_append','gmail_draft'])
def test_lost_response_reconciles_without_repeating_write(effects,kind):
    s,p,t,*_=effects;e=approve(s,prepare(s,p,kind));t.failure='OUTCOME_UNKNOWN'
    assert s.dispatch(e.id).state=='unknown'
    with pytest.raises(DomainError):s.dispatch(e.id)
    with pytest.raises(DomainError):s.prepare(PrepareEffect(kind=kind,artifact_kind='pulse',artifact_id=p.id,artifact_version=p.version,separator='newline')) if kind=='docs_append' else s.dispatch(e.id)
    result=s.reconcile(e.id);assert result.state=='confirmed'
    assert sum(name==s.tool(kind) and not args.get('dry_run') for name,args in t.calls)==1
    if kind=='gmail_draft':assert result.outcome['sent'] is False

@pytest.mark.parametrize('evidence',['not_found','wrong_hash','wrong_ref'])
def test_missing_or_mismatched_gmail_evidence_remains_uncertain(effects,evidence):
    s,p,t,*_=effects;e=approve(s,prepare(s,p));t.failure='OUTCOME_UNKNOWN';s.dispatch(e.id)
    if evidence=='not_found':t.records.clear()
    elif evidence=='wrong_hash':t.records[e.operation_key]['payload_hash']='wrong'
    else:t.records[e.operation_key]['draft_id']='invalid/id'
    assert s.reconcile(e.id).state=='reconciliation_required'
    with pytest.raises(DomainError):s.dispatch(e.id)

@pytest.mark.parametrize('kind',['docs_append','gmail_draft'])
def test_restart_or_restored_dispatch_intent_never_retries_write(effects,kind):
    s,p,t,*_=effects;e=approve(s,prepare(s,p,kind));e.state='dispatching'
    with s.store.connection() as db:db.execute('UPDATE effects SET data=?,lease_until=0 WHERE id=?',(e.model_dump_json(),e.id))
    restarted=Effects(s.store,s.weekly,s.explainers,t,s.config)
    assert restarted.work_once() and restarted.get(e.id).state=='unknown' and len(t.calls)==1
    assert not restarted.work_once()

@pytest.mark.parametrize('failure',['APPEND_DISABLED','OUTCOME_UNKNOWN'])
def test_definitive_refusal_and_uncertain_response_have_distinct_states(effects,failure):
    s,p,t,*_=effects;e=approve(s,prepare(s,p,'docs_append'));t.failure=failure
    assert s.dispatch(e.id).state==('failed' if failure=='APPEND_DISABLED' else 'unknown')


def test_tampered_payload_and_changed_destination_are_blocked(effects):
    s,p,t,*_=effects;e=approve(s,prepare(s,p));s.config=replace(s.config,recipients=('another@example.com',))
    with pytest.raises(DomainError,match='EFFECT_TARGET_CHANGED'):s.dispatch(e.id)
    s.config=replace(s.config,recipients=('reviewer@example.com',));e.payload['body']+='tampered'
    with s.store.connection() as db:db.execute('UPDATE effects SET data=? WHERE id=?',(e.model_dump_json(),e.id))
    with pytest.raises(DomainError,match='VERSION_CONFLICT'):s.dispatch(e.id)
    assert len(t.calls)==1


def test_pending_pulse_cannot_prepare_and_global_gate_blocks_live_effects(effects):
    s,p,t,*_=effects
    with s.store.connection() as db:db.execute("UPDATE pulses SET data=json_set(data,'$.status','draft') WHERE id=?",(p.id,))
    with pytest.raises(DomainError,match='ARTIFACT_NOT_APPROVED'):prepare(s,p)
    assert t.calls==[]
    with s.store.connection() as db:db.execute("UPDATE pulses SET data=json_set(data,'$.status','published') WHERE id=?",(p.id,))
    e=approve(s,prepare(s,p));s.config=replace(s.config,live_enabled=False)
    with pytest.raises(DomainError,match='EFFECTS_DISABLED'):s.dispatch(e.id)
    assert len(t.calls)==1


def test_api_denies_public_and_preserves_separate_effect_approval(effects):
    s,p,t,app,client,h,r=effects;app.state.effects.client=t;app.state.effects.config=s.config
    payload={'kind':'gmail_draft','artifact_kind':'pulse','artifact_id':p.id,'artifact_version':p.version}
    assert client.post('/internal/effects',headers=h,json=payload).status_code==403
    assert client.get('/internal/effects',headers=h).status_code==403
    # The application service is deliberately captured at composition; use its configured test target.
    app.state.effects.config=s.config
    result=client.post('/internal/effects',headers=r,json=payload);assert result.status_code==201
    e=result.json();assert e['state']=='prepared'
    assert client.post('/internal/effects/'+e['id']+'/dispatch',headers=r).status_code==422
    assert app.state.weekly.get(p.id).status=='published'


def test_forbidden_workspace_tools_fail_before_network():
    client=WorkspaceClient(WorkspaceConfig())
    for tool in ['gmail_send_email','gmail_send_draft','google_docs_create_document','google_docs_replace_text']:
        with pytest.raises(DomainError,match='MCP_CALL_DENIED'):client.call(tool,{})


@pytest.mark.parametrize('code,cleanup_failure,expected',[
    ('CONFIRMATION_REQUIRED',False,'CONFIRMATION_REQUIRED'),
    ('AUTH_REQUIRED',False,'AUTH_REQUIRED'),
    ('OUTCOME_UNKNOWN',False,'OUTCOME_UNKNOWN'),
    ('CONFIRMATION_REQUIRED',True,'MCP_UNAVAILABLE'),
])
def test_sdk_task_group_preserves_tool_refusal_without_hiding_cleanup_failure(monkeypatch,code,cleanup_failure,expected):
    from contextlib import asynccontextmanager
    from types import SimpleNamespace
    from mcp import types
    import investorpulse.workspace as module

    @asynccontextmanager
    async def transport(*args,**kwargs):
        try:yield None,None,None
        except DomainError as error:
            failures=[ExceptionGroup('session',[error])]
            if cleanup_failure:failures.append(ValueError('fixture cleanup failed'))
            raise ExceptionGroup('transport',failures)

    class Session:
        def __init__(self,*args,**kwargs):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*args):return False
        async def initialize(self):pass
        async def list_tools(self,**kwargs):
            return SimpleNamespace(tools=[SimpleNamespace(name='gmail_create_draft',inputSchema={'type':'object'})],nextCursor=None)
        async def call_tool(self,*args):
            return types.CallToolResult(content=[],structuredContent={'status':'error','code':code},isError=True)

    monkeypatch.setattr(module,'streamable_http_client',transport)
    monkeypatch.setattr(module,'ClientSession',Session)
    client=WorkspaceClient(WorkspaceConfig(endpoint='https://fixture.example/mcp',token='fixture-token'))
    with pytest.raises(DomainError,match=expected):client.call('gmail_create_draft',{})


def test_preview_mismatch_is_not_saved_or_approved(effects):
    s,p,t,*_=effects;original=t.call
    def wrong(name,args):
        result=original(name,args);result['preview']['body']='Changed by fixture server';return result
    t.call=wrong
    with pytest.raises(DomainError,match='PREVIEW_MISMATCH'):prepare(s,p)
    assert s.list()==[]


def test_disconnected_or_dry_run_server_blocks_before_dispatch_intent(effects):
    s,p,t,*_=effects;e=approve(s,prepare(s,p));t.discover=lambda:{'authorization':{'connected':True,'dry_run':True,'gmail_draft_enabled':True}}
    with pytest.raises(DomainError,match='EFFECT_CAPABILITY'):s.dispatch(e.id)
    assert s.get(e.id).state=='approved' and len(t.calls)==1


def test_transport_blocks_confirmation_override_and_forbidden_tool():
    import anyio,httpx
    calls=[];endpoint='https://fixture.example/mcp';args={'dry_run':True,'confirm_create_draft':False}
    boundary=GuardedTransport(endpoint,{'gmail_create_draft':args},httpx.MockTransport(lambda request:calls.append(request) or httpx.Response(200,json={})))
    async def denied(name,body):
        request=httpx.Request('POST',endpoint,json={'method':'tools/call','params':{'name':name,'arguments':body}})
        with pytest.raises(DomainError,match='MCP_CALL_DENIED'):await boundary.handle_async_request(request)
    anyio.run(denied,'gmail_create_draft',{'dry_run':False,'confirm_create_draft':True})
    anyio.run(denied,'gmail_send_email',args)
    assert calls==[]


def test_worker_backoff_preserves_approval_without_recording_a_write_attempt(effects):
    s,p,t,*_=effects;e=approve(s,prepare(s,p));t.discover=lambda:{'authorization':{'connected':False,'dry_run':True}}
    assert not s.work_once() and s.get(e.id).state=='approved'
    assert s.get(e.id).outcome['dispatch_attempted'] is False
    assert not s.work_once() and len(t.calls)==1

@pytest.mark.parametrize('mode',['absent','duplicate_marker','wrong_tab'])
def test_bounded_doc_read_does_not_confirm_absence_duplicates_or_another_tab(effects,mode):
    s,p,t,*_=effects;e=approve(s,prepare(s,p,'docs_append'));t.failure='OUTCOME_UNKNOWN';s.dispatch(e.id)
    if mode=='absent':t.body='A bounded unrelated document excerpt.'
    elif mode=='duplicate_marker':t.body+='\n'+e.payload['text'].split('\n',1)[0]+'\nAnother partial block.'
    else:
        original=t.call
        t.call=lambda name,args:original(name,args) | {'document_id':'another_doc'}
    assert s.reconcile(e.id).state=='reconciliation_required'
    with pytest.raises(DomainError):s.dispatch(e.id)


def test_another_artifact_cannot_bypass_an_uncertain_action_on_the_same_target(effects):
    from investorpulse.weekly import projection_hash
    s,p,t,*_=effects;e=approve(s,prepare(s,p));t.failure='OUTCOME_UNKNOWN';assert s.dispatch(e.id).state=='unknown'
    another=p.model_copy(update={'id':'fixture-another-published-artifact'});another.payload_hash=projection_hash(another)
    with s.store.connection() as db:db.execute('INSERT INTO pulses VALUES(?,?)',(another.id,another.model_dump_json()))
    with pytest.raises(DomainError,match='RECONCILIATION_REQUIRED'):prepare(s,another)
    assert len(t.calls)==2


def test_google_scopes_authorize_draft_and_append_independently(effects):
    s,p,t,*_=effects;docs=approve(s,prepare(s,p,'docs_append'));mail=approve(s,prepare(s,p))
    t.discover=lambda:{'authorization':{'connected':True,'dry_run':False,'docs_append_enabled':True,'gmail_draft_enabled':True,'granted_scopes':['https://www.googleapis.com/auth/gmail.compose']}}
    with pytest.raises(DomainError,match='EFFECT_CAPABILITY'):s.dispatch(docs.id)
    assert s.dispatch(mail.id).state=='confirmed' and s.get(docs.id).state=='approved'
    assert sum(name=='google_docs_append_text' and not args.get('dry_run') for name,args in t.calls)==0
