import json
from pathlib import Path
import sqlite3

import pytest
from fastapi.testclient import TestClient
from investorpulse.api import create_app
from investorpulse.config import Settings
from investorpulse.deployment import backup, restore, verify_candidate
from investorpulse.store import Store
from prepare_deployment import ROOT, freeze, public_assets


def state(directory):
    directory.mkdir()
    store = Store(directory / 'app.sqlite')
    with store.connection() as db:
        db.execute('CREATE TABLE effects(id TEXT PRIMARY KEY,data TEXT NOT NULL,lease_until REAL DEFAULT 0,fence INTEGER DEFAULT 0)')
        for id, status in [('waiting', 'approved'), ('lost', 'unknown'), ('done', 'confirmed')]:
            db.execute('INSERT INTO effects(id,data) VALUES(?,?)', (id, json.dumps({'state': status, 'operation_key': id})))
    for name in ['checkpoints.sqlite', 'provider-usage.sqlite']:
        with sqlite3.connect(directory / name) as db:
            db.execute('CREATE TABLE marker(value TEXT)')
            db.execute("INSERT INTO marker VALUES('preserve')")
    return store


def test_backup_restore_preserves_all_stores_and_fences_unconfirmed_effects(tmp_path):
    state(tmp_path / 'source')
    manifest = backup(tmp_path / 'source', tmp_path / 'backup', services_stopped=True)
    assert len(manifest['files']) == 3
    recovered = restore(tmp_path / 'backup', tmp_path / 'restored', services_stopped=True)
    assert recovered['fenced_effects'] == 2 and recovered['effects_blocked']
    with sqlite3.connect(tmp_path / 'restored/app.sqlite') as db:
        records = {id: json.loads(data) for id, data in db.execute('SELECT id,data FROM effects')}
    assert records['done']['state'] == 'confirmed'
    assert records['waiting']['state'] == records['lost']['state'] == 'reconciliation_required'
    assert records['waiting']['operation_key'] == 'waiting'
    for name in ['checkpoints.sqlite', 'provider-usage.sqlite']:
        with sqlite3.connect(tmp_path / 'restored' / name) as db:
            assert db.execute('SELECT value FROM marker').fetchone()[0] == 'preserve'
    with pytest.raises(FileExistsError):
        restore(tmp_path / 'backup', tmp_path / 'restored', services_stopped=True)


def test_backup_requires_stopped_workers_and_corruption_cannot_create_restore(tmp_path):
    state(tmp_path / 'source')
    with pytest.raises(ValueError):
        backup(tmp_path / 'source', tmp_path / 'backup', services_stopped=False)
    assert not (tmp_path / 'backup').exists()
    backup(tmp_path / 'source', tmp_path / 'backup', services_stopped=True)
    with (tmp_path / 'backup/app.sqlite').open('ab') as file:
        file.write(b'changed')
    with pytest.raises(ValueError):
        restore(tmp_path / 'backup', tmp_path / 'restored', services_stopped=True)
    assert not (tmp_path / 'restored').exists()


def test_restored_history_blocks_live_effect_configuration(tmp_path, monkeypatch):
    monkeypatch.setenv('INVESTORPULSE_PROXY_TOKEN', 'x' * 32)
    monkeypatch.setenv('INVESTORPULSE_DB_PATH', str(tmp_path / 'app.sqlite'))
    monkeypatch.setenv('INVESTORPULSE_EFFECTS_ENABLED', '1')
    (tmp_path / 'recovery.json').write_text('{}')
    with pytest.raises(RuntimeError, match='reconciliation'):
        Settings.load()


def test_candidate_context_contains_all_preparations_without_private_assets(tmp_path):
    manifest = freeze(ROOT, tmp_path / 'candidate', [])
    context = tmp_path / 'candidate/context'
    files = set(manifest['files'])
    assert 'data/research/home-insights.json' in files
    assert 'data/preparation/p4-20261221-exit-load-definition/receipt.json' in files
    assert not any('private' in name or name.endswith('.sqlite') or Path(name).name.startswith('.env') for name in files)
    assert verify_candidate(context / 'deploy/candidate.json', context) == manifest['candidate_id']
    settings = Settings(tmp_path / 'app.sqlite', context / 'data/research', 'x' * 32,
        context / 'data/preparation/p12-20261220-final',
        preparations=tuple(context / 'data/preparation' / name for name in json.loads((ROOT / 'deploy/assets.json').read_text())['preparations'][1:]),
        candidate_id=manifest['candidate_id'])
    app = create_app(settings, worker=False)
    with TestClient(app) as client:
        assert client.get('/healthz').json()['candidate_id'] == manifest['candidate_id']
        assert client.get('/readyz').status_code == 200
        assert app.state.corpus.all() == []  # Shipping evidence never admits it.
        app.state.effects_ready = False
        assert client.get('/readyz').status_code == 503
    asset = context / 'backend/src/investorpulse/serve.py'
    asset.write_text(asset.read_text() + '\n# changed\n')
    with pytest.raises(ValueError, match='changed'):
        verify_candidate(context / 'deploy/candidate.json', context)


def test_snapshot_hash_mismatch_is_rejected_before_packaging(tmp_path):
    (tmp_path / 'deploy').mkdir()
    config = {'research': [], 'preparations': ['sample']}
    (tmp_path / 'deploy/assets.json').write_text(json.dumps(config))
    base = tmp_path / 'data/preparation/sample'
    base.mkdir(parents=True)
    (base / 'receipt.json').write_text(json.dumps({'schema_version': 'p1.preparation.v1', 'output_hashes': {'sources.json': 'wrong'}}))
    (base / 'sources.json').write_text('[]')
    with pytest.raises(ValueError, match='hash changed'):
        public_assets(tmp_path)
