"""Replay pinned PD01 exact-content reviews and activate a new local corpus."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend/src'))
from investorpulse.corpus import Corpus
from investorpulse.domain import CandidateDecision, CorpusActivation
from investorpulse.store import Store, digest

PREPARATION=ROOT/'data/preparation/pd01-20261221-reviewed'
CORRECTION=ROOT/'data/preparation/pd01-20261221-liquid-location'


def admit(corpus):
    previous=corpus.versions.active_id()
    if not previous:raise RuntimeError('Start with the existing reviewed corpus; never replace it with a new seed.')
    imported=corpus.versions.import_prepared(PREPARATION,ROOT)
    correction_import=corpus.versions.import_prepared(CORRECTION,ROOT)
    decisions=[]
    reviews=json.loads((PREPARATION/'reviews.json').read_text())+json.loads((CORRECTION/'reviews.json').read_text())
    for review in reviews:
        preview=corpus.versions.preview(review['id']);candidate=preview['candidate']
        if hashlib.sha256(candidate['record']['text'].encode()).hexdigest()!=review['text_sha256'] or candidate['snapshot']['sha256']!=review['source_sha256']:
            raise RuntimeError('The pinned exact review differs from prepared content.')
        request=CandidateDecision(candidate_hash=preview['candidate_hash'],decision='approve',role=review['role'],
            currency=review['currency'],supersession_reviewed=review['supersession_reviewed'],reviewed=True,reviewer=review['reviewer'])
        corpus.versions.decide(review['id'],request)
        decisions.append(review|{'candidate_hash':preview['candidate_hash'],'decision':'approve'})
        if review.get('supersedes'):
            prior=corpus.versions.preview(review['supersedes'])
            corpus.versions.decide(review['supersedes'],CandidateDecision(candidate_hash=prior['candidate_hash'],decision='exclude',
                role=prior['candidate']['role'],currency='superseded',reviewed=True,reviewer='implementation_review'))
            decisions.append({'id':review['supersedes'],'candidate_hash':prior['candidate_hash'],'decision':'exclude',
                'reason':'Superseded supplementary page reference; exact claim text preserved in '+review['id']})
    build=corpus.versions.build()
    activation=corpus.versions.activate(build['id'],CorpusActivation(build_hash=build['build_hash'],expected_active=previous))
    return {'previous_active':previous,'import':imported,'correction_import':correction_import,'decisions':decisions,'build':build,'activation':activation,
            'reviews_sha256':hashlib.sha256((PREPARATION/'reviews.json').read_bytes()).hexdigest(),
            'correction_reviews_sha256':hashlib.sha256((CORRECTION/'reviews.json').read_bytes()).hexdigest(),
            'review_type':'User-authorized exact-content implementation review; not independent human review.',
            'model_calls':0,'feedback_imports':0,'external_writes':0}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--store',type=Path,default=ROOT/'.local/app.sqlite')
    parser.add_argument('--output-name',required=True)
    args=parser.parse_args()
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,79}',args.output_name):parser.error('Use a new simple output name.')
    output=ROOT/'data/admission'/args.output_name;output.mkdir(parents=True,exist_ok=False)
    receipt=admit(Corpus(Store(args.store),ROOT/'data/research'))
    for name,value in [('receipt',receipt),('decisions',receipt['decisions']),('build',receipt['build'])]:
        (output/(name+'.json')).write_text(json.dumps(value,indent=2)+'\n')
    (output/'README.md').write_text('# PD01 local source admission\n\n'
        'Pinned exact implementation reviews extend the existing corpus. Original decisions, source bytes, exclusions and retired dependencies remain preserved.\n\n'
        '- [Receipt](receipt.json): previous/new corpus, review hashes, counts, provenance and activation.\n'
        '- [Decisions](decisions.json): selected content and scope, dates, document supersession and unresolved conflicts.\n'
        '- [Build](build.json): admitted evidence and explicit field/topic gaps.\n\n'
        'Local activation only. Live response qualification and hosted deployment are separate.\n')
    print(json.dumps({'output':str(output.relative_to(ROOT)),'active':receipt['activation']['active'],'counts':receipt['build']['receipt']['counts_by_role']}))


if __name__=='__main__':main()
