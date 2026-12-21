"""Verify the cleared private seed and export the protected import schema."""
import argparse
import csv
from datetime import datetime, timedelta
import hashlib
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'backend/src'))
from investorpulse.privacy import sensitive
from investorpulse.weekly import IST, parse_date


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--output-name', required=True)
    parser.add_argument('--source-use-cleared', action='store_true')
    args = parser.parse_args()
    if not args.source_use_cleared: parser.error('Explicit internal-analysis and public-quote source clearance is required.')
    if not __import__('re').fullmatch(r'[a-z0-9][a-z0-9-]{1,80}', args.output_name): parser.error('Use a new simple output name.')
    manifest_path = ROOT/'data/research/seed-candidate-manifest.json'
    manifest = json.loads(manifest_path.read_text())
    source = ROOT/'data/private/seed-candidate/reviews-2026-12-07.csv'
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != manifest['sha256']: raise RuntimeError('Seed differs from the pinned source manifest.')
    reader = csv.DictReader(io.StringIO(raw.decode())); rows = list(reader)
    allowed = {'review_ref','store','date','rating','text','redacted','quarantined','verbatim_quote_eligible'}
    if set(reader.fieldnames) != allowed or len(rows) != manifest['records']: raise RuntimeError('Seed schema or count changed.')
    start = datetime.strptime(manifest['week']['start'], '%Y-%m-%d').replace(tzinfo=IST); end = start+timedelta(days=7)
    if len({r['review_ref'] for r in rows}) != len(rows): raise RuntimeError('Inspect duplicated anonymous references.')
    for row in rows:
        if sensitive(row['text']) or not row['text'].strip(): raise RuntimeError('Seed contains an input needing privacy review.')
        if not 1 <= int(row['rating']) <= 5 or not start <= datetime.fromisoformat(parse_date(row['date'])) < end: raise RuntimeError('Seed period/rating changed.')
        if row['redacted'] != 'False' or row['quarantined'] != 'False' or row['verbatim_quote_eligible'] not in {'True','False'}:
            raise RuntimeError('A nonverbatim/uncertain row needs separate source/context review; preserve the original seed.')
    output = ROOT/'data/private'/args.output_name; output.mkdir(mode=0o700, exist_ok=False)
    buffer = io.StringIO(); writer = csv.DictWriter(buffer, fieldnames=['date','rating','text','review_id','quote_eligible'], lineterminator='\n')
    writer.writeheader()
    for row in rows:
        writer.writerow({'date':row['date'],'rating':row['rating'],'text':row['text'],'review_id':row['review_ref'],
                         'quote_eligible':row['verbatim_quote_eligible'].lower()})
    csv_path = output/'reviewed.csv'; csv_path.write_text(buffer.getvalue()); csv_path.chmod(0o600)
    receipt = {'status':'prepared_for_protected_import','source_use_clearance':'User explicitly confirmed internal AI analysis and public quote reuse on 21 December 2026.',
               'original_manifest_sha256':hashlib.sha256(manifest_path.read_bytes()).hexdigest(),'source_sha256':manifest['sha256'],
               'source_ref':'google-play-cleared-dec-seven','source_url':manifest['source_url'],'week':manifest['week'],
               'records':len(rows),'import_sha256':hashlib.sha256(csv_path.read_bytes()).hexdigest(),
               'privacy_checks':{'identity_columns_absent':True,'unique_anonymous_refs':len(rows),'detected_sensitive_texts':0,'quarantined':0,'redacted':0},
               'quote_eligible':sum(r['verbatim_quote_eligible']=='True' for r in rows),
               'privacy_limits':'Pattern checks plus original sanitized capture; exact selected quote context and public projection still require their own version-specific review.'}
    (output/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n'); (output/'receipt.json').chmod(0o600)
    print(json.dumps({'output':str(output.relative_to(ROOT)),'records':len(rows),'import_sha256':receipt['import_sha256']}))


if __name__ == '__main__': main()
