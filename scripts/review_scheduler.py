"""Read-only review of application code using labelled fixtures and isolated temporary stores.

These probes record unmet contracts; they do not enable schedules, admit production sources,
call providers, import real reviews, or produce external effects.
"""
from datetime import timedelta
import argparse
import hashlib
import json
import re
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'backend/src'), str(ROOT / 'backend/tests')]
import test_scheduler as fixtures
from investorpulse.domain import CandidateDecision
from investorpulse.review_fetch import ApproveStaged
from investorpulse.scheduler import Outcome, Scheduler
from investorpulse.store import Store


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-name', required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,79}', args.output_name):
        parser.error('Use a new simple output name.')
    output = ROOT / 'data/evals' / args.output_name
    output.mkdir(exist_ok=False)
    findings = []

    def record(id, expected, actual, passed):
        findings.append(dict(id=id, expected=expected, actual=actual, contract_met=passed))

    def isolated(check):
        with TemporaryDirectory(prefix='scheduler-review-') as directory:
            generator = fixtures.system.__wrapped__(Path(directory))
            try:
                check(next(generator)[0])
            finally:
                generator.close()

    def nav_race(app):
        versions = app.state.corpus.versions
        job = app.state.scheduler.job('nav_refresh')
        def fetch():
            fixtures.approve(versions, 'fixture-procedure')
            fixtures.activate(versions)
            assert 'fixture-procedure' in {c['id'] for c in versions.bundle()['candidates']}
            return fixtures.feed(fixtures.line('100', 'INFFIX00', '10.5', '19-Dec-2026'),
                                 fixtures.line('101', 'INFFIX01', '10.5', '19-Dec-2026'))
        job.feed.fetch = fetch
        app.state.scheduler.tick(fixtures.TODAY)
        retained = 'fixture-procedure' in {c['id'] for c in versions.bundle()['candidates']}
        record('SR01', 'Reject the stale NAV base or preserve the concurrent activation',
               {'concurrent_support_preserved': retained}, retained)
    isolated(nav_race)

    def quote_gate(app):
        staging = app.state.staging
        staged = staging.stage(fixtures.WEEK, 'labelled-review-fixture', [dict(
            date='2026-12-08T10:00:00+05:30', rating=2, text='The payment status needs clearer guidance for this labelled example.',
            review_id='fixture-review', quote_eligible='true')])
        staging.approve(staged['id'], ApproveStaged(expected_sha256=staged['sha256'], expected_count=1,
                        privacy_reviewed=True, reuse_reviewed=True, allow_quotes=False))
        with app.state.store.connection() as db:
            eligible = json.loads(db.execute('SELECT data FROM reviews').fetchone()[0])['verbatim_quote_eligible']
        record('SR02', 'No quote eligibility without the approval opt-in', {'quote_eligible': eligible}, not eligible)
    isolated(quote_gate)

    def identifier_privacy(app):
        staging = app.state.staging
        identifier = 'labelled-private-identity' + '@example.com'
        staged = staging.stage(fixtures.WEEK, 'labelled-review-fixture', [dict(
            date='2026-12-08T10:00:00+05:30', rating=2, text='A labelled safe review about payment guidance.', review_id=identifier)])
        with app.state.store.connection() as db:
            retained = identifier in db.execute('SELECT csv FROM staged_imports WHERE id=?', (staged['id'],)).fetchone()[0]
        record('SR03', 'Sensitive identifiers excluded before staging storage', {'synthetic_identity_stored': retained}, not retained)
    isolated(identifier_privacy)

    def rejection_race(app):
        staging = app.state.staging
        staged = staging.stage(fixtures.WEEK, 'labelled-review-fixture', [dict(
            date='2026-12-08T10:00:00+05:30', rating=2, text='A labelled safe review about payment guidance.', review_id='fixture-review')])
        original = staging.weekly.import_reviews
        def rejecting_import(request):
            staging.reject(staged['id'])
            return original(request)
        staging.weekly.import_reviews = rejecting_import
        staging.approve(staged['id'], ApproveStaged(expected_sha256=staged['sha256'], expected_count=1,
                        privacy_reviewed=True, reuse_reviewed=True))
        state = staging.get(staged['id'])['state']
        with app.state.store.connection() as db:
            count = db.execute('SELECT COUNT(*) FROM reviews').fetchone()[0]
        record('SR04', 'A winning rejection prevents import', {'staged_state': state, 'imported_reviews': count}, count == 0)
    isolated(rejection_race)

    class Job:
        kind, max_attempts = 'labelled_job', 2
        def __init__(self): self.calls = 0
        def due_key(self, current): return current.date().isoformat()
        def next_due(self, current): return current.isoformat()
        def health(self, current): return {}
        def run(self, key, current):
            self.calls += 1
            return Outcome('retry', {'completed': False}, 1)

    with TemporaryDirectory(prefix='scheduler-review-') as directory:
        scheduler = Scheduler(Store(Path(directory) / 'app.sqlite'), [job := Job()])
        scheduler.set_enabled(job.kind, False)
        scheduler.run_now(job.kind, fixtures.TODAY)
        record('SR05', 'Pause prevents run-now as promised in the UI', {'runs_while_paused': job.calls}, job.calls == 0)
        scheduler.set_enabled(job.kind, True)
        last = scheduler.tick(fixtures.TODAY + timedelta(seconds=2))[0]
        record('SR06', 'Exhausted unfinished work is failed/incomplete', {'state': last['state'], 'completed': False}, last['state'] == 'failed')

    with TemporaryDirectory(prefix='scheduler-review-') as directory:
        scheduler = Scheduler(Store(Path(directory) / 'app.sqlite'), [job := Job()])
        def overlapping(key, current):
            job.calls += 1
            attempt = job.calls
            if attempt == 1:
                scheduler._attempt(job, key, current + timedelta(seconds=601), force=False)
            return Outcome('done', {'finished_attempt': attempt})
        job.run = overlapping
        scheduler.tick(fixtures.TODAY)
        with scheduler.store.connection() as db:
            row = db.execute('SELECT attempts,result FROM scheduled_jobs').fetchone()
        actual = {'claimed_attempt': row['attempts'], **json.loads(row['result'])}
        record('SR07', 'Expired worker cannot overwrite the successor completion', actual, actual['finished_attempt'] == 2)

    with TemporaryDirectory(prefix='scheduler-review-') as directory:
        scheduler = Scheduler(Store(Path(directory) / 'app.sqlite'), [job := Job()])
        scheduler.tick(fixtures.TODAY)
        scheduler.tick(fixtures.TODAY + timedelta(days=7))
        with scheduler.store.connection() as db:
            attempts = db.execute('SELECT attempts FROM scheduled_jobs WHERE due_key=?', (fixtures.TODAY.date().isoformat(),)).fetchone()[0]
        record('SR08', 'Recover stored unfinished due keys across a week rollover', {'old_due_key_attempts': attempts}, attempts > 1)

    manifest = {'scope': 'Labelled fixtures; isolated temporary stores; no provider calls or external effects',
                'code_hashes': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in [*sorted((ROOT / 'backend/src/investorpulse').glob('*.py')), Path(__file__)]},
                'findings': findings}
    (output / 'scheduler-review.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'output': str(output.relative_to(ROOT)), 'probes': len(findings),
                      'unmet_contracts': sum(not f['contract_met'] for f in findings)}))


if __name__ == '__main__':
    main()
