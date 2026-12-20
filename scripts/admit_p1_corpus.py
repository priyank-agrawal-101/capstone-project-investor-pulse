"""Admit a conservatively reviewed P1 subset and record real-corpus local acceptance."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend/src'))
from investorpulse.corpus import Corpus
from investorpulse.domain import Ask, CandidateDecision, CorpusActivation, DomainError
from investorpulse.privacy import procedure_excerpt, validate_reply
from investorpulse.questions import Questions
from investorpulse.store import Store, digest

# Reviewed complete procedural content; no mandate limits, financial dates or fund terms.
PROCEDURE = 'passage_39d75f6d4ff10dbd597fbb83'


def reviewed_subset(corpus):
    versions = corpus.versions
    counts = Counter()
    dispositions = []
    with corpus.store.connection() as db:
        rows = db.execute('SELECT id,data,hash FROM corpus_candidates ORDER BY id').fetchall()
    for row in rows:
        candidate = json.loads(row['data']);record=candidate['record'];role=candidate['role']
        confident = (role=='fact' and record['field'] in {'nav','ber','ter'} and record['disposition']=='reviewable'
                     and not candidate['conflicts'] and not candidate['exclusions'] and record.get('effective_date')
                     and record['availability']=='available' and record['unit'] in {'INR','percent'}
                     and record['verification'] in {'unique_code_ISIN_Direct_Growth','unique_AMC_NAV_name_NSDL_Direct_Plan_date'})
        confident = confident or candidate['id']==PROCEDURE
        currency = 'dated' if role=='fact' else 'snapshot'
        if candidate['id']==PROCEDURE:
            validate_reply(procedure_excerpt(record['text']), versions.source(candidate))
        request=CandidateDecision(candidate_hash=row['hash'],decision='approve' if confident else 'exclude',role=role,
                                  currency=currency if confident else 'uncertain',reviewed=True,reviewer='implementation_review')
        versions.decide(row['id'],request)
        counts[request.decision+':'+role]+=1
        dispositions.append({'id':row['id'],'candidate_hash':row['hash'],'role':role,'decision':request.decision,
                             'reason':'verified dated AMFI identity/disclosure' if confident and role=='fact' else
                                      'complete reviewed UPI AutoPay procedure; labelled capture date' if confident else
                                      'excluded: conflicting, uncertain, quarantined or outside the confidently reviewed subset'})
    if counts['approve:fact'] != 90 or counts['approve:support'] != 1:
        raise DomainError('COVERAGE_CHANGED','The reviewed input differs from the pinned 30-scheme subset; inspect it before activation.')
    return dict(counts),dispositions


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-name',required=True)
    parser.add_argument('--store',type=Path,default=ROOT/'.local/app.sqlite')
    args=parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',args.output_name):parser.error('Use a simple new output name.')
    output=ROOT/'data/admission'/args.output_name
    output.mkdir(parents=True,exist_ok=False)
    corpus=Corpus(Store(args.store),ROOT/'data/research')
    imported=corpus.versions.import_prepared(ROOT/'data/preparation/p12-20261220-final',ROOT)
    counts,decisions=reviewed_subset(corpus)
    build=corpus.versions.build()
    activation=corpus.versions.activate(build['id'],CorpusActivation(build_hash=build['build_hash'],expected_active=corpus.versions.active_id()))
    # Acceptance runs use real official evidence and labelled questions in a separate temporary store.
    with TemporaryDirectory(prefix='investorpulse-p13-acceptance-') as temp:
        fixture=Corpus(Store(Path(temp)/'acceptance.sqlite'),ROOT/'data/research')
        fixture.versions.import_prepared(ROOT/'data/preparation/p12-20261220-final',ROOT)
        reviewed_subset(fixture)
        fixture_build=fixture.versions.build();fixture.versions.activate(fixture_build['id'],CorpusActivation(build_hash=fixture_build['build_hash']))
        questions=Questions(fixture.store,fixture);owner=str(uuid.uuid4());results=[]
        for scheme in sorted(fixture_build['receipt']['scheme_coverage'],key=lambda r:r['scheme_id']):
            for field in ('nav','ber','ter'):
                q=questions.ask(owner,Ask(text='What is the '+field.upper()+'?',fund_id=scheme['scheme_id'],key=str(uuid.uuid4())))
                questions.work_once();result=questions.get(q.id,owner)
                if result.status!='answered':raise RuntimeError('Real-corpus typed acceptance failed: '+scheme['scheme_id']+':'+field)
                results.append({'scheme_id':scheme['scheme_id'],'field':field,'status':result.status,'source_id':result.reply.source.id})
            # The ordinary intake ceiling is respected; acceptance never disables it.
            owner=str(uuid.uuid4())
        q=questions.ask(owner,Ask(text='What is UPI AutoPay, and how does it work for Mutual Fund SIP payments on Groww?',key=str(uuid.uuid4())))
        questions.work_once();procedure=questions.get(q.id,owner)
        if procedure.status!='answered':raise RuntimeError('Real-corpus procedure acceptance failed.')
        held=questions.ask(owner,Ask(text='What is the exit load?',fund_id='groww-liquid-fund-direct-growth',key=str(uuid.uuid4())))
        questions.work_once();held=questions.get(held.id,owner)
        if held.reply:raise RuntimeError('Excluded term unexpectedly answered.')
        acceptance={'typed_checks':results,'procedure':{'status':procedure.status,'source_id':procedure.reply.source.id},
                    'excluded_term':{'status':held.status,'reply_withheld':held.reply is None},'scope':'real official corpus, deterministic services, isolated labelled questions; no live model'}
    receipt={'schema_version':'p13.admission.v1','import':imported,'decisions':counts,'build':build,'activation':activation,
             'acceptance':acceptance,'code_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in
               [Path(__file__),*sorted((ROOT/'backend/src/investorpulse').glob('*.py'))]},'model_calls':0,'feedback_imports':0,'external_writes':0}
    for name,value in [('receipt',receipt),('decisions',decisions),('build',build),('acceptance',acceptance)]:
        (output/(name+'.json')).write_text(json.dumps(value,indent=2)+'\n')
    (output/'README.md').write_text('# P1.3 / P1.4 local corpus acceptance\n\n'
        'User-authorized implementation review admitted 90 dated AMFI NAV/BER/TER facts across 30 Direct Growth schemes and one complete UPI AutoPay procedure. The procedure uses its explicit capture date; no unresolved document date is inferred. All other candidates are excluded from this subset. Source snapshots and initial failures are preserved.\n\n'
        '- [Receipt](receipt.json): immutable build identity, source/parser/index configuration, full coverage/gaps, decision counts and code hashes.\n'
        '- [Decisions](decisions.json): exact-content implementation review and exclusions.\n'
        '- [Build](build.json): active version and complete role/field/support dispositions.\n'
        '- [Acceptance](acceptance.json): 90 real-corpus typed answers, the complete procedure and withheld uncertain exit-load term, using isolated labelled questions.\n\n'
        'These checks establish deterministic software/evidence behavior. Live agents, broad support/education qualification, private feedback activation, MCP and hosting remain separate gates.\n')
    print(json.dumps({'active':activation['active'],'decisions':counts,'typed_checks':len(results),'procedure':procedure.status,'excluded_term':held.status,'output':str(output.relative_to(ROOT))}))


if __name__=='__main__':main()
