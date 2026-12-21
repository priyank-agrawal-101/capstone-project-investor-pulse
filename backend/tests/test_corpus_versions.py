"""Labelled source fixtures exercising P1.3/P1.4 through real application services."""
import hashlib
import json
from pathlib import Path
import uuid

from fastapi.testclient import TestClient
import pytest

from investorpulse.api import create_app
from investorpulse.config import Settings
from investorpulse.domain import CandidateDecision, CorpusActivation, DomainError, EvidenceRetirement
from investorpulse.store import Store
from investorpulse.corpus_versions import CorpusVersions


def prepared(root):
    directory = root / 'data/preparation/fixture'
    directory.mkdir(parents=True)
    sources = []
    for id, url in [('fund', 'https://www.amfiindia.com/spages/NAVAll.txt'), ('help', 'https://groww.in/help/fixture')]:
        path = root / (id+'.bin')
        path.write_bytes(('labelled official-source fixture '+id).encode())
        sources.append(dict(snapshot_id=id,source_id=id,url=url,resolved_url=url,citation_url=url,
                            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),snapshot_path=path.name,checked_at='2026-12-20',authority='fixture'))
    identities = [dict(scheme_id=id,name=id+' Example Direct Growth',scheme_code=str(index),isin='FIXTURE'+str(index),plan='Direct',option='Growth',verification='unique_code_isin_plan',aliases=[id]) for index,id in enumerate(['fixture-a','fixture-b'])]
    facts = [dict(fact_id='nav-'+id,scheme_id=id,field='nav',value='10.25',unit='INR',availability='available',conditions=None,
                  disposition='reviewable',source_id='fund',location={'format':'csv','row':index},effective_date='2026-12-18',document_date=None,date_basis='effective',checked_at='2026-12-20',quality_reasons=[]) for index,id in enumerate(['fixture-a','fixture-b'])]
    facts.append(facts[0] | {'fact_id':'nav-duplicate','value':'11.25'})
    passages = [dict(passage_id='fixture-procedure',role='support',scheme_ids=[],topic_tags=['SIP/AutoPay'],text='Open the mandate section and select your bank. Confirm the mandate in your bank app.',heading_ancestry=['How can I set up a mandate?'],source_id='help',location={'format':'html','section':1},document_date=None,effective_dates=[],checked_at='2026-12-20',disposition='reviewable',quality_reasons=[]),
                dict(passage_id='fixture-distractor',role='scheme_terms',scheme_ids=['fixture-b'],topic_tags=['SIP/AutoPay'],text='Confirm the mandate for fixture B only.',heading_ancestry=['Mandate'],source_id='help',location={'format':'html','section':2},document_date=None,effective_dates=[],checked_at='2026-12-20',disposition='reviewable',quality_reasons=[])]
    records = {'sources':sources,'identities':identities,'facts':facts,'passages':passages,'documents':[], 'coverage':[{'scheme_id':i['scheme_id']} for i in identities],'gaps':[{'reason':'labelled fixture gap'}],'conflicts':[],'quarantine':[]}
    hashes = {}
    for name, content in records.items():
        p = directory/(name+'.json'); p.write_text(json.dumps(content)); hashes[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
    (directory/'receipt.json').write_text(json.dumps({'schema_version':'p1.preparation.v1','output_hashes':hashes,'extractor_version':'fixture-extract-v1','normalizer_version':'fixture-normalize-v1'}))
    research = root/'data/research';research.mkdir()
    return directory,research


@pytest.fixture
def system(tmp_path):
    preparation, research = prepared(tmp_path)
    settings=Settings(tmp_path/'app.sqlite',research,'fixture-'+uuid.uuid4().hex,preparation)
    app=create_app(settings,worker=False)
    public={'Authorization':'Bearer '+settings.proxy_token,'X-Owner':str(uuid.uuid4())}
    with TestClient(app) as client:
        yield app,client,public,{**public,'X-Role':'reviewer'},settings


def approve(corpus, id, **changes):
    preview=corpus.preview(id)
    request=CandidateDecision(candidate_hash=preview['candidate_hash'],decision='approve',role=preview['candidate']['role'],currency='dated' if preview['candidate']['role']=='fact' else 'snapshot',reviewed=True,**changes)
    return corpus.decide(id,request)


def activate(corpus):
    build=corpus.build()
    corpus.activate(build['id'],CorpusActivation(build_hash=build['build_hash'],expected_active=corpus.active_id()))
    return build


def ask(app,client,h,text='What is the NAV?',fund_id='fixture-a'):
    q=client.post('/questions',headers=h,json={'text':text,'fund_id':fund_id,'key':str(uuid.uuid4())}).json()
    app.state.questions.work_once()
    return client.get('/questions/'+q['id'],headers=h).json()


def test_review_activation_and_question_services_share_typed_and_procedure_evidence(system):
    app,client,h,r,_=system;c=app.state.corpus.versions
    assert client.get('/knowledge',headers=h).json()==[]
    assert client.get('/internal/corpus/candidates',headers=h).status_code==403
    approve(c,'nav-fixture-a');approve(c,'fixture-procedure')
    assert client.get('/knowledge',headers=h).json()==[]
    build=activate(c)
    result=ask(app,client,h)
    assert result['status']=='answered' and 'INR 10.25' in result['reply']['text']
    assert result['reply']['source']['location']=={'format':'csv','row':0}
    assert result['corpus_version']==build['id']
    assert ask(app,client,h,'How can I set up a mandate?',None)['status']=='answered'
    assert c.lookup('fixture-a',['nav'])[0]['record']['value']=='10.25'
    assert build['receipt']['scheme_coverage'][1]['fields']['nav']=='gap'
    assert c.search('SIP/AutoPay','mandate')[0]['record']['passage_id']=='fixture-procedure'


def test_wrong_hash_conflicts_and_unresolved_document_dates_are_excluded(system):
    app,_,_,_,_=system;c=app.state.corpus.versions
    preview=c.preview('nav-fixture-a')
    request=CandidateDecision(candidate_hash='wrong',decision='approve',role='fact',currency='dated',reviewed=True)
    with pytest.raises(DomainError,match='VERSION_CONFLICT'):c.decide('nav-fixture-a',request)
    candidate=preview['candidate'] | {'conflicts':[{'reason':'fixture conflict'}]}
    with pytest.raises(DomainError,match='EVIDENCE_UNCERTAIN'):c.validate(candidate,request)
    candidate=preview['candidate'] | {'record':preview['candidate']['record'] | {'effective_date':None}}
    with pytest.raises(DomainError,match='SOURCE_STALE'):c.validate(candidate,request)
    candidate=preview['candidate'] | {'snapshot':preview['candidate']['snapshot'] | {'resolved_url':'https://evil.example/source'}}
    with pytest.raises(DomainError,match='SOURCE_BLOCKED'):c.validate(candidate,request)


def test_competing_fact_versions_fail_build_without_changing_active_pointer(system):
    app,_,_,_,_=system;c=app.state.corpus.versions
    approve(c,'nav-fixture-a');build=activate(c);approve(c,'nav-duplicate')
    with pytest.raises(DomainError,match='AMBIGUOUS_FACT'):c.build()
    assert c.active_id()==build['id']


def test_unrelated_addition_preserves_answer_and_retirement_withdraws_only_dependency(system):
    app,client,h,_,_=system;c=app.state.corpus.versions
    approve(c,'nav-fixture-a');first=activate(c);answer=ask(app,client,h)
    approve(c,'fixture-procedure');activate(c)
    assert app.state.questions.get(answer['id']).reply is not None
    preview=c.preview('nav-fixture-a')
    c.retire('nav-fixture-a',EvidenceRetirement(candidate_hash=preview['candidate_hash'],reason='superseded'))
    stale=app.state.questions.get(answer['id'])
    assert stale.reply is None and stale.evidence_stale
    assert c.lookup('fixture-a',['nav'])==[]
    with pytest.raises(DomainError,match='SOURCE_RETIRED'):
        c.activate(first['id'],CorpusActivation(build_hash=first['build_hash'],expected_active=c.active_id()))
    with app.state.store.connection() as db:
        assert db.execute('SELECT COUNT(*) FROM publications').fetchone()[0]==1


def test_exact_version_activation_and_source_release_fence(system,monkeypatch):
    app,client,h,_,_=system;c=app.state.corpus.versions
    approve(c,'nav-fixture-a');activate(c);build=c.build()
    with pytest.raises(DomainError,match='VERSION_CONFLICT'):
        c.activate(build['id'],CorpusActivation(build_hash=build['build_hash'],expected_active=None))
    original=app.state.questions.route
    def retire_during_route(q):
        candidate=original(q)
        c.retire('nav-fixture-a',EvidenceRetirement(candidate_hash=c.preview('nav-fixture-a')['candidate_hash'],reason='uncertain'))
        return candidate
    monkeypatch.setattr(app.state.questions,'route',retire_during_route)
    assert ask(app,client,h)['reply'] is None


def test_bm25_filters_scheme_scope_before_ranking(system):
    app,_,_,_,_=system;c=app.state.corpus.versions
    approve(c,'fixture-procedure');approve(c,'fixture-distractor');activate(c)
    ids=lambda rows:{r['record']['passage_id'] for r in rows}
    assert ids(c.search('SIP/AutoPay','mandate',scheme='fixture-a'))=={'fixture-procedure'}
    assert ids(c.search('SIP/AutoPay','mandate',scheme='fixture-b'))=={'fixture-procedure','fixture-distractor'}
    assert c.search('KYC','mandate')==[]


def test_preparation_and_snapshot_tampering_never_partially_imports(tmp_path):
    preparation,_=prepared(tmp_path);store=Store(tmp_path/'app.sqlite');c=CorpusVersions(store)
    (tmp_path/'help.bin').write_text('tampered')
    with pytest.raises(DomainError,match='HASH_MISMATCH'):c.import_prepared(preparation,tmp_path)
    assert c.candidates()==[]
    with store.connection() as db:assert db.execute('SELECT COUNT(*) FROM source_snapshots').fetchone()[0]==0


def test_restart_duplicate_clarification_and_single_signal(system):
    app,client,h,_,settings=system;c=app.state.corpus.versions
    approve(c,'nav-fixture-a');activate(c)
    payload={'text':'What is the NAV?','key':str(uuid.uuid4())}
    q=client.post('/questions',headers=h,json=payload).json();app.state.questions.work_once()
    q=client.get('/questions/'+q['id'],headers=h).json();assert q['status']=='clarification_required'
    assert client.post('/questions',headers=h,json=payload).json()['id']==q['id']
    assert client.post('/questions/'+q['id']+'/clarifications',headers=h,json={'fund_id':'fixture-a','version':q['version']}).status_code==200
    restarted=create_app(settings,worker=False);assert restarted.state.questions.work_once()
    answer=restarted.state.questions.get(q['id'],h['X-Owner']);assert answer.reply and answer.version==2
    for _ in range(2):assert restarted.state.questions.get(q['id'],h['X-Owner']).reply == answer.reply
    with app.state.store.connection() as db:
        assert db.execute('SELECT COUNT(*) FROM question_signals').fetchone()[0]==1
        assert db.execute('SELECT signal_key FROM question_signals').fetchone()[0]=='fixture-a:nav'
        assert db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0]==2


def test_protected_feedback_manifest_checks_precede_writes(system):
    app,client,h,r,_=system
    csv='date,rating,text,review_id\n2026-12-08,2,The payment status needs clearer guidance.,fixture-review\n'
    request={'csv':csv,'privacy_reviewed':True,'reuse_reviewed':True,'expected_sha256':'wrong','expected_count':1}
    assert client.post('/internal/review-imports',headers=r,json=request).status_code==409
    request['expected_sha256']=hashlib.sha256(csv.encode()).hexdigest();request['expected_count']=2
    assert client.post('/internal/review-imports',headers=r,json=request).status_code==409
    with app.state.store.connection() as db:assert db.execute('SELECT COUNT(*) FROM reviews').fetchone()[0]==0
    request['expected_count']=1
    assert client.post('/internal/review-imports',headers=h,json=request).status_code==403
    receipt=client.post('/internal/review-imports',headers=r,json=request).json()
    assert receipt['accepted']==1
    assert client.post('/internal/review-imports',headers=r,json=request).json()==receipt


def test_schema_migration_preserves_admitted_knowledge_and_publications(tmp_path):
    import sqlite3
    from investorpulse.domain import Knowledge, Source
    path=tmp_path/'v1.sqlite'
    source=Source(id='fixture-legacy',url='https://groww.in/help/fixture',date='2026-12-18',checked_at='2026-12-20',text='A fixture statement.')
    item=Knowledge(id='fixture-legacy',kind='faq',title='Fixture',topic='Statements',text=source.text,source=source,active=True)
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE knowledge(id TEXT PRIMARY KEY,data TEXT NOT NULL,hash TEXT NOT NULL)')
        db.execute('INSERT INTO knowledge VALUES(?,?,?)',(item.id,item.model_dump_json(),'fixture-hash'))
        db.execute('PRAGMA user_version=1')
    store=Store(path)
    with store.connection() as db:
        assert db.execute('PRAGMA user_version').fetchone()[0]==5
        assert json.loads(db.execute('SELECT data FROM knowledge').fetchone()[0])['active']
    corpus=CorpusVersions(store);build=activate(corpus)
    assert build['receipt']['legacy_count']==1


def test_revoked_candidate_is_withheld_without_waiting_for_another_build(system):
    app,client,h,_,_=system;c=app.state.corpus.versions
    approve(c,'nav-fixture-a');activate(c);answer=ask(app,client,h)
    c.decide('nav-fixture-a',CandidateDecision(candidate_hash=c.preview('nav-fixture-a')['candidate_hash'],decision='exclude',role='fact',currency='uncertain',reviewed=True))
    assert app.state.questions.get(answer['id']).reply is None
    assert c.lookup('fixture-a',['nav'])==[]


def test_build_hash_tampering_never_switches_the_active_pointer(system):
    app,_,_,_,_=system;c=app.state.corpus.versions
    approve(c,'nav-fixture-a');first=activate(c);build=c.build()
    with app.state.store.connection() as db:
        db.execute("UPDATE corpus_builds SET data='{}' WHERE id=?",(build['id'],))
    with pytest.raises(DomainError,match='INVALID_BUILD'):
        c.activate(build['id'],CorpusActivation(build_hash=build['build_hash'],expected_active=c.active_id()))
    assert c.active_id()==first['id']
