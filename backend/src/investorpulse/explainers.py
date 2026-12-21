"""Official RAG candidates and a separate exact-version human activation gate."""
import json
from urllib.parse import urlsplit
from .domain import ActivateExplainer, DomainError, Explainer, PublicExplainer, Source, now
from .evidence import EvidenceTools
from .privacy import procedure_excerpt, validate_evidence_reply
from .rag import Orchestrator, POLICY, RagService, canonical_key
from .rag_models import RagRequest, PassageRequest
from .store import digest
from .support_scopes import SCOPES


def canonical_url(url):
    parts = urlsplit(url)
    return parts._replace(fragment="").geturl().rstrip("/")


class Explainers:
    def __init__(self, corpus, gateway):
        self.corpus, self.store, self.gateway = corpus, corpus.store, gateway

    def propose(self, run_id, signal, version, budget):
        tools = EvidenceTools(self.corpus, budget)
        route = Orchestrator(tools, self.gateway).route(signal['text'], signal.get('fund_id'), version, budget)
        if route.intent not in {'fund_facts', 'support'} or canonical_key(signal['text'], route.scheme_id, route.fields) != signal['key']:
            raise DomainError('SIGNAL_SCOPE', 'The verified recurrence no longer matches this scope.')
        scope = SCOPES.get(signal['key'])
        query = scope.question if scope else signal['text']
        request = RagRequest(question_id=run_id, input_revision=1, text=query, corpus_version=version, route=route)
        rag = RagService(tools, self.gateway, budget)
        result = rag.agentic_rag(request)
        if result.outcome != 'supported' or not result.candidate:
            raise DomainError('EXPLAINER_EVIDENCE_GAP', 'The official RAG branch cannot support the complete recurring question.')
        # Full explainers need a second independently cited, applicable official source.
        evidence = result.evidence
        evidence = evidence + rag.explainer_context(request, result)
        sources = list({e.source.id: e.source for e in evidence}.values())
        if len({canonical_url(s.url) for s in sources}) < 2:
            raise DomainError('EXPLAINER_TWO_SOURCES', 'Two distinct applicable official URLs are required; retain the evidence gap.')
        excerpt = ' '.join(c.text for c in result.candidate.claims)
        excerpt_sources = list({e.source.id: e.source for e in result.evidence}.values())
        excerpt = validate_evidence_reply(excerpt, excerpt_sources)
        bullets, claim_map = [], []
        for claim in result.candidate.claims:
            bullets.append(claim.text)
            claim_map.append({'text': claim.text, 'source_ids': [e.source.id for e in result.evidence if e.id in claim.evidence_ids]})
        for e in evidence:
            if e.id in {x.id for x in result.evidence}: continue
            text = validate_evidence_reply(procedure_excerpt(('General context: ' if route.intent == 'fund_facts' and e.role == 'education' else '') + e.text), [e.source])
            bullets.append(text)
            claim_map.append({'text': text, 'source_ids': [e.source.id]})
        if len(bullets) > 6:
            raise DomainError('EXPLAINER_SHAPE', 'Use at most six supported bullets.')
        data = dict(canonical_key=signal['key'], title=signal['title'], bullets=bullets,
                    sources=[s.model_dump() for s in sources], excerpt=excerpt,
                    excerpt_source_ids=[s.id for s in excerpt_sources], policy_version=POLICY,
                    claim_map=claim_map, triggering_run=run_id)
        identity = digest(data)
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            existing = db.execute('SELECT data FROM explainer_candidates WHERE id=?', (identity,)).fetchone()
            if existing: return Explainer.model_validate_json(existing['data'])
            version_number = db.execute("SELECT COALESCE(MAX(json_extract(data,'$.version')),0)+1 FROM explainer_candidates WHERE json_extract(data,'$.canonical_key')=?", (signal['key'],)).fetchone()[0]
            candidate = Explainer(id=identity, version=version_number, artifact_hash='', **data)
            candidate.artifact_hash = digest(package(candidate))
            db.execute('INSERT INTO explainer_candidates VALUES(?,?)', (identity, candidate.model_dump_json()))
            self.store.event(db, 'explainer_proposed', identity, {'run_id': run_id, 'artifact_hash': candidate.artifact_hash, 'verifier': result.verifier,
                              'tool_attempts': [t.attempt_id for t in result.traces]})
        return candidate

    def get(self, id):
        with self.store.connection() as db:
            row = db.execute('SELECT data FROM explainer_candidates WHERE id=?', (id,)).fetchone()
        if not row: raise DomainError('NOT_FOUND', 'Explainer not found.', 404)
        return Explainer.model_validate_json(row['data'])

    def candidates(self):
        with self.store.connection() as db:
            return [Explainer.model_validate_json(r[0]) for r in db.execute('SELECT data FROM explainer_candidates ORDER BY rowid DESC LIMIT 100')]

    def activate(self, id, request: ActivateExplainer):
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT data FROM explainer_candidates WHERE id=?', (id,)).fetchone()
            if not row: raise DomainError('NOT_FOUND', 'Explainer not found.', 404)
            candidate = Explainer.model_validate_json(row['data'])
            data = package(candidate)
            if candidate.version != request.version or candidate.artifact_hash != request.artifact_hash or digest(data) != request.artifact_hash:
                raise DomainError('VERSION_CONFLICT', 'Review the current exact activation package.', 409)
            if not request.sources_reviewed or not request.excerpt_reviewed:
                raise DomainError('REVIEW_REQUIRED', 'Review official claims/dependencies and the exact reusable excerpt separately.')
            if not 1 <= len(candidate.bullets) <= 6 or len({canonical_url(s.url) for s in candidate.sources}) < 2:
                raise DomainError('EXPLAINER_SHAPE', 'Check the six-bullet and two-source contract.')
            if not all(self.corpus.current_source(s, db) for s in candidate.sources):
                raise DomainError('SOURCE_RETIRED', 'Supporting official evidence changed.', 409)
            refs = {s.id: s for s in candidate.sources}
            for claim in candidate.claim_map:
                if not claim['source_ids'] or any(id not in refs for id in claim['source_ids']):
                    raise DomainError('GROUNDING_BLOCKED', 'Every claim needs its exact source dependency.')
                validate_evidence_reply(claim['text'], [refs[id] for id in claim['source_ids']])
            if candidate.bullets != [c['text'] for c in candidate.claim_map]:
                raise DomainError('GROUNDING_BLOCKED', 'The claims do not match the reviewed bullets.')
            validate_evidence_reply(candidate.excerpt, [refs[id] for id in candidate.excerpt_source_ids])
            newer = db.execute('SELECT MAX(version) FROM approved_explainers WHERE canonical_key=?', (candidate.canonical_key,)).fetchone()[0]
            if newer and newer > candidate.version:
                raise DomainError('VERSION_CONFLICT', 'A newer explainer has already been activated.', 409)
            approval = dict(decision='approve', version=candidate.version, artifact_hash=request.artifact_hash,
                            excerpt_hash=digest(candidate.excerpt), reviewer='shared', created_at=now())
            db.execute("UPDATE approved_explainers SET status='retired' WHERE canonical_key=? AND id<>? AND status='active'", (candidate.canonical_key, id))
            db.execute('INSERT INTO approved_explainers VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET status=excluded.status',
                       (id, candidate.canonical_key, candidate.version, request.artifact_hash, json.dumps(data), 'active', json.dumps(approval)))
            candidate.status = 'active'
            db.execute('UPDATE explainer_candidates SET data=? WHERE id=?', (candidate.model_dump_json(), id))
            self.store.event(db, 'explainer_activated', id, approval)
        return candidate

    def public(self):
        results = []
        with self.store.connection() as db:
            for row in db.execute("SELECT * FROM approved_explainers WHERE status='active' ORDER BY version DESC LIMIT 100").fetchall():
                data = json.loads(row['data']); approval = json.loads(row['approval'])
                sources = [Source.model_validate(s) for s in data['sources']]
                if digest(data) != row['hash'] or approval.get('artifact_hash') != row['hash'] or not all(self.corpus.current_source(s, db) for s in sources):
                    db.execute("UPDATE approved_explainers SET status='stale' WHERE id=?", (row['id'],)); continue
                results.append(PublicExplainer(id=row['id'], version=row['version'], title=data['title'], bullets=data['bullets'], sources=sources))
        return results


def package(candidate):
    return candidate.model_dump(exclude={'id', 'artifact_hash', 'status'})
