"""Reproduce exact implementation-reviewed Groww table projections from immutable official PDFs.

No network, HDFC access, model call, admission or activation. Original preparations remain intact.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data/preparation/p12-20261220-final'
VERSION = 'pd02.scheme-terms.v2'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-name', required=True)
    parser.add_argument('--supersedes', type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,79}', args.output_name): parser.error('Use a new simple output name.')
    output = ROOT / 'data/preparation' / args.output_name
    output.mkdir(exist_ok=False)
    sources = {s['snapshot_id']:s for s in json.loads((BASE/'sources.json').read_text())}
    documents = json.loads((BASE/'documents.json').read_text())
    identities = [i for i in json.loads((BASE/'identities.json').read_text()) if i['scheme_id'].startswith('groww-')]
    passages, selected, reviews = [], {}, []
    prior = json.loads((args.supersedes/'passages.json').read_text()) if args.supersedes else []

    def add(source, doc, schemes, fields, text, location, conditions=None):
        record = {'schema_version':'p1.passage.v1','source_id':source['snapshot_id'],'role':'scheme_terms','scheme_ids':schemes,
                  'topic_tags':fields,'text':text,'heading_ancestry':['Groww scheme terms', *fields], 'location':location,
                  'document_date':doc['document_date'],'effective_dates':[], 'checked_at':source['checked_at'],
                  'quality_reasons':[],'disposition':'reviewable','conditions':{'complete_excerpt':True, **(conditions or {})}}
        record['passage_id'] = 'pd02-' + hashlib.sha256(json.dumps({'record':record,'normalizer':VERSION},sort_keys=True).encode()).hexdigest()[:24]
        passages.append(record);selected[source['snapshot_id']] = doc
        reviews.append({'id':record['passage_id'],'text_sha256':hashlib.sha256(text.encode()).hexdigest(),
                        'source_sha256':source['sha256'],'role':'scheme_terms','currency':'dated','supersession_reviewed':True,
                        'reviewer':'implementation_review','reason':'Exact PDF page/cell projection with preserved scheme, units, multiples and conditions; applicable saved addenda reviewed separately.'})
        previous = next((p for p in prior if p['scheme_ids']==schemes and p['topic_tags']==fields and p['text']==text), None)
        if previous: reviews[-1]['supersedes'] = previous['passage_id']

    for doc in documents:
        source = sources[doc['source_id']]
        if doc['kind'] != 'scheme_document' or '/KIM/' not in source['url'] or doc['quality_reasons']: continue
        scheme = doc['scheme_ids'][0]
        if scheme == 'groww-nifty-50-index-fund-direct-growth':
            doc = next(d for d in documents if d['source_id']=='snapshot_495be186096e549a3353712a')
            source = sources[doc['source_id']]
        reader = PdfReader(ROOT / source['snapshot_path'])
        texts = [p.extract_text() for p in reader.pages]
        full = '\n'.join(texts)
        match = re.search(r'Minimum\s+Application', full)
        if not match: raise ValueError('Missing primary minimum table: '+scheme)
        compact = re.sub(r'\s+', ' ', full[match.start():match.start()+3500])
        if not re.search(r'Rs\.?\s*500', compact): raise ValueError('Primary purchase amount needs new review: '+scheme)
        pages = [n+1 for n,t in enumerate(texts) if re.search(r'Minimum\s+Application', t)]
        page = pages[0]
        if scheme == 'groww-elss-tax-saver-fund-direct-growth':
            text = 'Ongoing: Rs.500 and in multiples of Rs.500/-. Switch-in amount: Rs.500 and in multiples of Rs.500/-. The minimum subscription limits for new purchases/additional purchases will apply to each Option separately.'
        elif scheme in {'groww-small-cap-fund-direct-growth','groww-large-cap-fund-direct-growth'}:
            text = 'Ongoing: Rs.500 and in multiples of Re. 1. Switch-in amount: Rs.500 and in multiples of Re.1. The minimum subscription limits for new purchases/additional purchases will apply to each Option separately.'
        elif scheme in {'groww-silver-etf-fof-direct-growth','groww-nifty-ev-new-age-automotive-etf-fof-direct-growth'}:
            text = 'Purchase: Rs.500 and in multiples of Re.1 for purchases and Re.0.01 for switches.'
        elif scheme == 'groww-arbitrage-fund-direct-growth':
            text = 'Lumpsum Purchase: Rs.500 and in multiples of Re.1. Minimum application amounts do not apply to mandatory investments under clause 7.14 of the Master Circular of Mutual Fund, as amended from time to time.'
        else:
            text = 'Purchase: Rs.500 and in multiples of Re.1 thereafter.'
        add(source,doc,[scheme],['minimum_lumpsum','minimum_application'],text,
            {'format':'pdf','pdf_pages':[page, min(page+1,len(texts))], 'table':'Minimum Application Amount',
             'column':'Purchase/ongoing and relevant switch qualifications', 'normalization':'Reviewed column projection; no redemption/additional-purchase substitution'})

    doc = next(d for d in documents if d['source_id']=='snapshot_c2471d2410eb968a07e9f5ba')
    source = sources[doc['source_id']]
    # KIM page 27 visually checked against the rendered official table: headers,
    # all-scheme/ELSS groups and all four frequency columns are retained.
    dates = 'SIP dates: daily, monthly and quarterly any date from 1 to 28, default 15; weekly 1, 8, 15 and 22.'
    normal = ('All Scheme SIP: Daily Rs.100 in multiples of Re.1, 180 instalments; Weekly Rs.100 in multiples of Re.1, 24 instalments; '
              'Monthly Rs.500 in multiples of Re.1, 12 instalments; Quarterly Rs.500 in multiples of Re.1, 4 instalments. '+dates)
    elss = ('Groww ELSS Tax Saver Fund SIP: Rs.500 in multiples of Rs.500 for daily, weekly, monthly and quarterly; '
            'minimum instalments respectively 180, 24, 12 and 4. '+dates)
    table = {'format':'pdf','pdf_pages':[27],'table':'SIP instalment options', 'columns':['Daily','Weekly','Monthly','Quarterly'],
             'normalization':'Visually reviewed cells; dates, multiples and minimum instalments retained'}
    add(source,doc,[i['scheme_id'] for i in identities if 'elss' not in i['scheme_id']],['minimum_sip','sip_allowed'],normal,table)
    add(source,doc,['groww-elss-tax-saver-fund-direct-growth'],['minimum_sip','sip_allowed'],elss,table)

    doc = next(d for d in documents if d['source_id']=='snapshot_93c5a7909bc3ea05703a3f6a')
    add(sources[doc['source_id']],doc,['groww-elss-tax-saver-fund-direct-growth'],['lock_in'],
        'STP and SWP for Groww ELSS Tax Saver Fund will be applicable after 3 years of lock-in period.',
        {'format':'pdf','pdf_pages':[29],'section':'STP/SWP terms, item 8'}, {'scope':'STP/SWP; per-allotment redemption rules not asserted'})

    doc = next(d for d in documents if d['source_id']=='snapshot_4af1f7bbfaccc25f650d4d19')
    add(sources[doc['source_id']],doc,['groww-large-cap-fund-direct-growth'],['exit_load'],
        'Exit: 1% if redeemed/switched out within 7 Days from the date of allotment. Nil if redeemed/switched out after 7 Days from the date of allotment.',
        {'format':'pdf','pdf_pages':[12],'section':'Load Structure','corroborating_sid':'snapshot_58b8699855934ec0f1261324, page 6'},
        {'corroboration':'Dated KIM and SID agree; no numeric fee calculation'})
    doc = next(d for d in documents if d['source_id']=='snapshot_93c5a7909bc3ea05703a3f6a')
    add(sources[doc['source_id']],doc,['groww-elss-tax-saver-fund-direct-growth'],['exit_load'],
        'Exit load: Nil. STP and SWP for Groww ELSS Tax Saver Fund will be applicable after 3 years of lock-in period.',
        {'format':'pdf','pdf_pages':[10,29],'section':'Load Structure and STP/SWP item 8','corroborating_sid':'snapshot_ceb905be5f47891f2cb0df1a, page 7'},
        {'scope':'Nil exit load does not remove lock-in restrictions'})

    records = {'sources': [sources[id] for id in sorted(selected)], 'documents':[selected[id] for id in sorted(selected)],
               'identities': identities,'passages':passages,'facts':[],'coverage':[], 'gaps':[], 'conflicts':[],'quarantine':[]}
    hashes = {}
    for name,value in records.items():
        path = output/(name+'.json');path.write_text(json.dumps(value,indent=2)+'\n');hashes[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
    (output/'receipt.json').write_text(json.dumps({'schema_version':'p1.preparation.v1','output_hashes':hashes,
        'extractor_version':'pd02.reviewed-pdf-columns.v1','normalizer_version':VERSION,'model_calls':0},indent=2)+'\n')
    (output/'reviews.json').write_text(json.dumps(reviews,indent=2)+'\n')
    (output/'README.md').write_text('# PD02 reviewed Groww terms\n\nOfficial saved KIM/SID column projections and the complete four-frequency SIP table. HDFC primary evidence is excluded by user instruction. Missing/current mode and tax-report claims remain explicit gaps. [Reviews](reviews.json) pin exact content/source hashes; [passages](passages.json) retain pages, columns, units, multiples and instalments. Preparation alone does not activate evidence.\n')
    print(json.dumps({'output':str(output.relative_to(ROOT)),'passages':len(passages),'sources':len(selected)}))


if __name__ == '__main__': main()
