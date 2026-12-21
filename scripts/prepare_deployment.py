"""Freeze an allowlisted backend context and matching frontend; never deploy or copy private state."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend/src'))
from investorpulse.store import digest


def checked_file(root: Path, relative: str, expected: str | None = None) -> Path:
    path = root / relative
    if Path(relative).is_absolute() or '..' in Path(relative).parts or path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('Asset path must stay inside the project without symlinks.')
    if not path.is_file():
        raise ValueError(f'Missing candidate asset: {relative}')
    if expected and hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f'Candidate asset hash changed: {relative}')
    return path


def public_assets(root: Path) -> set[str]:
    config = json.loads((root / 'deploy/assets.json').read_text())
    files = set()
    for name in config['research']:
        if Path(name).name != name:
            raise ValueError('Research filenames must be basenames.')
        files.add('data/research/' + name)
    for name in config['preparations']:
        if not re.fullmatch(r'[a-z0-9-]+', name):
            raise ValueError('Invalid preparation name.')
        base = 'data/preparation/' + name + '/'
        receipt_path = checked_file(root, base + 'receipt.json')
        receipt = json.loads(receipt_path.read_text())
        if receipt['schema_version'] != 'p1.preparation.v1':
            raise ValueError('Unsupported preparation.')
        files.add(base + 'receipt.json')
        for filename, expected in receipt['output_hashes'].items():
            if Path(filename).name != filename:
                raise ValueError('Preparation filenames must be basenames.')
            checked_file(root, base + filename, expected)
            files.add(base + filename)
        for snapshot in json.loads((root / (base + 'sources.json')).read_text()):
            relative = snapshot['snapshot_path']
            parts = Path(relative).parts
            if len(parts) != 5 or parts[:2] != ('data', 'acquisition') or parts[3] != 'snapshots':
                raise ValueError('Only official acquisition snapshots belong in an image.')
            checked_file(root, relative, snapshot['sha256'])
            files.add(relative)
    for relative in files:
        checked_file(root, relative)
    return files


def freeze(root: Path, output: Path, evidence: list[str]) -> dict:
    assets = public_assets(root)
    files = assets | {'backend/Dockerfile', 'backend/requirements.txt', 'backend/requirements.lock',
                      'railway.json', 'deploy/assets.json', 'frontend/package.json', 'frontend/package-lock.json',
                      'frontend/tsconfig.json', 'frontend/next-env.d.ts', 'frontend/next.config.ts', 'frontend/postcss.config.mjs'}
    for directory, suffixes in [('backend/src', {'.py'}), ('frontend/src', {'.ts', '.tsx', '.css'}), ('frontend/public', None)]:
        base = root / directory
        if base.exists():
            files.update(str(p.relative_to(root)) for p in base.rglob('*') if p.is_file() and (suffixes is None or p.suffix in suffixes))
    for relative in evidence:
        if not relative.startswith('data/evals/') or not relative.endswith('.json'):
            raise ValueError('Local gate references must be public evaluation JSON.')
        checked_file(root, relative)
    hashes = {relative: hashlib.sha256(checked_file(root, relative).read_bytes()).hexdigest() for relative in sorted(files)}
    identity = {'schema': 'deployment-candidate.v1', 'files': hashes,
                'local_evidence': {relative: hashlib.sha256(checked_file(root, relative).read_bytes()).hexdigest() for relative in evidence}}
    manifest = {**identity, 'candidate_id': digest(identity)}
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    for relative in sorted(files):
        target = output / 'context' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(checked_file(root, relative, hashes[relative]), target)
    target = output / 'context/deploy/candidate.json'
    target.write_text(json.dumps(manifest, indent=2) + '\n')
    (output / 'context/.dockerignore').write_text('frontend\n**/__pycache__\n**/node_modules\n**/.next\n')
    (output / 'candidate.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-name', required=True)
    parser.add_argument('--evidence', action='append', default=[])
    args = parser.parse_args()
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,80}', args.output_name):
        parser.error('Use a new safe output name.')
    output = ROOT / '.local/deployment' / args.output_name
    manifest = freeze(ROOT, output, args.evidence)
    print(json.dumps({'candidate_id': manifest['candidate_id'], 'files': len(manifest['files']),
                      'context': str(output.relative_to(ROOT) / 'context'), 'deployed': False}))


if __name__ == '__main__':
    main()
