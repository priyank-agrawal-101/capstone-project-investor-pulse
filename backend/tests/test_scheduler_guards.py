"""Regression cases for the scheduler review, with labelled fixtures and controlled races."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import json
from threading import Event

import pytest

from test_scheduler import system, approve, activate, feed, line, nav_value, TODAY, WEEK, REVIEWS
from investorpulse.domain import CandidateDecision, DomainError, GeneratePulse
from investorpulse.play_reviews import collect
from investorpulse.review_fetch import ApproveStaged, StageUpload
from investorpulse.scheduler import Outcome, Scheduler
from investorpulse.store import Store
from investorpulse.weekly import period


def request(stage, **values):
    return ApproveStaged(expected_sha256=stage['sha256'], expected_count=stage['rows'],
                         privacy_reviewed=True, reuse_reviewed=True, **values)


def test_nav_refresh_rejects_a_concurrent_active_version_without_losing_support(system):
    app, _, _, _, _ = system
    versions = app.state.corpus.versions
    def changing_feed():
        approve(versions, 'fixture-procedure'); activate(versions)
        return feed(line('100', 'INFFIX00', '10.5', '19-Dec-2026'))
    app.state.scheduler.job('nav_refresh').feed.fetch = changing_feed
    result = app.state.scheduler.tick(TODAY)[0]
    assert result['error'] == 'VERSION_CONFLICT'
    assert 'fixture-procedure' in {c['id'] for c in versions.bundle()['candidates']}
    assert nav_value(app) == ('10.25', '2026-12-18')


def test_expired_nav_attempt_cannot_admit_or_activate_evidence(system):
    app, _, _, base, _ = system
    def replaced_feed():
        with app.state.store.connection() as db:
            db.execute("UPDATE scheduled_jobs SET attempts=2 WHERE kind='nav_refresh'")
        return feed(line('100', 'INFFIX00', '10.5', '19-Dec-2026'))
    app.state.scheduler.job('nav_refresh').feed.fetch = replaced_feed
    assert app.state.scheduler.tick(TODAY) == []
    assert app.state.corpus.versions.active_id() == base['id']
    with app.state.store.connection() as db:
        assert db.execute("SELECT COUNT(*) FROM corpus_candidates WHERE json_extract(review,'$.reviewer')='scheduled_nav_policy'").fetchone()[0] == 0


def test_expired_review_attempt_cannot_stage_source_rows(system):
    app, _, _, _, _ = system
    app.state.scheduler.set_enabled('review_fetch', True)
    def replaced_fetch(*args):
        with app.state.store.connection() as db:
            db.execute("UPDATE scheduled_jobs SET attempts=2 WHERE kind='review_fetch'")
        return [REVIEWS[0]]
    app.state.scheduler.job('review_fetch').source.fetch_week = replaced_fetch
    app.state.scheduler.tick(TODAY - timedelta(days=7))
    assert app.state.staging.listing() == []


def test_pausing_during_nav_fetch_prevents_activation(system):
    app, _, _, base, _ = system
    def paused_feed():
        app.state.scheduler.set_enabled('nav_refresh', False)
        return feed(line('100', 'INFFIX00', '10.5', '19-Dec-2026'))
    app.state.scheduler.job('nav_refresh').feed.fetch = paused_feed
    assert app.state.scheduler.tick(TODAY)[0]['error'] == 'SCHEDULE_PAUSED'
    assert app.state.corpus.versions.active_id() == base['id']


def test_quote_permission_is_owned_by_the_exact_approval(system):
    app, _, _, _, _ = system
    staging = app.state.staging
    stage = staging.stage(WEEK, 'labelled-review-fixture', [REVIEWS[0] | {'quote_eligible': 'true'}])
    assert 'true' not in staging.file(stage['id'])['csv']
    staging.approve(stage['id'], request(stage, allow_quotes=False))
    with app.state.store.connection() as db:
        assert json.loads(db.execute('SELECT data FROM reviews').fetchone()[0])['verbatim_quote_eligible'] is False


def test_identifiers_are_filtered_or_hashed_before_private_storage(system):
    app, _, _, _, _ = system
    staging = app.state.staging
    stage = staging.stage(WEEK, 'labelled-review-fixture', [REVIEWS[0], REVIEWS[2] | {'review_id': 'private-fixture@example.com'}])
    csv = staging.file(stage['id'])['csv']
    assert stage['rows'] == 1 and stage['excluded'] == 1
    assert 'private-fixture@example.com' not in csv and ',r1,' not in csv


def test_rejection_wins_before_approval_without_any_import(system):
    app, _, _, _, _ = system
    stage = app.state.staging.stage(WEEK, 'labelled-review-fixture', [REVIEWS[0]])
    app.state.staging.reject(stage['id'])
    with pytest.raises(DomainError, match='NOT_PENDING'):
        app.state.staging.approve(stage['id'], request(stage))
    with app.state.store.connection() as db:
        assert db.execute('SELECT COUNT(*) FROM reviews').fetchone()[0] == 0


def test_competing_rejection_cannot_split_an_approval_and_import(system):
    app, _, _, _, _ = system
    staging = app.state.staging
    stage = staging.stage(WEEK, 'labelled-review-fixture', [REVIEWS[0]])
    entered, proceed = Event(), Event()
    original = staging.weekly.import_reviews
    def waiting_import(value, *, db=None):
        entered.set(); assert proceed.wait(5)
        return original(value, db=db)
    staging.weekly.import_reviews = waiting_import
    with ThreadPoolExecutor(max_workers=2) as pool:
        approval = pool.submit(staging.approve, stage['id'], request(stage))
        assert entered.wait(5)
        rejection = pool.submit(staging.reject, stage['id'])
        proceed.set()
        assert approval.result(timeout=5).accepted == 1
        with pytest.raises(DomainError): rejection.result(timeout=5)
    assert staging.get(stage['id'])['state'] == 'approved'


def test_import_and_staged_decision_roll_back_together(system):
    app, _, _, _, _ = system
    staging = app.state.staging
    stage = staging.stage(WEEK, 'labelled-review-fixture', [REVIEWS[0]])
    original = staging.weekly.import_reviews
    def failing_import(value, *, db=None):
        original(value, db=db)
        raise RuntimeError('labelled simulated interruption')
    staging.weekly.import_reviews = failing_import
    with pytest.raises(RuntimeError): staging.approve(stage['id'], request(stage))
    assert staging.get(stage['id'])['state'] == 'pending'
    with app.state.store.connection() as db:
        assert db.execute('SELECT COUNT(*) FROM imports').fetchone()[0] == 0
        assert db.execute('SELECT COUNT(*) FROM reviews').fetchone()[0] == 0


class Job:
    kind, max_attempts = 'labelled_job', 2
    def __init__(self): self.calls = 0
    def due_key(self, current): return current.date().isoformat()
    def next_due(self, current): return current.isoformat()
    def health(self, current): return {}
    def run(self, key, current, claim):
        self.calls += 1
        return Outcome('retry', {'complete': False}, 1)


def test_pause_is_enforced_for_run_now(tmp_path):
    job = Job(); scheduler = Scheduler(Store(tmp_path / 'app.sqlite'), [job])
    scheduler.set_enabled(job.kind, False)
    with pytest.raises(DomainError, match='SCHEDULE_PAUSED'): scheduler.run_now(job.kind, TODAY)
    assert job.calls == 0


def test_exhausted_incomplete_job_is_failed(tmp_path):
    scheduler = Scheduler(Store(tmp_path / 'app.sqlite'), [Job()])
    scheduler.tick(TODAY)
    last = scheduler.tick(TODAY + timedelta(seconds=2))[0]
    assert last['state'] == 'failed' and last['error'] == 'ATTEMPTS_EXHAUSTED'


def test_expired_worker_cannot_overwrite_the_successor_completion(tmp_path):
    job = Job(); scheduler = Scheduler(Store(tmp_path / 'app.sqlite'), [job])
    def overlapping(key, current, claim):
        job.calls += 1; attempt = job.calls
        if attempt == 1: scheduler._attempt(job, key, current + timedelta(seconds=601), force=False)
        return Outcome('done', {'finished_attempt': attempt})
    job.run = overlapping
    scheduler.tick(TODAY)
    row = scheduler.status(TODAY)[0]['recent'][0]
    assert row['attempts'] == 2 and row['result']['finished_attempt'] == 2


def test_pending_due_keys_recover_after_week_rollover(tmp_path):
    scheduler = Scheduler(Store(tmp_path / 'app.sqlite'), [Job()])
    scheduler.tick(TODAY)
    results = scheduler.tick(TODAY + timedelta(days=7))
    assert results[0]['due_key'] == TODAY.date().isoformat() and results[0]['attempts'] == 2
    assert len(results) == 2


def test_utc_source_review_is_in_the_correct_ist_week_and_exhausted_token_stops():
    start, end = period(WEEK); calls = []
    def fetch(token, page):
        calls.append(token)
        return [{'at': datetime(2026,12,6,20), 'score': 2, 'content': 'Labelled payment review.', 'reviewId': 'fixture'}], type('Token', (), {'token':None})()
    result = collect(fetch, start, end)
    assert len(result['rows']) == 1 and result['coverage']['complete'] and len(calls) == 1


def test_page_cap_is_explicitly_partial():
    start, end = period(WEEK)
    result = collect(lambda *args: ([{'at': datetime(2026,12,8,20), 'score':2, 'content':'Labelled payment review.', 'reviewId':'fixture'}], 'more'), start, end, max_pages=1)
    assert result['coverage']['complete'] is False and result['coverage']['stop_reason'] == 'page_limit'


def test_partial_source_flag_survives_approval_and_weekly_generation(system):
    app, _, _, _, _ = system
    stage = app.state.staging.stage(WEEK, 'labelled-review-fixture', [REVIEWS[0]], coverage={'complete':False, 'stop_reason':'page_limit'})
    receipt = app.state.staging.approve(stage['id'], request(stage))
    assert receipt.source_complete is False
    run = app.state.weekly_workflow.enqueue(GeneratePulse(week=WEEK, import_ids=[receipt.id], mode='baseline'))
    assert app.state.weekly_workflow.work_once()
    pulse = app.state.weekly.get(app.state.weekly_workflow.get(run.id).pulse_id)
    assert pulse.partial and 'source fetch was incomplete' in pulse.body


def test_private_full_file_is_exact_and_public_access_is_denied(system):
    app, client, headers, _, _ = system
    stage = app.state.staging.stage(WEEK, 'labelled-review-fixture', [REVIEWS[0]])
    url = '/internal/review-imports/staged/' + stage['id'] + '/file'
    response = client.get(url, headers=headers)
    assert response.status_code == 200 and response.json()['sha256'] == stage['sha256']
    assert client.get(url, headers=headers | {'X-Role':'public'}).status_code == 403


def test_staging_rejects_wrong_week_and_duplicate_csv_columns(system):
    app, _, _, _, _ = system
    with pytest.raises(DomainError): app.state.staging.stage(WEEK, 'labelled-review-fixture', [REVIEWS[0] | {'date':'2026-12-01'}])
    with pytest.raises(DomainError): app.state.staging.stage_upload(StageUpload(week=WEEK, csv='date,rating,text,text\n2026-12-08,2,a,b\n'))


def test_scheduled_nav_policy_cannot_approve_support(system):
    app, _, _, _, _ = system
    preview = app.state.corpus.versions.preview('fixture-procedure')
    with pytest.raises(DomainError):
        app.state.corpus.versions.decide('fixture-procedure', CandidateDecision(candidate_hash=preview['candidate_hash'],decision='approve',role='support',currency='snapshot',reviewed=True,reviewer='scheduled_nav_policy'))


def test_oldest_nav_controls_stale_health(system):
    app, _, _, _, _ = system
    app.state.scheduler.job('nav_refresh').feed.body = feed(line('100','INFFIX00','10.5','21-Dec-2026'))
    app.state.scheduler.tick(TODAY)
    health = app.state.scheduler.job('nav_refresh').health(TODAY + timedelta(days=3))
    assert health['admitted_nav_date'] == '2026-12-21' and health['stale'] and health['stale_schemes'] == 1
