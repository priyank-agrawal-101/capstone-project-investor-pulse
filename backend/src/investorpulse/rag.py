"""Bounded orchestration, evidence sufficiency, production and independent review."""
import json
import re
import uuid
from .corpus import normal
from .domain import DomainError
from .evidence import EvidenceTools
from .execution import Budget
from .privacy import OUT_OF_SCOPE, policy_limited_input, procedure_excerpt, safe_input, sensitive, validate_evidence_reply
from .provider import ModelGateway
from .rag_models import (Candidate, Claim, EvidencePlan, ExplainerRequest, FactRequest, PassageRequest,
                         RagRequest, RagResult, ReviewFindings, RouteDecision, Selection)
from .store import digest

POLICY='reply-gate-v2'
PROMPT='evidence-roles-v4-scoped-date-basis'

from .support_scopes import support_scope
from .retrieval_terms import search_tokens


def canonical_key(text,scheme=None,fields=None):
    if scheme and fields: return scheme+':'+','.join(sorted(fields))
    scope = support_scope(text)
    return scope.key if scope else 'support:'+normal(text)[:190]


class Orchestrator:
    def __init__(self,tools: EvidenceTools,gateway: ModelGateway):self.tools,self.gateway=tools,gateway

    def route(self,text,selected,version,budget: Budget) -> RouteDecision:
        safe_input(text)
        if policy_limited_input(text):return RouteDecision(intent='policy_limited',reason='unsupported_decision_or_account_scope')
        query=normal(text)
        if re.search(r'\b(regular|idcw|dividend)\b',query):return RouteDecision(intent='policy_limited',reason='unsupported_plan')
        if re.search(r'\binstant withdraw', query):
            return RouteDecision(intent='clarification',reason='withdrawal_product_required')
        if re.search(r'\b(?:deposit|trading balance|stocks|f o)\b', query):
            return RouteDecision(intent='policy_limited',reason='trading_source_outside_mutual_fund_scope')
        if re.search(r'\b(?:19|20)\d{2}\b',query) and not re.search(r'\bnav|\bber|\bter|expense|exit load|minimum|lock in',query):
            return RouteDecision(intent='unsupported',reason='requested_date_needs_evidence')
        evidence,identities,_,titles=self.tools.view(version)
        fields=[]
        patterns={'nav':r'\b(nav|net asset value)\b','ber':r'\b(ber|base expense)\b','ter':r'\b(ter|total expense)\b',
                  'exit_load':r'\bexit load\b','lock_in':r'\block in\b','minimum_sip':r'\bminimum (?:(?:daily|weekly|monthly|quarterly) )?sip\b|\b(?:smallest|minimum).*\bsip (?:amount|investment)\b',
                  'minimum_lumpsum':r'\bminimum (?:lump sum|lumpsum|one time)|\bsmallest lump sum',
                  'minimum_application':r'\bminimum (?:initial )?application(?: amount)?\b',
                  'sip_allowed':r'(?:is|are) sips? (?:allowed|available)|\bsip availability\b','lumpsum_allowed':r'(?:is|are) lump ?sum (?:allowed|available)|\blump sum availability\b'}
        for field,pattern in patterns.items():
            if re.search(pattern,query):fields.append(field)
        if re.search(r'expense (?:ratio|figure)',query) and not set(fields)&{'ber','ter'}:fields.extend(['ber','ter'])
        concept = re.fullmatch(
            r'(?:what (?:does (?:an? )?exit load means?|do you mean by (?:an? )?exit load|'
            r'is (?:an? )?exit load|is meant by (?:an? )?exit load|is the meaning of (?:an? )?exit load)|'
            r'(?:define|explain|meaning of|definition of) (?:an? )?exit load|'
            r'how does (?:an? )?exit load work)(?: in mutual funds)?', query)
        # A fund choice from an earlier clarification does not turn a definition into scheme terms.
        if fields == ['exit_load'] and concept:
            return RouteDecision(intent='support',topic='MF expenses',procedure='What is exit load?',reason='fund_concept_scope')
        matches=[]
        match_query=normal(re.sub(r'\band\b',' ',query))
        for id,identity in identities.items():
            aliases=[identity['name'],*identity.get('aliases',[])]
            for alias in aliases:
                alias=normal(re.sub(r'\b(Direct|Plan|Growth|Fund)\b','',alias,flags=re.I))
                alias=normal(re.sub(r'\band\b',' ',alias))
                if alias and re.search(r'(?<!\w)'+re.escape(alias)+r'(?!\w)',match_query):matches.append(id);break
        if selected and selected not in identities:return RouteDecision(intent='clarification',reason='unverified_selected_scheme')
        if len(matches)>1:return RouteDecision(intent='clarification',reason='multiple_schemes')
        if selected and matches and selected!=matches[0]:return RouteDecision(intent='clarification',reason='selected_scheme_differs')
        scheme=matches[0] if matches else selected
        if scheme and re.search(r'\binstant access|\biaf\b',query):
            return RouteDecision(intent='support',scheme_id=scheme,topic='instant_access',procedure=query,reason='scheme_facility_scope')
        if scheme and re.search(r'redemption charges|(?:charge|fee).*\b(?:day|days)\b',query) and not fields:fields=['exit_load']
        if fields:
            if not scheme and set(fields) <= {'ber','ter'} and re.search(r'why|difference|separately|charged|reflected',query):
                return RouteDecision(intent='support',topic='MF expenses',procedure=query,reason='expense_education_scope')
            if not scheme:return RouteDecision(intent='clarification',fields=fields,reason='scheme_required')
            if re.search(r'\b(?:19|20)\d{2}\b',query):return RouteDecision(intent='unsupported',scheme_id=scheme,fields=fields,reason='requested_date_needs_evidence')
            return RouteDecision(intent='fund_facts',scheme_id=scheme,fields=fields,reason='verified_exact_fields')
        exact=next((e for e in evidence if e.role in {'support','education'} and normal(titles.get(e.id,''))==query),None)
        topic=exact.topic_tags[0] if exact and exact.topic_tags else None
        mapping=[('statements/CAS',r'statement|\bcas\b|report'),('SIP/AutoPay',r'\bsips?\b|autopay|auto pay|mandate'),('KYC',r'kyc|know your customer'),('MF redemption',r'redeem|redemption|withdraw|payout'),
                 ('MF payments',r'pay|payment'),('login/security',r'log in|login|log(?:ging|ged)?(?: me)? out|logout|security')]
        if not topic:topic=next((name for name,pattern in mapping if re.search(pattern,query)),None)
        if topic:return RouteDecision(intent='support',scheme_id=scheme,topic=topic,procedure=query,reason='supported_topic_scope')
        if self.gateway.enabled:
            route=self.gateway.structured('route',{'question':text,'selected_scheme':scheme,'schemes':[{'id':id,'name':i['name']} for id,i in identities.items()],
                'topics':sorted({t for e in evidence for t in e.topic_tags})},RouteDecision,budget)
            if route.scheme_id and route.scheme_id not in identities:raise DomainError('INVALID_IDENTITY','The proposed scheme is not verified.')
            if route.intent=='fund_facts' and (not route.scheme_id or not route.fields):raise DomainError('INVALID_SCOPE','The proposed factual scope is incomplete.')
            if route.topic and route.topic not in {t for e in evidence for t in e.topic_tags}:return RouteDecision(intent='unsupported',reason='unsupported_topic')
            return route.model_copy(update={'reason':'validated_model_route'})
        return RouteDecision(intent='unsupported',reason='no_supported_scope')


class RagService:
    def __init__(self,tools: EvidenceTools,gateway: ModelGateway,budget: Budget):self.tools,self.gateway,self.budget=tools,gateway,budget

    @staticmethod
    def sufficient(question,evidence,title):
        query=re.sub(r'\bsetup\b','set up',normal(question));body=normal(title+' '+evidence.text)
        if len(evidence.text)>1800:return False
        if re.search(r'how long|duration|how soon',query) and not re.search(r'\d+.*(?:days?|minutes?|hours?|weeks?)',body):return False
        if re.search(r'\bwhen\b',query) and not re.search(r'due date|\d+.*(?:days?|minutes?|hours?)',body):return False
        if normal(title)==query:return True
        question_words=set(search_tokens(query));body_words=set(search_tokens(body))
        if evidence.role == 'scheme_terms':
            if re.search(r'\bswitch(?:es|ed|ing)?\b',query) and not re.search(r'\bswitch(?:es|ed|ing)?\b',body):return False
            if 'additional' in question_words and 'additional' not in body_words:return False
        for action in ('fee','cancel','change','maintenance','reverify','thumb','logout','upi','penalty'):
            if action in question_words and action not in body_words:return False
        procedure='cancel' in question_words or bool(re.search(r'\bhow (?:can i |do i |to )?(?:set up|setup|create|start)\b',query))
        if re.search(r'\bhow\b',query) and procedure and 'fee' not in question_words and not re.search(r'\bclick|select|navigate|open|go to|enter|confirm\b',body):return False
        actions=[(r'cancel|stop|terminate',r'cancel|stop|terminate'),(r'change|modify|update',r'change|modify|update'),
                 (r'set up|setup|create|start',r'set up|setting up|setup|create|start'),(r'fee|charge|cost',r'fee|charge|cost|free'),
                 (r'limit|maximum',r'limit|maximum'),(r'holiday|weekend',r'holiday|weekend'),(r'pending|failed',r'pending|failed')]
        for ask,required in actions:
            if re.search(ask,' '.join(search_tokens(query))) and not re.search(required,' '.join(search_tokens(body))):return False
        for specificity in ('cancel','date','amount','limit','holiday','refund','penalty','weekly','bank','statement'):
            if specificity in question_words and specificity not in body_words:return False
        numbers=set(re.findall(r'\b\d+\b',query))
        if numbers-set(re.findall(r'\b\d+\b',body)):return False
        requested_periods=set(re.findall(r'\b(\d+)\s+(?:working |business )?(days?|months?|years?)\b',query))
        if requested_periods-set(re.findall(r'\b(\d+)\s+(?:working |business )?(days?|months?|years?)\b',body)):return False
        terms=question_words-{'what','is','the','a','an','how','can','i','do','does','on','in','for','of','to','and','please','explain','summarize','briefly','it','work','works','payment','setup',
                             'my','your','am','being','be','will','where','which','why','at','from','with','me','asked','again','much','this','that','keeps','keep','try','very','often','get','getting','mutual','fund','units','initial','account','possible'}
        return bool(terms) and len(terms&body_words)/len(terms)>=.65

    def select(self,request: RagRequest) -> Selection:
        route=request.route
        if route.reason == 'fund_concept_scope':
            request=request.model_copy(update={'text':route.procedure})
        generated = bool(re.search(r'\b(summarize|briefly)\b', request.text, re.I))
        scope = support_scope(request.text) if route.intent == 'support' else None
        if scope and route.topic == scope.topic:
            request = request.model_copy(update={'text': scope.question})
        if route.intent!='fund_facts' and route.intent!='support':
            return Selection(outcome='clarification' if route.intent=='clarification' else 'policy_limited' if route.intent=='policy_limited' else 'evidence_gap',reason=route.reason)
        traces=[];key=canonical_key(request.text,route.scheme_id,route.fields)
        reuse=self.tools.get_approved_explainer(ExplainerRequest(canonical_key=key,corpus_version=request.corpus_version,policy_version=POLICY));traces.append(reuse.trace)
        if reuse.evidence:return Selection(outcome='supported',evidence_ids=[e.id for e in reuse.evidence],traces=traces,family='approved-reuse-v1',reason='current_approved_excerpt')
        if route.intent=='fund_facts':
            result=self.tools.lookup_fund_facts(FactRequest(scheme_id=route.scheme_id,fields=route.fields,corpus_version=request.corpus_version));traces.append(result.trace)
            # Exact reviewed terms preserve units, multiples and all conditions.
            # They never substitute for another requested field or an unknown date.
            missing=[field for field in route.fields if field not in {e.field for e in result.evidence}]
            if missing:
                items,*_=self.tools.view(request.corpus_version)
                _,identities,_,titles=self.tools.view(request.corpus_version)
                for field in missing:
                    if not any(e.role=='scheme_terms' and route.scheme_id in e.scheme_ids and field in e.topic_tags for e in items):continue
                    terms=self.tools.search_official_passages(PassageRequest(topic=field,query=request.text,
                        scheme_id=route.scheme_id,corpus_version=request.corpus_version,role='scheme_terms'))
                    traces.append(terms.trace)
                    complete=[e for e in terms.evidence if isinstance(e.conditions,dict) and e.conditions.get('complete_excerpt')
                              and self.sufficient(request.text,e,titles.get(e.id,'')+' '+identities[route.scheme_id]['name']+' '+field.replace('_',' ')+(' amount' if field.startswith('minimum_') else ''))]
                    if complete:
                        unresolved=[f for f in route.fields if f not in complete[0].topic_tags]
                        family='generated-v1' if generated or len(procedure_excerpt(complete[0].text))>700 else 'excerpt-v2'
                        return Selection(outcome='partial' if unresolved else 'supported',traces=traces,evidence_ids=[complete[0].id],
                            family=family,unresolved_scopes=unresolved,reason='complete_reviewed_scheme_terms')
                    if any(isinstance(e.conditions,dict) and e.conditions.get('complete_excerpt') for e in terms.evidence):
                        return Selection(outcome='evidence_gap',traces=traces,unresolved_scopes=route.fields,reason='requested_condition_not_admitted')
            if 'exit_load' in route.fields and (not result.evidence or re.search(r'\b(day|days|amount|calculate)\b',normal(request.text)) or len(route.fields)>1):
                items,*_=self.tools.view(request.corpus_version)
                topics=sorted({tag for e in items if e.role=='scheme_terms' and route.scheme_id in e.scheme_ids for tag in e.topic_tags if 'exit' in tag.lower() or 'charge' in tag.lower()})
                terms=self.tools.search_official_passages(PassageRequest(topic=topics[0] if topics else 'exit_load',query=request.text,
                    scheme_id=route.scheme_id,corpus_version=request.corpus_version,role='scheme_terms'))
                traces.append(terms.trace)
                # Every other requested field must be answered or reported; a conditional-term passage never replaces them silently.
                others=[field for field in route.fields if field!='exit_load']
                if terms.evidence:
                    return Selection(outcome='partial' if others else 'supported',traces=traces,evidence_ids=[terms.evidence[0].id],family='generated-v1',
                        unresolved_scopes=others,reason='conditional_scheme_terms_selected')
                typed=[e for e in result.evidence if e.field in others]
                if typed:
                    url=typed[0].source.url;included=[e for e in typed if e.source.url==url]
                    return Selection(outcome='partial',traces=traces,evidence_ids=[e.id for e in included],family='typed-v2',
                        unresolved_scopes=[field for field in route.fields if field not in {e.field for e in included}],reason='conditional_term_needs_complete_evidence')
                return Selection(outcome='evidence_gap',traces=traces,unresolved_scopes=route.fields,reason='conditional_term_needs_complete_evidence')
            evidence=result.evidence
            if not evidence:return Selection(outcome='evidence_gap',traces=traces,unresolved_scopes=route.fields,reason='missing_requested_fields')
            url=evidence[0].source.url
            included=[e for e in evidence if e.source.url==url]
            unresolved=[field for field in route.fields if field not in {e.field for e in included}]
            return Selection(outcome='partial' if unresolved else 'supported',traces=traces,evidence_ids=[e.id for e in included],family='typed-v2',unresolved_scopes=unresolved,reason='typed_evidence_selected')
        role = 'scheme_terms' if route.topic=='instant_access' and route.scheme_id else 'education' if route.topic == 'MF expenses' else 'support'
        plan=EvidencePlan(tool='search_official_passages',topic=route.topic,query=request.text,role=role)
        if self.gateway.enabled and generated:
            proposed=self.gateway.structured('plan',{'question':request.text,'topic':route.topic,'allowed_tools':['search_official_passages'],'role':role},EvidencePlan,self.budget)
            if proposed.tool!=plan.tool or proposed.topic!=route.topic or proposed.role!=role:raise DomainError('INVALID_SCOPE','The proposed evidence plan changed the verified scope.')
            plan=proposed
        seen=set();_,_,_,titles=self.tools.view(request.corpus_version)
        for attempt in range(2):
            fingerprint=digest(plan.model_dump(exclude={'reason'}))
            if fingerprint in seen:break
            seen.add(fingerprint)
            result=self.tools.search_official_passages(PassageRequest(topic=plan.topic,query=plan.query or request.text,scheme_id=route.scheme_id,
                corpus_version=request.corpus_version,role=plan.role,limit=2 if attempt==0 else 1));traces.append(result.trace)
            eligible=[e for e in result.evidence if self.sufficient(request.text,e,titles.get(e.id,''))]
            if eligible:
                family='generated-v1' if generated or len(procedure_excerpt(eligible[0].text))>700 else 'excerpt-v2'
                return Selection(outcome='supported',evidence_ids=[eligible[0].id],traces=traces,family=family,reason='complete_applicable_passage')
            # A materially different deterministic query seeks the missing action, within the same scope.
            replacements={'setup':'setting up','create':'setting up','stop':'cancel terminate','modify':'change update','charges':'fees cost'}
            alternate=' '.join(replacements.get(term,term) for term in normal(request.text).split())
            if alternate==normal(plan.query or request.text):break
            plan=EvidencePlan(tool=plan.tool,topic=route.topic,query=alternate,role=plan.role,reason='missing_condition')
        return Selection(outcome='evidence_gap',traces=traces,reason='no_complete_applicable_passage',unresolved_scopes=[route.topic or 'procedure'])

    def explainer_context(self, request: RagRequest, primary):
        """Read a second applicable source through the same bounded official tools."""
        route = request.route
        items, *_ = self.tools.view(request.corpus_version)
        if route.intent == 'fund_facts':
            patterns = {'ber': r'\bBER\b|base expense', 'ter': r'\bTER\b|total expense', 'nav': r'\bNAV\b|net asset value'}
            relevant = [e for e in items if e.role in {'education', 'scheme_terms'} and
                        (not e.scheme_ids or route.scheme_id in e.scheme_ids) and
                        any(re.search(patterns.get(field, r'(?!)'), e.text, re.I) for field in route.fields)]
            query = ' '.join({'ber':'base expense ratio BER','ter':'total expense ratio TER','nav':'net asset value NAV'}.get(f, f.replace('_',' ')) for f in route.fields)
        else:
            relevant = [e for e in items if e.role in {'support','education'} and route.topic in e.topic_tags]
            query = request.text
        scopes = sorted({(e.role, topic) for e in relevant for topic in e.topic_tags})
        selected = []
        for role, topic in scopes[:4]:
            result = self.tools.search_official_passages(PassageRequest(topic=topic, query=query[:500],
                     scheme_id=route.scheme_id if role == 'scheme_terms' else None, corpus_version=request.corpus_version, role=role))
            primary.traces.append(result.trace)
            selected.extend(e for e in result.evidence if e.id in {r.id for r in relevant} and e.id not in {p.id for p in primary.evidence})
            if any(e.source.url.split('#')[0] not in {p.source.url.split('#')[0] for p in primary.evidence} for e in selected): break
        return list({e.id:e for e in selected}.values())

    def _evidence(self,request,selection):
        if selection.family=='approved-reuse-v1':
            # Resolve the activated excerpt without issuing another logical evidence-tool attempt.
            key=canonical_key(request.text,request.route.scheme_id,request.route.fields)
            with self.tools.store.connection() as db:
                row=db.execute("SELECT * FROM approved_explainers WHERE canonical_key=? AND status='active' ORDER BY version DESC LIMIT 1",(key,)).fetchone()
                if not row:return []
                data=json.loads(row['data']);approval=json.loads(row['approval'])
                if digest(data)!=row['hash'] or approval.get('artifact_hash')!=row['hash'] or approval.get('version')!=row['version'] or approval.get('excerpt_hash')!=digest(data.get('excerpt','')) or approval.get('decision')!='approve' or data.get('policy_version')!=POLICY:
                    return []
                base='excerpt:'+row['id']+':'+row['hash']
                from .domain import Source
                from .rag_models import Evidence
                sources=[Source.model_validate(s) for s in data['sources']]
                if not all(self.tools.corpus.current_source(s,db) for s in sources):return []
                refs=[s for s in sources if s.id in data['excerpt_source_ids']]
                resolved=[Evidence(id=base if index==0 else base+':'+source.id,role='approved_excerpt',source=source,text=data['excerpt'],excerpt_id=row['id']) for index,source in enumerate(refs)]
                return resolved if [e.id for e in resolved]==selection.evidence_ids else []
        return self.tools.resolve(selection.evidence_ids,request.corpus_version)

    @staticmethod
    def validate_candidate(candidate,evidence):
        by_id={e.id:e for e in evidence}
        if len({c.id for c in candidate.claims})!=len(candidate.claims):raise DomainError('INVALID_CLAIMS','Claim IDs must be unique.')
        for claim in candidate.claims:
            if sensitive(claim.id):raise DomainError('PRIVACY_BLOCKED','The candidate identifiers failed privacy checks.')
            if any(id not in by_id for id in claim.evidence_ids):raise DomainError('GROUNDING_BLOCKED','The candidate used an unknown evidence reference.')
            validate_evidence_reply(claim.text,[by_id[id].source for id in claim.evidence_ids])
        text=' '.join(c.text for c in candidate.claims)
        validate_evidence_reply(text,[e.source for e in evidence])
        return text

    def compose(self,request: RagRequest,selection: Selection) -> RagResult:
        common=dict(outcome=selection.outcome,traces=selection.traces,unresolved_scopes=selection.unresolved_scopes,reason=selection.reason,family=selection.family)
        if selection.outcome not in {'supported','partial'}:return RagResult(**common)
        evidence=self._evidence(request,selection)
        if len(evidence)!=len(selection.evidence_ids):return RagResult(outcome='stale_source',traces=selection.traces,reason='selected_evidence_changed')
        claims=[]
        if selection.family=='typed-v2':
            for e in evidence:
                identity=self.tools.view(request.corpus_version)[1][e.scheme_id]['name'];value=e.value
                if e.field=='nav':text=f'The reviewed NAV for {identity} is INR {value} as of {e.source.date}.'
                elif e.field in {'ber','ter'}:text=f'The disclosed {"base" if e.field=="ber" else "total"} expense ratio ({e.field.upper()}) is {value}%.'
                elif e.field in {'minimum_sip','minimum_lumpsum','minimum_application'}:text=f'The reviewed {e.field.replace("_"," ")} is INR {value}.'
                else:text=value.rstrip('.')+'.'
                claims.append(Claim(id='claim'+str(len(claims)+1),text=text,evidence_ids=[e.id]))
            candidate=Candidate(attempt_id=str(uuid.uuid4()),claims=claims);self.validate_candidate(candidate,evidence)
            return RagResult(**common,evidence=evidence,candidate=candidate,verifier='typed_renderer')
        if selection.family in {'excerpt-v2','approved-reuse-v1'}:
            candidate=Candidate(attempt_id=str(uuid.uuid4()),claims=[Claim(id='excerpt',text=procedure_excerpt(evidence[0].text),evidence_ids=[e.id for e in evidence])])
            self.validate_candidate(candidate,evidence)
            dependencies=[]
            if selection.family=='approved-reuse-v1':
                with self.tools.store.connection() as db:
                    row=db.execute('SELECT data FROM approved_explainers WHERE id=?',(evidence[0].excerpt_id,)).fetchone()
                    from .domain import Source
                    dependencies=[Source.model_validate(s) for s in json.loads(row['data'])['sources']]
            return RagResult(**common,evidence=evidence,dependencies=dependencies,candidate=candidate,verifier='approved_excerpt' if selection.family=='approved-reuse-v1' else 'complete_excerpt')
        if not self.gateway.enabled:return RagResult(outcome='service_failure',evidence=evidence,traces=selection.traces,family=selection.family,reason='provider_disabled')
        payload={'question':request.text,'evidence':[{'id':e.id,'text':e.text,'date':e.source.date,'date_basis':e.source.date_basis,
                 'scope':request.route.scheme_id if request.route.scheme_id in e.scheme_ids else e.scheme_id} for e in evidence],
                 'instruction':'Return at most three claims, each one plain-text sentence; the entire reply must be at most three sentences and 700 characters. Preserve every applicable condition, numeric unit and source scope; keep numeric tokens and decimal precision exactly as printed. Do not restate scheme names in claims; the saved question provides the verified scheme context. Use the supplied source date rather than claiming current freshness. Do not give calculation instructions; describe any sourced holding-day basis without an imperative.'}
        seen=set();candidate=None;review=None
        for attempt in range(2):
            if self.budget.used()['calls']+2>self.budget.limits.model_calls:raise DomainError('BUDGET_EXHAUSTED','Generation must preserve allowance for independent review.')
            payload['attempt_id']=str(uuid.uuid4())
            candidate=self.gateway.structured('generate' if attempt==0 else 'repair',payload,Candidate,self.budget)
            if candidate.attempt_id!=payload['attempt_id']:raise DomainError('REVIEW_MISMATCH','The candidate did not match this generation attempt.')
            fingerprint=digest([c.model_dump() for c in candidate.claims])
            if fingerprint in seen:raise DomainError('REPEATED_CANDIDATE','The repair repeated an unchanged candidate.')
            seen.add(fingerprint)
            try:
                self.validate_candidate(candidate,evidence)
            except DomainError as error:
                if attempt == 0 and error.code in {'GROUNDING_BLOCKED','SHAPE_BLOCKED'}:
                    self.budget.repair()
                    payload['issues']=['Use only exact supplied evidence IDs, numbers, units and conditions. Omit scheme names and internal IDs. At most three plain sentences.']
                    # Invalid candidate text must not enter prompts, logs or checkpoints.
                    continue
                raise
            review=self.gateway.structured('review',{'question':request.text,'candidate':candidate.model_dump(),'evidence':payload['evidence'],'instruction':'Copy candidate.attempt_id exactly. Assess every supplied claim ID once; preserve each exact ID in the supported or unsupported list. Check all claims and omitted conditions against the supplied evidence only.'},ReviewFindings,self.budget)
            claim_ids={c.id for c in candidate.claims}
            if review.attempt_id!=candidate.attempt_id or set(review.supported_claim_ids)|set(review.unsupported_claim_ids)!=claim_ids or set(review.supported_claim_ids)&set(review.unsupported_claim_ids):
                raise DomainError('REVIEW_MISMATCH','Independent findings must match every current claim and attempt.')
            if not review.issues and not review.unsupported_claim_ids:return RagResult(**common,evidence=evidence,candidate=candidate,verifier='ai_review',review=review)
            if attempt==0:
                self.budget.repair();payload['candidate']=candidate.model_dump();payload['issues']=review.issues
        return RagResult(outcome='needs_review',evidence=evidence,traces=selection.traces,family=selection.family,reason='semantic_review_failed',review=review)

    def agentic_rag(self,request: RagRequest) -> RagResult:
        return self.compose(request,self.select(request))
