"""Scheduled NAV refresh, weekly review staging and due-key recovery; labelled fixtures with a controlled clock."""
from datetime import datetime, timedelta
import hashlib
import json
import uuid

from fastapi.testclient import TestClient
import pytest

from investorpulse.api import create_app
from investorpulse.config import Settings
from investorpulse.domain import Ask, CandidateDecision, CorpusActivation, DomainError, EvidenceRetirement, WeeklySchedule
from investorpulse.nav_refresh import HEADER
from investorpulse.review_fetch import ApproveStaged
from investorpulse.scheduler import IST

WEEK = '2026-12-07'
MONDAY = datetime(2026, 12, 14, 7, 0, tzinfo=IST)
TODAY = datetime(2026, 12, 21, 9, 0, tzinfo=IST)


def prepared(root):
    directory = root / 'data/preparation/fixture'
    directory.mkdir(parents=True)
    path = root / 'fund.bin'
    path.write_bytes(b'labelled official-source fixture')
    url = 'https://portal.amfiindia.com/spages/NAVAll.txt'
    sources = [dict(snapshot_id='fund', source_id='fund', url=url, resolved_url=url, citation_url=url,
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest(), snapshot_path=path.name, checked_at='2026-12-20', authority='fixture')]
    identities = [dict(scheme_id=id, name=id + ' Example Direct Growth', scheme_code=str(100 + i), isin='INFFIX%02d' % i, plan='Direct',
                       option='Growth', verification='unique_code_isin_plan', aliases=[id]) for i, id in enumerate(['fixture-a', 'fixture-b'])]
    facts = [dict(fact_id='nav-' + id, scheme_id=id, field='nav', value='10.25', unit='INR', availability='available', conditions=None,
                  disposition='reviewable', source_id='fund', location={'format': 'csv', 'row': i}, effective_date='2026-12-18',
                  document_date=None, date_basis='effective', checked_at='2026-12-20', quality_reasons=[])
             for i, id in enumerate(['fixture-a', 'fixture-b'])]
    passage = dict(passage_id='fixture-procedure', role='support', scheme_ids=[], topic_tags=['SIP/AutoPay'],
                   text='Open the mandate section and select your bank. Confirm the mandate in your bank app.',
                   heading_ancestry=['How can I set up a mandate?'], source_id='fund', location={'format': 'html', 'section': 1},
                   document_date=None, effective_dates=[], checked_at='2026-12-20', disposition='reviewable', quality_reasons=[])
    records = {'sources': sources, 'identities': identities, 'facts': facts, 'passages': [passage], 'documents': [],
               'coverage': [{'scheme_id': i['scheme_id']} for i in identities], 'gaps': [], 'conflicts': [], 'quarantine': []}
    hashes = {}
    for name, content in records.items():
        p = directory / (name + '.json'); p.write_text(json.dumps(content)); hashes[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    (directory / 'receipt.json').write_text(json.dumps({'schema_version': 'p1.preparation.v1', 'output_hashes': hashes,
                                                        'extractor_version': 'fixture-extract-v1', 'normalizer_version': 'fixture-normalize-v1'}))
    research = root / 'data/research'; research.mkdir()
    return directory, research


def approve(versions, id):
    preview = versions.preview(id)
    versions.decide(id, CandidateDecision(candidate_hash=preview['candidate_hash'], decision='approve', role=preview['candidate']['role'],
                                          currency='dated' if preview['candidate']['role'] == 'fact' else 'snapshot', reviewed=True))


def activate(versions):
    build = versions.build()
    versions.activate(build['id'], CorpusActivation(build_hash=build['build_hash'], expected_active=versions.active_id()))
    return build


def line(code, isin, value, date, plan='Direct Plan', option='Growth Option', name='Fixture Fund'):
    return ';'.join([code, isin, '-', name, plan, option, value, date])


def feed(*rows, filler=3):
    extra = [line(str(900 + i), 'INFFILL%03d' % i, '10.0000', '19-Dec-2026') for i in range(filler)]
    return ('\n'.join([';'.join(HEADER), '', *extra, *rows]) + '\n').encode()


class Feed:
    def __init__(self, body=b''):
        self.body, self.calls = body, 0

    def fetch(self):
        self.calls += 1
        if isinstance(self.body, Exception): raise self.body
        return self.body


class Reviews:
    def __init__(self, rows):
        self.rows, self.calls = rows, 0

    def fetch_week(self, start, end, limit):
        self.calls += 1
        return list(self.rows)


@pytest.fixture
def system(tmp_path):
    preparation, research = prepared(tmp_path)
    settings = Settings(tmp_path / 'app.sqlite', research, 'fixture-' + uuid.uuid4().hex, preparation, nav_refresh=True, review_fetch=True)
    app = create_app(settings, worker=False)
    versions = app.state.corpus.versions
    approve(versions, 'nav-fixture-a'); approve(versions, 'nav-fixture-b')
    base = activate(versions)
    nav, reviews = app.state.scheduler.job('nav_refresh'), app.state.scheduler.job('review_fetch')
    nav.min_rows, nav.feed, reviews.source = 3, Feed(), Reviews([])
    app.state.scheduler.set_enabled('review_fetch', False)
    public = {'Authorization': 'Bearer ' + settings.proxy_token, 'X-Owner': str(uuid.uuid4())}
    with TestClient(app) as client:
        yield app, client, {**public, 'X-Role': 'reviewer'}, base, tmp_path


def nav_value(app, scheme='fixture-a'):
    record = app.state.corpus.versions.lookup(scheme, ['nav'])[0]['record']
    return record['value'], record['effective_date']


def builds(app):
    with app.state.store.connection() as db:
        return db.execute('SELECT COUNT(*) FROM corpus_builds').fetchone()[0]


# --- NAV refresh -------------------------------------------------------------------------------------------

def test_nav_refresh_advances_only_verified_newer_schemes_and_keeps_the_old_build(system):
    app, _, _, base, _ = system
    app.state.scheduler.job('nav_refresh').feed.body = feed(line('100', 'INFFIX00', '10.5000', '19-Dec-2026'),
                                                            line('101', 'INFWRONG1', '11.0000', '19-Dec-2026'))
    ran = app.state.scheduler.tick(TODAY)
    assert [r['kind'] for r in ran] == ['nav_refresh'] and ran[0]['result']['advanced'] == 1
    assert ran[0]['result']['gaps'] == {'fixture-b': 'identity_mismatch'}
    assert nav_value(app) == ('10.5000', '2026-12-19') and nav_value(app, 'fixture-b') == ('10.25', '2026-12-18')
    versions = app.state.corpus.versions
    assert versions.active_id() != base['id'] and versions.bundle(base['id']) is not None  # prior version is kept for rollback
    receipt = versions.bundle()['receipt']
    assert receipt['refresh']['model_calls'] == 0 and receipt['base_version'] == base['id']
    new = next(c for c in versions.bundle()['candidates'] if c['record']['scheme_id'] == 'fixture-a' and c['record']['field'] == 'nav')
    assert new['admission']['reviewer'] == 'scheduled_nav_policy' and new['snapshot']['full_feed_sha256']
    with app.state.store.connection() as db:
        assert db.execute("SELECT COUNT(*) FROM retired_evidence WHERE id='nav-fixture-a'").fetchone()[0] == 1
    versions.build()  # an ordinary later build sees exactly one NAV fact per scheme


def test_not_newer_or_missing_data_changes_nothing_and_is_retried_within_a_bound(system):
    app, _, _, base, _ = system
    job = app.state.scheduler.job('nav_refresh')
    job.feed.body = feed(line('100', 'INFFIX00', '10.9000', '18-Dec-2026'), line('101', 'INFFIX01', '10.9000', '17-Dec-2026'))
    before = builds(app)
    first = app.state.scheduler.tick(TODAY)[0]
    assert first['state'] == 'retry' and first['result']['advanced'] == 0 and builds(app) == before
    assert app.state.scheduler.tick(TODAY + timedelta(hours=1)) == []  # backing off
    for hours in (3, 6, 9):
        last = app.state.scheduler.tick(TODAY + timedelta(hours=hours))[0]
    assert last['state'] == 'failed' and last['result']['attempts_exhausted'] and job.feed.calls == 4
    assert app.state.scheduler.tick(TODAY + timedelta(hours=12)) == [] and app.state.corpus.versions.active_id() == base['id']


@pytest.mark.parametrize('body,code', [
    (b'<!DOCTYPE html><html><body>maintenance</body></html>', 'FEED_INVALID'),
    (b'Scheme Code;Other\n1;2\n', 'FEED_INVALID'),
    (feed(filler=0), 'FEED_PARTIAL'),
    (DomainError('FEED_UNAVAILABLE', 'down'), 'FEED_UNAVAILABLE'),
])
def test_bad_feeds_keep_previous_evidence_and_record_the_failure(system, body, code):
    app, _, _, base, _ = system
    app.state.scheduler.job('nav_refresh').feed.body = body
    record = app.state.scheduler.tick(TODAY)[0]
    assert record['state'] == 'retry' and record['error'] == code
    assert app.state.corpus.versions.active_id() == base['id'] and nav_value(app) == ('10.25', '2026-12-18')


def test_future_dates_and_implausible_moves_are_gaps_not_admissions(system):
    app, _, _, base, _ = system
    app.state.scheduler.job('nav_refresh').feed.body = feed(line('100', 'INFFIX00', '10.5000', '30-Dec-2026'),
                                                            line('101', 'INFFIX01', '99.0000', '19-Dec-2026'))
    record = app.state.scheduler.tick(TODAY)[0]
    assert record['result']['gaps'] == {'fixture-a': 'future_date', 'fixture-b': 'suspicious_move'}
    assert app.state.corpus.versions.active_id() == base['id']


def test_daily_key_is_claimed_once_across_restart_and_disable_switch(system):
    app, client, reviewer, _, _ = system
    job = app.state.scheduler.job('nav_refresh')
    job.feed.body = feed(line('100', 'INFFIX00', '10.5000', '19-Dec-2026'), line('101', 'INFFIX01', '10.6000', '19-Dec-2026'))
    assert app.state.scheduler.tick(TODAY)[0]['state'] == 'done'
    rebuilt = type(app.state.scheduler)(app.state.store, [job])  # a restarted worker re-derives due work from stored keys
    assert rebuilt.tick(TODAY + timedelta(minutes=5)) == [] and job.feed.calls == 1
    assert client.post('/internal/schedules/nav_refresh', headers=reviewer, json={'enabled': False}).json() == {'kind': 'nav_refresh', 'enabled': False}
    assert app.state.scheduler.tick(TODAY + timedelta(days=1)) == [] and job.feed.calls == 1
    assert client.post('/internal/schedules/nav_refresh', headers=reviewer, json={'enabled': True}).status_code == 200
    job.feed.body = feed(line('100', 'INFFIX00', '10.7000', '20-Dec-2026'))
    assert app.state.scheduler.tick(TODAY + timedelta(days=1))[0]['result']['advanced'] == 1


def test_refresh_never_activates_unrelated_approved_evidence(system):
    app, _, _, _, _ = system
    versions = app.state.corpus.versions
    approve(versions, 'fixture-procedure')  # approved elsewhere, not yet activated
    app.state.scheduler.job('nav_refresh').feed.body = feed(line('100', 'INFFIX00', '10.5000', '19-Dec-2026'))
    app.state.scheduler.tick(TODAY)
    assert 'fixture-procedure' not in {c['id'] for c in versions.bundle()['candidates']}
    activate(versions)  # a normal review-driven build still includes it, with no competing NAV fact
    assert 'fixture-procedure' in {c['id'] for c in versions.bundle()['candidates']} and nav_value(app) == ('10.5000', '2026-12-19')


def test_interrupted_refresh_is_reconciled_and_the_next_run_completes(system, monkeypatch):
    app, _, _, base, _ = system
    versions = app.state.corpus.versions
    job = app.state.scheduler.job('nav_refresh')
    job.feed.body = feed(line('100', 'INFFIX00', '10.5000', '19-Dec-2026'))
    real = versions.activate
    monkeypatch.setattr(versions, 'activate', lambda *a, **k: (_ for _ in ()).throw(DomainError('VERSION_CONFLICT', 'raced', 409)))
    assert app.state.scheduler.tick(TODAY)[0]['error'] == 'VERSION_CONFLICT'
    assert versions.active_id() == base['id'] and nav_value(app) == ('10.25', '2026-12-18')  # live corpus untouched
    monkeypatch.setattr(versions, 'activate', real)
    assert app.state.scheduler.tick(TODAY + timedelta(hours=1))[0]['state'] in {'done', 'retry'}  # first backoff is 5 minutes
    assert nav_value(app) == ('10.5000', '2026-12-19')
    versions.build()  # no leftover approved NAV competes with the live one


def test_answers_citing_a_superseded_nav_are_withdrawn_for_review(system):
    app, client, _, _, _ = system
    q = app.state.questions
    created = q.ask(str(uuid.uuid4()), Ask(text='What is the NAV?', fund_id='fixture-a', key=str(uuid.uuid4())))
    q.work_once()
    assert q.get(created.id).reply is not None
    app.state.scheduler.job('nav_refresh').feed.body = feed(line('100', 'INFFIX00', '10.5000', '19-Dec-2026'))
    app.state.scheduler.tick(TODAY)
    stale = q.get(created.id)
    assert stale.reply is None and stale.evidence_stale  # the existing source-change contract, now exercised daily


def test_health_reports_stale_nav_and_status_is_read_only(system):
    app, client, reviewer, _, _ = system
    health = app.state.scheduler.job('nav_refresh').health(TODAY)
    assert health['admitted_nav_date'] == '2026-12-18' and health['stale'] is False
    assert app.state.scheduler.job('nav_refresh').health(TODAY + timedelta(days=5))['stale'] is True
    body = client.get('/internal/schedules', headers=reviewer).json()
    assert {s['kind'] for s in body['schedules']} == {'nav_refresh', 'review_fetch'}
    assert app.state.scheduler.job('nav_refresh').feed.calls == 0  # GET never fetches
    assert client.get('/internal/schedules', headers={k: v for k, v in reviewer.items() if k != 'X-Role'}).status_code == 403


def test_unconfigured_schedule_is_refused_not_silently_run(tmp_path):
    preparation, research = prepared(tmp_path)
    settings = Settings(tmp_path / 'app.sqlite', research, 'fixture-' + uuid.uuid4().hex, preparation)
    app = create_app(settings, worker=False)
    headers = {'Authorization': 'Bearer ' + settings.proxy_token, 'X-Owner': str(uuid.uuid4()), 'X-Role': 'reviewer'}
    with TestClient(app) as client:
        assert client.post('/internal/schedules/nav_refresh/run', headers=headers).status_code == 409
        assert client.get('/internal/schedules', headers=headers).json()['schedules'] == []


# --- Weekly review staging and pulse hookup ----------------------------------------------------------------

REVIEWS = [{'date': '2026-12-08T10:00:00+05:30', 'rating': 2, 'text': 'The payment status stays confusing and needs clearer guidance for people waiting.', 'review_id': 'r1'},
           {'date': '2026-12-09T10:00:00+05:30', 'rating': 1, 'text': 'Call me on 9876543210 about my withdrawal problem please.', 'review_id': 'r2'},
           {'date': '2026-12-10T10:00:00+05:30', 'rating': 5, 'text': 'Great app, the KYC steps were easy to follow and quick to finish.', 'review_id': 'r3'}]


def test_review_week_is_staged_privately_then_approved_by_exact_hash(system):
    app, client, reviewer, _, _ = system
    app.state.scheduler.set_enabled('review_fetch', True)
    job = app.state.scheduler.job('review_fetch')
    assert job.due_key(MONDAY - timedelta(hours=2)) == '2026-11-30' and job.due_key(MONDAY) == '2026-12-07'
    assert job.due_key(MONDAY + timedelta(days=7)) == '2026-12-14'
    job.source.rows = REVIEWS
    record = app.state.scheduler.tick(MONDAY)
    record = [r for r in record if r['kind'] == 'review_fetch'][0]
    assert record['state'] == 'done' and record['result']['rows'] == 2 and record['result']['excluded'] == 1
    with app.state.store.connection() as db:
        assert db.execute('SELECT COUNT(*) FROM imports').fetchone()[0] == 0 and db.execute('SELECT COUNT(*) FROM reviews').fetchone()[0] == 0
        assert '9876543210' not in db.execute('SELECT csv FROM staged_imports').fetchone()[0]
    staged = client.get('/internal/review-imports/staged', headers=reviewer).json()[0]
    assert staged['state'] == 'pending' and 'csv' not in staged
    detail = client.get('/internal/review-imports/staged/' + staged['id'], headers=reviewer).json()
    assert len(detail['sample']) == 2
    good = {'expected_sha256': staged['sha256'], 'expected_count': 2, 'privacy_reviewed': True, 'reuse_reviewed': True}
    assert client.post(f"/internal/review-imports/staged/{staged['id']}/approve", headers=reviewer, json=good | {'expected_count': 3}).status_code == 409
    assert client.post(f"/internal/review-imports/staged/{staged['id']}/approve", headers=reviewer, json=good | {'privacy_reviewed': False}).status_code == 422
    approved = client.post(f"/internal/review-imports/staged/{staged['id']}/approve", headers=reviewer, json=good)
    assert approved.status_code == 200 and approved.json()['accepted'] == 2 and approved.json()['week'] == '2026-12-07'
    assert client.post(f"/internal/review-imports/staged/{staged['id']}/approve", headers=reviewer, json=good).status_code == 409
    with app.state.store.connection() as db:
        quotes = [json.loads(r[0])['verbatim_quote_eligible'] for r in db.execute('SELECT data FROM reviews')]
    assert quotes == [False, False]  # public quote reuse stays off unless the reviewer explicitly allows it


def test_same_fetch_twice_stages_once_and_manual_upload_uses_the_same_path(system):
    app, client, reviewer, _, _ = system
    job = app.state.scheduler.job('review_fetch')
    job.source.rows = REVIEWS
    first = job.run('2026-12-07', MONDAY)
    again = job.run('2026-12-07', MONDAY)
    assert first.result['duplicate'] is False and again.result['duplicate'] is True and len(client.get('/internal/review-imports/staged', headers=reviewer).json()) == 1
    csv = 'date,rating,text,review_id\n2026-12-08,2,The payment status stays confusing and needs clearer guidance for people.,u1\n'
    uploaded = client.post('/internal/review-imports/staged', headers=reviewer, json={'csv': csv, 'week': '2026-12-07'})
    assert uploaded.status_code == 201 and uploaded.json()['state'] == 'pending'
    identity = client.post('/internal/review-imports/staged', headers=reviewer, json={'csv': 'date,rating,text,reviewer_name\n2026-12-08,2,x,Someone\n', 'week': '2026-12-07'})
    assert identity.status_code == 422  # unapproved columns such as names are refused before storage
    approved = client.post(f"/internal/review-imports/staged/{uploaded.json()['id']}/approve", headers=reviewer,
                           json={'expected_sha256': uploaded.json()['sha256'], 'expected_count': 1, 'privacy_reviewed': True, 'reuse_reviewed': True, 'allow_quotes': True})
    assert approved.status_code == 200
    assert client.post(f"/internal/review-imports/staged/{first.result['staged_id']}/reject", headers=reviewer).json()['state'] == 'rejected'


def test_empty_or_failed_review_fetch_stages_nothing_and_retries(system):
    app, _, _, _, _ = system
    app.state.scheduler.set_enabled('review_fetch', True)
    job = app.state.scheduler.job('review_fetch')
    assert app.state.scheduler.tick(MONDAY)[-1]['state'] == 'retry'
    job.source.fetch_week = lambda *a: (_ for _ in ()).throw(DomainError('SOURCE_UNAVAILABLE', 'down'))
    assert app.state.scheduler.tick(MONDAY + timedelta(days=1), )[-1]['error'] == 'SOURCE_UNAVAILABLE'
    with app.state.store.connection() as db:
        assert db.execute('SELECT COUNT(*) FROM staged_imports').fetchone()[0] == 0


def test_pulse_waits_for_the_weeks_approved_import_and_is_enqueued_exactly_once(system):
    app, client, reviewer, _, _ = system
    w = app.state.weekly_workflow
    w.schedule(WeeklySchedule(enabled=True, first_week=WEEK, import_ids=[], use_weekly_imports=True))
    current = datetime(2026, 12, 14, 10, 0, tzinfo=IST)
    assert w.recover_due(current) == []
    status = client.get('/internal/schedules', headers=reviewer).json()['weekly_pulse']
    assert status['waiting_for_import'] == [WEEK] and status['schedule']['first_week'] == WEEK
    app.state.scheduler.job('review_fetch').source.rows = REVIEWS
    app.state.scheduler.job('review_fetch').run(WEEK, MONDAY)
    staged = app.state.staging.listing()[0]
    app.state.staging.approve(staged['id'], ApproveStaged(expected_sha256=staged['sha256'], expected_count=2, privacy_reviewed=True, reuse_reviewed=True))
    assert w.recover_due(current - timedelta(hours=2)) == []  # not due before Monday 09:00 IST
    runs = w.recover_due(current)
    assert [r.week for r in runs] == [WEEK] and w.recover_due(current) == []
    status = client.get('/internal/schedules', headers=reviewer).json()['weekly_pulse']
    assert status['waiting_for_import'] == [] and status['schedule']['first_week'] == '2026-12-14'


def test_static_import_schedule_behaves_as_before(system):
    app, _, _, _, _ = system
    w = app.state.weekly_workflow
    w.schedule(WeeklySchedule(enabled=True, first_week=WEEK, import_ids=[]))
    assert [r.week for r in w.recover_due(datetime(2026, 12, 14, 10, 0, tzinfo=IST))] == [WEEK]
