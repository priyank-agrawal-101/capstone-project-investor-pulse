"""Real public PD01 evidence: scope, conditional terms, budgets and withdrawal."""
import sqlite3
import json
from collections import Counter
import re
from pathlib import Path

import pytest

from admit_p1_corpus import reviewed_subset
from admit_pd01 import admit
from evaluate_p2 import run_question
from investorpulse.corpus import Corpus
from investorpulse.domain import Ask, CandidateDecision, CorpusActivation, DomainError, EvidenceRetirement, Source
from investorpulse.privacy import validate_evidence_reply
from investorpulse.provider import ModelGateway, ProviderConfig
from investorpulse.questions import Questions
from investorpulse.store import Store, digest
from investorpulse.evidence import EvidenceTools
from investorpulse.execution import Budget, Limits, initialize_run
from investorpulse.rag import POLICY, PROMPT
from investorpulse.rag_models import PassageRequest
from investorpulse.workflow import ResponseWorkflow

ROOT=Path(__file__).resolve().parents[2]


@pytest.fixture(scope='module')
def pd01_base(tmp_path_factory):
    directory=tmp_path_factory.mktemp('pd01-public-base')
    corpus=Corpus(Store(directory/'app.sqlite'),ROOT/'data/research')
    corpus.versions.import_prepared(ROOT/'data/preparation/p12-20261220-final',ROOT)
    reviewed_subset(corpus)
    build=corpus.versions.build();corpus.versions.activate(build['id'],CorpusActivation(build_hash=build['build_hash']))
    admit(corpus)
    return corpus.store.path


@pytest.fixture
def pd01(pd01_base,tmp_path):
    database=tmp_path/'app.sqlite'
    with sqlite3.connect(pd01_base) as source,sqlite3.connect(database) as target:source.backup(target)
    corpus=Corpus(Store(database),ROOT/'data/research')
    workflow=ResponseWorkflow(corpus,ModelGateway(ProviderConfig()),tmp_path/'checkpoints.sqlite')
    return corpus,Questions(corpus.store,corpus,workflow),workflow


def test_complete_ladder_preserves_units_and_excludes_disputed_or_unobserved_days(pd01):
    _,questions,_=pd01
    q,_=run_question(questions,'What is the Groww Liquid exit load on day 6?')
    assert q.reply and '0.0045%' in q.reply.text and 'applicable NAV' in q.reply.text
    for day in (7,8,15):
        q,_=run_question(questions,f'What is the Groww Liquid exit load on day {day}?')
        assert q.reply is None and q.workflow_outcome=='evidence_gap'


def test_minimum_multiples_wrong_plan_and_unknown_terms_do_not_become_zero(pd01):
    _,questions,_=pd01
    q,_=run_question(questions,'What is the minimum lump sum for Groww Small Cap?')
    assert q.reply and 'multiples of Re. 1' in q.reply.text and 'each Option separately' in q.reply.text
    for text in ('What is the minimum lump sum for Groww Small Cap Regular Growth?',
                 'What is the minimum SIP for HDFC Small Cap?',
                 'Is lump sum allowed for HDFC Defence?',
                 'What is the exit load for Groww Small Cap in 2024?'):
        q,_=run_question(questions,text)
        assert q.reply is None


def test_rupee_abbreviations_keep_real_sentence_cap_and_numeric_grounding():
    source=Source(id='labelled-currency',url='https://groww.in/help/labelled-currency',date='2026-12-21',
        checked_at='2026-12-21T00:00:00+00:00',text='Minimum Rs. 500; multiples of Re. 1. Each option applies separately.')
    text='Minimum Rs. 500; multiples of INR 1. Each option applies separately.'
    assert validate_evidence_reply(text,[source])==text
    with pytest.raises(DomainError,match='GROUNDING_BLOCKED'):
        validate_evidence_reply('Minimum Rs. 500; multiples of INR 5.',[source])
    with pytest.raises(DomainError,match='SHAPE_BLOCKED'):
        validate_evidence_reply(text+' Third sentence. Fourth sentence.',[source])


def test_holding_period_unit_case_is_equivalent_but_duration_is_not():
    source=Source(id='labelled-day-unit',url='https://groww.in/help/labelled-day-unit',date='2026-12-21',checked_at='2026-12-21',
                  text='Exit: 1% within 7 Days from allotment; Nil after 7 Days.')
    assert validate_evidence_reply('Exit is 1% within 7 days from allotment; Nil after 7 days.',[source])
    with pytest.raises(DomainError,match='GROUNDING_BLOCKED'):
        validate_evidence_reply('Exit is 1% within 7 months from allotment.',[source])


def test_bank_caveat_and_upi_failure_exception_use_distinct_applicable_sources(pd01):
    _,questions,_=pd01
    general,_=run_question(questions,'Does Groww charge for setting up or maintenance of mandates?')
    upi,_=run_question(questions,'Will there be penalty charges if my SIP payment via UPI AutoPay fails due to insufficient balance?')
    assert general.reply and 'Banks, however' in general.reply.text
    assert upi.reply and 'banks cannot charge' in upi.reply.text
    assert general.reply.source.url!=upi.reply.source.url


def test_bounded_search_and_long_complete_procedure_keep_the_release_gate(pd01):
    _,questions,workflow=pd01
    q,_=run_question(questions,'How do I modify the date or amount of an SIP?')
    assert q.reply and 'within 2 working days' in q.reply.text
    q,_=run_question(questions,'How can I cancel an ongoing SIP?')
    trace=workflow.trace(q.id);artifact=trace['checked_artifacts'][-1]
    assert q.reply is None and artifact['family']=='generated-v1'
    assert 'next 7 days' in artifact['evidence'][0]['text']
    assert trace['run']['used']['context']<=2000 and trace['run']['used']['passages']<=5
    assert trace['run']['used']['calls']==0


def test_safe_logout_steps_preserve_privacy_and_account_diagnosis_boundaries(pd01):
    _,questions,_=pd01
    q,_=run_question(questions,'My account keeps logging me out. What can I try?')
    assert q.reply and 'Log out of all devices' in q.reply.text
    q,_=run_question(questions,'My account keeps logging me out. Should I invest in Groww Small Cap?')
    assert q.reply is None and q.workflow_outcome=='policy_limited'
    q,_=run_question(questions,'My account balance is wrong and the app keeps logging me out. Can you check?')
    assert q.reply is None and q.workflow_outcome=='policy_limited'
    with pytest.raises(DomainError,match='PRIVACY_BLOCKED'):
        run_question(questions,'My password is fixture-secret. Why am I logged out?')


def test_retirement_withholds_cached_evidence_and_ambiguous_withdrawal_stays_unanswered(pd01):
    corpus,questions,_=pd01
    q,_=run_question(questions,'What is the minimum lump sum for Groww Small Cap?')
    source_id=q.reply.source.id;preview=corpus.versions.preview(source_id)
    corpus.versions.retire(source_id,EvidenceRetirement(candidate_hash=preview['candidate_hash'],reason='superseded'))
    assert questions.get(q.id).reply is None
    q,_=run_question(questions,'What is the minimum lump sum for Groww Small Cap?')
    assert q.reply is None
    q,_=run_question(questions,'How soon will an instant withdrawal reach my bank?')
    assert q.reply is None and q.workflow_outcome=='clarification'


def test_previous_index_versions_keep_their_original_query_tokenizer(pd01):
    corpus,questions,_=pd01
    bundle=json.loads(json.dumps(corpus.versions.bundle()))
    bundle['receipt']['index_configuration']['tokenizer']='ascii-alphanumeric-v1'
    bundle['passage_index']={c['id']:dict(Counter(re.findall(r'[a-z0-9]+',(' '.join(c['record'].get('heading_ancestry',[]))+' '+c['record'].get('text','')).lower())))
                            for c in bundle['candidates'] if c['role']!='fact'}
    identity='corpus-'+digest(bundle)
    with corpus.store.connection() as db:corpus.versions._immutable(db,'corpus_builds',identity,bundle)
    corpus.versions.activate(identity,CorpusActivation(build_hash=digest(bundle),expected_active=corpus.versions.active_id()))
    q=questions.ask('labelled-pd01-index',Ask(text='Are there charges?',key='00000000-0000-0000-0000-000000000001'))
    initialize_run(corpus.store,q,identity,'disabled',POLICY,PROMPT)
    tools=EvidenceTools(corpus,Budget(corpus.store,q.id,Limits()))
    result=tools.search_official_passages(PassageRequest(topic='SIP/AutoPay',query='charges',corpus_version=identity,limit=2))
    assert result.evidence


@pytest.fixture
def pd02_terms(pd01):
    corpus, questions, workflow = pd01
    directory = ROOT/'data/preparation/pd02-20261221-groww-terms-final'
    corpus.versions.import_prepared(directory, ROOT)
    for review in json.loads((directory/'reviews.json').read_text()):
        preview = corpus.versions.preview(review['id'])
        corpus.versions.decide(review['id'], CandidateDecision(candidate_hash=preview['candidate_hash'],decision='approve',
            role='scheme_terms',currency='dated',supersession_reviewed=True,reviewed=True,reviewer='implementation_review'))
    build=corpus.versions.build();corpus.versions.activate(build['id'],CorpusActivation(build_hash=build['build_hash'],expected_active=corpus.versions.active_id()))
    return corpus, questions, workflow


@pytest.mark.parametrize('scheme', [i['scheme_id'] for i in json.loads((ROOT/'data/preparation/pd02-20261221-groww-terms/identities.json').read_text())])
def test_reviewed_groww_purchase_columns_answer_each_verified_scheme(pd02_terms, scheme):
    corpus,questions,_=pd02_terms
    title=corpus.versions.bundle()['identities'][scheme]['name']
    q,_=run_question(questions,'What is the minimum lump sum for '+title+'?')
    assert q.reply and '500' in q.reply.text and q.reply.source.date_basis=='document'


@pytest.mark.parametrize('frequency', ['daily','weekly','monthly','quarterly'])
def test_sip_frequency_routing_keeps_amounts_multiples_and_instalments(pd02_terms, frequency):
    _,questions,_=pd02_terms
    q,_=run_question(questions,'What is the minimum '+frequency+' SIP for Groww ELSS Tax Saver Direct Growth?')
    assert q.reply and 'Rs.500' in q.reply.text and '180, 24, 12 and 4' in q.reply.text


@pytest.mark.parametrize('question', ['What is the minimum lump sum for Groww Overnight Regular Growth?',
    'What is the minimum lump sum for Groww Overnight in 2030?', 'Is there a 3 month lock in for Groww ELSS Tax Saver?',
    'Calculate the investment amount for Groww Small Cap.', 'What is the minimum SIP for HDFC Small Cap?',
    'What is the minimum application for an additional purchase of Groww Multicap?',
    'What is the minimum application for a switch into Groww Overnight?'])
def test_new_term_coverage_keeps_wrong_plan_date_period_and_excluded_evidence_withheld(pd02_terms, question):
    _,questions,_=pd02_terms
    q,_=run_question(questions,question)
    assert q.reply is None


def test_new_primary_exit_loads_keep_boundary_and_lock_in_conditions(pd02_terms):
    _,questions,_=pd02_terms
    large,_=run_question(questions,'What is the exit load for Groww Large Cap?')
    elss,_=run_question(questions,'What is the exit load for Groww ELSS Tax Saver?')
    assert large.reply and '7 Days' in large.reply.text and '1%' in large.reply.text
    assert elss.reply and 'Nil' in elss.reply.text and '3 years' in elss.reply.text


def test_application_amount_uses_the_verified_quantity_field_without_assuming_another_purchase_mode(pd02_terms):
    _,questions,_=pd02_terms
    q,_=run_question(questions,'What is the minimum application amount for Groww Nifty 50 Index Fund Direct Growth?')
    assert q.reply and '500' in q.reply.text and q.reply.source.date_basis=='document'
