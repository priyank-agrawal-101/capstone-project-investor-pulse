"""Admit only hash-pinned implementation-reviewed terms into an existing corpus."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'backend/src'))
from investorpulse.corpus import Corpus
from investorpulse.domain import CandidateDecision, CorpusActivation, DomainError
from investorpulse.store import Store


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preparation',type=Path,required=True)
    parser.add_argument('--store',type=Path,required=True)
    parser.add_argument('--output-name',required=True)
    args=parser.parse_args()
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,79}',args.output_name):parser.error('Use a new simple output name.')
    preparation=args.preparation.resolve()
    if not preparation.is_relative_to(ROOT/'data/preparation'):parser.error('Use a project preparation.')
    output=ROOT/'data/admission'/args.output_name;output.mkdir(exist_ok=False)
    corpus=Corpus(Store(args.store),ROOT/'data/research');versions=corpus.versions
    previous=versions.active_id()
    if not previous:raise RuntimeError('An existing reviewed corpus is required.')
    imported=versions.import_prepared(preparation,ROOT)
    reviews=json.loads((preparation/'reviews.json').read_text());decisions=[]
    for review in reviews:
        preview=versions.preview(review['id']);candidate=preview['candidate']
        if review['reviewer']!='implementation_review' or candidate['role']!='scheme_terms' or review['text_sha256']!=hashlib.sha256(candidate['record']['text'].encode()).hexdigest() or review['source_sha256']!=candidate['snapshot']['sha256']:
            raise RuntimeError('Exact source/content review mismatch.')
        request=CandidateDecision(candidate_hash=preview['candidate_hash'],decision='approve',role='scheme_terms',currency=review['currency'],
                                  supersession_reviewed=review['supersession_reviewed'],reviewed=True,reviewer='implementation_review')
        versions.decide(review['id'],request)
        decisions.append(review|{'candidate_hash':preview['candidate_hash']})
        if review.get('supersedes'):
            try: old=versions.preview(review['supersedes'])
            except DomainError as error:
                if error.code != 'NOT_FOUND': raise
                old=None
            if old:
                versions.decide(review['supersedes'],CandidateDecision(candidate_hash=old['candidate_hash'],decision='exclude',
                    role='scheme_terms',currency='superseded',reviewed=True,reviewer='implementation_review'))
    build=versions.build();activation=versions.activate(build['id'],CorpusActivation(build_hash=build['build_hash'],expected_active=previous))
    receipt={'previous_active':previous,'import':imported,'decisions':decisions,'build':build,'activation':activation,
             'review_type':'User-authorized hash-pinned implementation review; not independent human annotation',
             'model_calls':0,'feedback_imports':0,'google_effects':0}
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    (output/'README.md').write_text('# Exact prepared-term admission\n\n[Receipt](receipt.json) retains source/content hashes, prior/new active versions and exact decisions. Existing reviews, source exclusions and snapshots remain unchanged. This run makes no provider call, feedback import or Google effect. Store scope is set explicitly by the command.\n')
    print(json.dumps({'active':activation['active'],'decisions':len(decisions),'output':str(output.relative_to(ROOT))}))


if __name__=='__main__':main()
