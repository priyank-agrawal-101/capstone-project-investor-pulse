import json
from pathlib import Path
import sqlite3
import shutil
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from investorpulse.api import create_app
from investorpulse.config import Settings
from investorpulse.deployment import backup, restore, verify_candidate
from investorpulse.store import Store
from prepare_deployment import ROOT, freeze, public_assets, dockerignore, BUILD_FILES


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


def test_restore_preserves_terminal_rejections_and_stale_effects(tmp_path):
    store=state(tmp_path/'source')
    with store.connection() as db:
        for id,status in [('rejected','rejected'),('stale','stale')]:
            db.execute('INSERT INTO effects(id,data) VALUES(?,?)',(id,json.dumps({'state':status,'operation_key':id})))
    backup(tmp_path/'source',tmp_path/'backup',services_stopped=True)
    result=restore(tmp_path/'backup',tmp_path/'restored',services_stopped=True)
    with sqlite3.connect(tmp_path/'restored/app.sqlite') as db:
        values={id:json.loads(raw)['state'] for id,raw in db.execute('SELECT id,data FROM effects')}
    assert values['rejected']=='rejected' and values['stale']=='stale' and result['fenced_effects']==2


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
    assert 'scripts/prepare_deployment.py' in files and '.dockerignore' in files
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


def test_bare_git_build_generates_same_candidate_without_credentials_or_private_state(tmp_path):
    original = freeze(ROOT, tmp_path / 'local-package', [])
    checkout = tmp_path / 'checkout'
    # This contains precisely the public files that Git/Docker need, without generated outputs.
    shutil.copytree(tmp_path / 'local-package/context', checkout)
    (checkout / 'deploy/candidate.json').unlink()
    assert not (checkout / '.local').exists()
    result = subprocess.run([sys.executable, 'scripts/prepare_deployment.py', '--output-name', 'image-build'],
                            cwd=checkout, env={}, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    generated = checkout / '.local/deployment/image-build/context'
    receipt = json.loads((generated / 'deploy/candidate.json').read_text())
    assert receipt['candidate_id'] == original['candidate_id']
    assert verify_candidate(generated / 'deploy/candidate.json', generated) == original['candidate_id']
    assert not any(name.startswith(('.local/', 'data/private/')) or Path(name).name.startswith('.env') for name in receipt['files'])


def test_stale_docker_allowlist_fails_closed_without_creating_package(tmp_path):
    checkout = tmp_path / 'checkout'
    shutil.copytree(ROOT / 'deploy', checkout / 'deploy')
    # Reuse only immutable public assets; no private app store is needed for validation.
    for name in public_assets(ROOT) | BUILD_FILES:
        target = checkout / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    (checkout / '.dockerignore').write_text('**\n!data/**\n')
    with pytest.raises(ValueError, match='allowlist is stale'):
        freeze(checkout, tmp_path / 'package', [])
    assert not (tmp_path / 'package').exists()


def test_docker_data_inputs_are_exact_public_assets_and_source_code_is_allowed():
    rules = dockerignore(ROOT).splitlines()
    selected = {line[1:] for line in rules if line.startswith('!data/') and not line.endswith('/')}
    assert selected == public_assets(ROOT)
    assert '!backend/src/**' in rules and '!frontend/src/**' in rules
    assert not any('private' in name or 'google_play' in name or name.startswith('.local/') for name in selected)
    assert rules[1] == '**' and '**/.env*' in rules and '**/*.sqlite' in rules
