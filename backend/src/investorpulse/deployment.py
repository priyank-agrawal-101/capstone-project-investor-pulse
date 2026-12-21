"""Offline private state transfer with SQLite backups and conservative effect recovery."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import uuid

DATABASES = ('app.sqlite', 'checkpoints.sqlite', 'provider-usage.sqlite')
RECEIPTS = ('provider-capability.json', 'groq-capability.json', 'generated-family.json')


def verify_candidate(path: Path, root: Path) -> str:
    from .store import digest
    manifest = json.loads(path.read_text())
    identity = {key: value for key, value in manifest.items() if key != 'candidate_id'}
    if manifest['schema'] != 'deployment-candidate.v1' or digest(identity) != manifest['candidate_id']:
        raise ValueError('Invalid deployment candidate identity.')
    for relative, expected in manifest['files'].items():
        if relative.startswith(('backend/src/', 'data/')):
            asset = root / relative
            if not asset.resolve().is_relative_to(root.resolve()) or file_hash(asset) != expected:
                raise ValueError('Deployed candidate code or evidence changed.')
    return manifest['candidate_id']


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_db(path: Path):
    return sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)


def integrity(path: Path):
    with closing(read_db(path)) as db:
        if db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('Database integrity check failed.')


def backup(source: Path, output: Path, *, services_stopped: bool) -> dict:
    if not services_stopped:
        raise ValueError('Stop all API, weekly and effect workers before backing up related stores.')
    if not all((source / name).is_file() for name in DATABASES):
        raise ValueError('App, checkpoint and quota stores must all be present.')
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    files = {}
    for name in DATABASES:
        target = output / name
        with closing(read_db(source / name)) as origin, closing(sqlite3.connect(target)) as destination:
            origin.backup(destination)
        target.chmod(0o600)
        integrity(target)
        files[name] = file_hash(target)
    for name in RECEIPTS:
        if (source / name).is_file():
            shutil.copyfile(source / name, output / name)
            (output / name).chmod(0o600)
            files[name] = file_hash(output / name)
    manifest = {'schema': 'private-backup.v1', 'files': files,
                'mcp_history': 'Separate MCP service store must be retained and reconciled before enabling effects.'}
    (output / 'backup.json').write_text(json.dumps(manifest, indent=2) + '\n')
    (output / 'backup.json').chmod(0o600)
    return manifest


def restore(source: Path, target: Path, *, services_stopped: bool) -> dict:
    if not services_stopped:
        raise ValueError('Stop all services before restoring state.')
    manifest = json.loads((source / 'backup.json').read_text())
    files = manifest['files']
    if manifest['schema'] != 'private-backup.v1' or not set(DATABASES) <= files.keys() or not files.keys() <= set(DATABASES + RECEIPTS):
        raise ValueError('Invalid backup manifest.')
    for name, expected in files.items():
        path = source / name
        if path.is_symlink() or file_hash(path) != expected:
            raise ValueError('Backup hash verification failed.')
        if name in DATABASES:
            integrity(path)
    # Never overwrite an existing volume or discard its duplicate-prevention history.
    target.mkdir(parents=True, exist_ok=False, mode=0o700)
    for name in files:
        shutil.copyfile(source / name, target / name)
        (target / name).chmod(0o600)
    epoch = str(uuid.uuid4())
    fenced = 0
    with closing(sqlite3.connect(target / 'app.sqlite')) as db, db:
        exists = db.execute("SELECT 1 FROM sqlite_master WHERE name='effects'").fetchone()
        if exists:
            for id, raw in db.execute('SELECT id,data FROM effects').fetchall():
                effect = json.loads(raw)
                if effect['state'] not in {'confirmed', 'rejected', 'stale'}:
                    effect['state'] = 'reconciliation_required'
                    effect['outcome'] = {'code': 'RESTORED_HISTORY_REQUIRES_RECONCILIATION'}
                    db.execute('UPDATE effects SET data=?,lease_until=0,fence=fence+1 WHERE id=?', (json.dumps(effect), id))
                    fenced += 1
    recovery = {'epoch': epoch, 'fenced_effects': fenced, 'effects_blocked': True,
                'instruction': 'Reconcile the separate MCP history and all post-backup effects before removing this marker.'}
    (target / 'recovery.json').write_text(json.dumps(recovery, indent=2) + '\n')
    (target / 'recovery.json').chmod(0o600)
    return recovery


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['backup', 'restore'])
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--target', type=Path, required=True)
    parser.add_argument('--services-stopped', action='store_true')
    args = parser.parse_args()
    result = (backup if args.action == 'backup' else restore)(args.source, args.target, services_stopped=args.services_stopped)
    print(json.dumps({'action': args.action, 'files': len(result.get('files', {})), 'fenced_effects': result.get('fenced_effects', 0)}))


if __name__ == '__main__':
    main()
