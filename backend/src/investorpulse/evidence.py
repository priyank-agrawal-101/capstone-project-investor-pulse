"""Four bounded, read-only evidence tools shared by response and weekly services."""
from collections import Counter
from datetime import datetime, timezone
import json
import math
import re
import time
from typing import Protocol

from .corpus import Corpus
from .corpus_versions import tokens
from .domain import DomainError, Source
from .privacy import OUT_OF_SCOPE, safe_input, sensitive, validate_evidence_reply
from .rag_models import (Evidence, EvidenceResult, ExplainerRequest, FactRequest, PassageRequest,
                         ReviewEvidenceRequest, ReviewEvidenceResult, ReviewSpan, ToolTrace)
from .store import digest


class ToolBudget(Protocol):
    def reserve_tool(self, name: str) -> str: ...
    def context(self, text: str) -> None: ...
    def passages(self, ids: list[str]) -> None: ...


class EvidenceTools:
    def __init__(self, corpus: Corpus, budget: ToolBudget, *, access: str = 'investor', views: dict | None = None):
        self.corpus, self.store, self.budget, self.access = corpus, corpus.store, budget, access
        self._views: dict[str, tuple[list[Evidence], dict, dict, dict]] = views if views is not None else {}
        self.index_loads = 0

    def view(self, version: str | None):
        with self.store.connection() as db:
            bundle = self.corpus.versions.bundle(version, db)
            if bundle:
                key = version or self.corpus.versions.active_id(db)
                cached = self._views.get(key)
                if cached is None:
                    items = []
                    for c in bundle['candidates']:
                        r = c['record'];source = self.corpus.versions.source(c)
                        items.append(Evidence(id=c['id'],role=c['role'],source=source,
                            scheme_id=r.get('scheme_id') or (r.get('scheme_ids') or [None])[0],scheme_ids=r.get('scheme_ids',[]),field=r.get('field'),value=str(r['value']) if c['role']=='fact' else None,
                            unit=r.get('unit'),basis=r.get('basis'),conditions=r.get('conditions'),topic_tags=r.get('topic_tags',[]),text=source.text))
                    identities = bundle['identities']
                    index = {id: dict(counts) for id,counts in bundle['passage_index'].items()}
                    titles = {c['id']: ' / '.join(c['record'].get('heading_ancestry',[])) for c in bundle['candidates']}
                    cached = items,identities,index,titles
                    if len(self._views)>=2:self._views.pop(next(iter(self._views)))
                    self._views[key]=cached;self.index_loads+=1
                active = self.corpus.versions.bundle(db=db)
                refs = self.corpus.versions.sources(active,db) if active else {}
                eligible = [e for e in cached[0] if refs.get(e.source.id)==e.source]
                return eligible,*cached[1:]
            # Existing admitted foundation remains usable in fixture/legacy stores.
            items, identities, index, titles = [], {}, {}, {}
            for k in self.corpus.all(True):
                if k.kind=='fund':identities[k.id]={'name':k.title,'aliases':[k.title],'scheme_id':k.id}
            for k in self.corpus.all():
                if k.kind=='fund':
                    identities[k.id]={'name':k.title,'aliases':[k.title],'scheme_id':k.id}
                    for field,value in k.facts.items():
                        if field not in k.field_sources:continue
                        source=k.field_sources[field]
                        items.append(Evidence(id='legacy:'+k.id+':'+field,role='fact',source=source,scheme_id=k.id,field=field,
                            value=value,unit='percent' if field in {'ber','ter'} else 'INR' if field=='nav' else source.unit,basis=field.upper() if field in {'ber','ter'} else None,
                            conditions=value if field=='exit_load' else source.conditions,text=source.text))
                elif k.kind=='faq':
                    id='legacy:'+k.id
                    items.append(Evidence(id=id,role='support',source=k.source,topic_tags=[k.topic],text=k.text))
                    index[id]=dict(Counter(tokens(k.title+' '+k.text)));titles[id]=k.title
            return items,identities,index,titles

    def _result(self, tool, attempt, filters, selected, searched, gaps, start, outcome=None):
        passages=[e.id for e in selected if e.role!='fact']
        if passages:self.budget.passages(passages)
        for e in selected:self.budget.context(e.text)
        return EvidenceResult(evidence=selected,trace=ToolTrace(tool=tool,attempt_id=attempt,filters=filters,
            evidence_ids=[e.id for e in selected],searched_source_ids=sorted(set(searched)),gaps=gaps,
            outcome=outcome or ('hit' if selected and not gaps else 'incomplete' if selected else 'miss'),elapsed_ms=(time.perf_counter()-start)*1000))

    def lookup_fund_facts(self, request: FactRequest) -> EvidenceResult:
        start=time.perf_counter();attempt=self.budget.reserve_tool('lookup_fund_facts')
        items,identities,_,_=self.view(request.corpus_version)
        if request.scheme_id not in identities:raise DomainError('INVALID_IDENTITY','Choose a verified Direct Growth scheme.')
        scoped=[e for e in items if e.role=='fact' and e.scheme_id==request.scheme_id]
        selected=[e for field in request.fields for e in scoped if e.field==field and (not request.effective_date or e.source.date==request.effective_date)]
        fields={e.field for e in selected}
        gaps=[field for field in request.fields if field not in fields]
        return self._result('lookup_fund_facts',attempt,request.model_dump(),selected,[e.source.snapshot_id or e.source.id for e in scoped],gaps,start)

    def search_official_passages(self, request: PassageRequest) -> EvidenceResult:
        safe_input(request.query)
        start=time.perf_counter();attempt=self.budget.reserve_tool('search_official_passages')
        items,identities,index,_=self.view(request.corpus_version)
        bundle=self.corpus.versions.bundle(request.corpus_version)
        query_terms=tokens(request.query) if not bundle or bundle['receipt']['index_configuration'].get('tokenizer')=='support-aliases-v2' else re.findall(r'[a-z0-9]+',request.query.lower())
        if request.scheme_id and request.scheme_id not in identities:raise DomainError('INVALID_IDENTITY','Choose a verified scheme.')
        # A named scheme's conditions may only use scheme-specific terms.
        scoped=[e for e in items if e.role==request.role and request.topic in e.topic_tags and
                (request.scheme_id in e.scheme_ids if request.role=='scheme_terms' else e.scheme_id in {None,request.scheme_id})]
        average=sum(sum(index[e.id].values()) for e in scoped)/max(1,len(scoped));scores=[]
        for e in scoped:
            counts=index[e.id];score=0.0
            for term in set(query_terms):
                f=counts.get(term,0)
                if not f:continue
                df=sum(term in index[p.id] for p in scoped)
                score+=math.log(1+(len(scoped)-df+.5)/(df+.5))*f*2.2/(f+1.2*(.25+.75*sum(counts.values())/max(1,average)))
            if score>0:scores.append((score,e))
        selected=[e for _,e in sorted(scores,key=lambda p:(-p[0],p[1].id))[:request.limit]]
        filters=request.model_dump(exclude={'query'});filters['query_hash']=digest(request.query)
        return self._result('search_official_passages',attempt,filters,selected,[e.source.snapshot_id or e.source.id for e in scoped],[] if selected else ['no_matching_passage'],start)

    def get_approved_explainer(self, request: ExplainerRequest) -> EvidenceResult:
        safe_input(request.canonical_key)
        start=time.perf_counter();attempt=self.budget.reserve_tool('get_approved_explainer')
        with self.store.connection() as db:
            row=db.execute("SELECT * FROM approved_explainers WHERE canonical_key=? ORDER BY version DESC LIMIT 1",(request.canonical_key,)).fetchone()
            if not row:return self._result('get_approved_explainer',attempt,request.model_dump(),[],[],['no_approved_excerpt'],start)
            data=json.loads(row['data']);approval=json.loads(row['approval'])
            sources=[Source.model_validate(s) for s in data.get('sources',[])]
            valid=(row['status']=='active' and digest(data)==row['hash'] and approval.get('artifact_hash')==row['hash'] and approval.get('version')==row['version']
                   and approval.get('excerpt_hash')==digest(data.get('excerpt','')) and approval.get('decision')=='approve' and data.get('policy_version')==request.policy_version
                   and len({s.url.split('#')[0].rstrip('/') for s in sources})>=2 and all(self.corpus.current_source(s,db) for s in sources))
            if not valid:
                # Read-only: staleness is recomputed on every read; corpus retirement persists the status transition.
                return self._result('get_approved_explainer',attempt,request.model_dump(),[],[s.id for s in sources],['stale_approved_excerpt'],start,'stale')
            excerpt_sources=[s for s in sources if s.id in data.get('excerpt_source_ids',[])]
            text=validate_evidence_reply(data['excerpt'],excerpt_sources)
            base='excerpt:'+row['id']+':'+row['hash']
            selected=[Evidence(id=base if index==0 else base+':'+source.id,role='approved_excerpt',source=source,text=text,excerpt_id=row['id']) for index,source in enumerate(excerpt_sources)]
        return self._result('get_approved_explainer',attempt,request.model_dump(),selected,[s.id for s in sources],[],start)

    def get_review_evidence(self, request: ReviewEvidenceRequest) -> ReviewEvidenceResult:
        # Access comes only from a code-constructed weekly delegation, never investor arguments.
        if self.access!='weekly':raise DomainError('ACCESS_DENIED','Review evidence is private to authorized weekly work.',403)
        start_time=time.perf_counter();attempt=self.budget.reserve_tool('get_review_evidence')
        try:
            start,end=(datetime.fromisoformat(v.replace('Z','+00:00')) for v in (request.start,request.end))
            if not start.tzinfo or not end.tzinfo or start>=end or (end-start).days>7:raise ValueError()
        except ValueError:raise DomainError('INVALID_PERIOD','Use an explicit bounded timezone-aware period.') from None
        with self.store.connection() as db:
            if not db.execute('SELECT 1 FROM imports WHERE id=?',(request.import_id,)).fetchone():raise DomainError('NOT_FOUND','Reviewed import not found.',404)
            rows=db.execute('''SELECT r.data FROM import_reviews i JOIN reviews r ON r.id=i.review_id
                WHERE i.import_id=? AND r.date>=? AND r.date<? ORDER BY r.id LIMIT ?''',
                (request.import_id,start.astimezone(timezone.utc).isoformat(),end.astimezone(timezone.utc).isoformat(),request.limit)).fetchall()
        spans=[]
        for row in rows:
            r=json.loads(row['data']);text=r['text']
            if request.theme and r['theme']!=request.theme:continue
            if sensitive(text) or OUT_OF_SCOPE.search(text):continue
            import re
            words=list(re.finditer(r'\S+',text))
            if len(words)<10:continue
            end_offset=words[min(29,len(words)-1)].end();span=text[:end_offset]
            self.budget.context(span)
            spans.append(ReviewSpan(review_id=r['id'],date=r['date'],rating=r['rating'],theme=r['theme'],text=span,start=0,end=end_offset))
        trace=ToolTrace(tool='get_review_evidence',attempt_id=attempt,filters=request.model_dump(),evidence_ids=[s.review_id for s in spans],searched_source_ids=[request.import_id],
                        outcome='hit' if spans else 'miss',gaps=[] if spans else ['no_suitable_review_span'],elapsed_ms=(time.perf_counter()-start_time)*1000)
        return ReviewEvidenceResult(spans=spans,trace=trace)

    def resolve(self, ids: list[str], version: str | None) -> list[Evidence]:
        items,*_=self.view(version);by_id={e.id:e for e in items}
        return [by_id[id] for id in ids if id in by_id]
