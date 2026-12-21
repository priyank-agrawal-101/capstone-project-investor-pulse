"""Exact reviewed artifact effects, independent approvals and durable uncertainty."""
from contextlib import closing
from typing import Literal
import hashlib
from pydantic import Field
import json
import re
import time
from .domain import Contract, DomainError, now
from .store import digest
from .weekly import projection_hash
from .workspace import CONFIRMATIONS, DEFINITIVE

RENDERER='reviewed-effect-text-v1'


class PrepareEffect(Contract):
    kind: Literal['docs_append','gmail_draft']
    artifact_kind: Literal['pulse','explainer']
    artifact_id: str
    artifact_version: int = Field(ge=1)
    separator: Literal['none','newline','blank_line'] = 'blank_line'


class EffectDecision(Contract):
    version: int = Field(ge=1)
    payload_hash: str
    decision: Literal['approve','reject']
    exact_preview_reviewed: bool = False


class Effect(Contract):
    id: str
    kind: Literal['docs_append','gmail_draft']
    version: int = 1
    state: Literal['prepared','approved','rejected','dispatching','confirmed','failed','unknown','reconciliation_required'] = 'prepared'
    artifact: dict
    renderer: str = RENDERER
    payload: dict
    payload_hash: str
    operation_key: str
    preview: dict = Field(default_factory=dict)
    approval: dict | None = None
    outcome: dict | None = None
    created_at: str = Field(default_factory=now)


def recipients(values):
    normalized=[]
    for address in values:
        if len(address)>254 or not re.fullmatch(r'[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,63}',address):raise DomainError('EFFECT_TARGET','Configure bare internal recipient addresses.')
        local,domain=address.rsplit('@',1)
        if len(local)>64 or local.startswith('.') or local.endswith('.') or '..' in local:raise DomainError('EFFECT_TARGET','Recipient address is invalid.')
        normalized.append(local+'@'+domain.lower())
    if not 1<=len(normalized)<=5 or len(set(normalized))!=len(normalized):raise DomainError('EFFECT_TARGET','Configure one to five distinct internal recipients.')
    return normalized


class Effects:
    def __init__(self,store,weekly,explainers,client,config):
        self.store,self.weekly,self.explainers,self.client,self.config=store,weekly,explainers,client,config
        with store.connection() as db:
            db.execute('CREATE TABLE IF NOT EXISTS effects(id TEXT PRIMARY KEY,data TEXT NOT NULL,lease_until REAL NOT NULL DEFAULT 0,fence INTEGER NOT NULL DEFAULT 0)')
    def list(self):
        with self.store.connection() as db:rows=db.execute('SELECT data FROM effects ORDER BY rowid DESC LIMIT 100').fetchall()
        return [Effect.model_validate_json(r[0]) for r in rows]
    def get(self,id,db=None):
        if db is None:
            with self.store.connection() as connection:return self.get(id,connection)
        row=db.execute('SELECT data FROM effects WHERE id=?',(id,)).fetchone()
        if not row:raise DomainError('NOT_FOUND','Action not found.',404)
        return Effect.model_validate_json(row[0])
    def artifact(self,kind,id,version):
        if kind=='pulse':
            value=self.weekly.get(id)
            if value.status!='published' or value.version!=version or projection_hash(value)!=value.payload_hash:raise DomainError('ARTIFACT_NOT_APPROVED','Choose the exact published pulse version.')
            source={'kind':kind,'id':id,'version':version,'hash':value.payload_hash}
            return source,'InvestorPulse Weekly Pulse · '+value.week,'InvestorPulse Weekly Pulse\nWeek beginning '+value.week+'\n\n'+value.body
        value=self.explainers.get(id)
        if value.status!='active' or value.version!=version or not any(x.id==id for x in self.explainers.public()):raise DomainError('ARTIFACT_NOT_APPROVED','Choose a current exact activated explainer.')
        source={'kind':kind,'id':id,'version':version,'hash':value.artifact_hash}
        text=value.title+'\n\n'+'\n'.join('• '+line for line in value.bullets)+'\n\nOfficial sources:\n'+'\n'.join(dict.fromkeys(s.url for s in value.sources))
        return source,'InvestorPulse · '+value.title,text
    def prepare(self,request):
        source,title,text=self.artifact(request.artifact_kind,request.artifact_id,request.artifact_version)
        if request.kind=='docs_append':
            if not re.fullmatch(r'[A-Za-z0-9_-]{1,200}',self.config.document_id):raise DomainError('EFFECT_TARGET','Configure the existing Google Doc ID before preparing this action.')
            base={'document_id':self.config.document_id,'text':text,'separator':request.separator}
            if self.config.tab_id:base['tab_id']=self.config.tab_id
        else:
            base={'to':recipients(self.config.recipients),'subject':title,'body':text+'\n\nDraft only; no email has been sent.'}
            if self.config.document_id:base['body']+='\nReference only: https://docs.google.com/document/d/'+self.config.document_id+'/edit'
        key='ip-'+request.kind+'-'+digest({'source':source,'renderer':RENDERER,'payload':base})
        if request.kind=='docs_append':base['text']='[InvestorPulse action '+key+']\n'+text
        payload={**base,'idempotency_key':key};hash=digest(payload);id=digest({'kind':request.kind,'source':source,'payload':payload,'renderer':RENDERER})
        with self.store.connection() as db:
            if db.execute('SELECT 1 FROM effects WHERE id=?',(id,)).fetchone():return self.get(id,db)
            # An uncertain attempt cannot be evaded by changing text or operation key.
            for row in db.execute('SELECT data FROM effects'):
                other=Effect.model_validate_json(row[0])
                same_target=other.payload.get('document_id')==payload.get('document_id') if request.kind=='docs_append' else other.payload.get('to')==payload.get('to')
                if other.kind==request.kind and same_target and other.state in {'dispatching','unknown','reconciliation_required'}:raise DomainError('RECONCILIATION_REQUIRED','Resolve the earlier uncertain action for this target before preparing another.')
        tool=self.tool(request.kind);args={**payload,'dry_run':True,CONFIRMATIONS[tool]:False}
        preview=self.client.call(tool,args)
        if preview.get('status')!='dry_run' or preview.get('target_access_checked') is not False:raise DomainError('PREVIEW_NOT_CONFIRMED','Workspace did not confirm a no-effect preview.')
        if request.kind=='docs_append':
            inserted={'none':'','newline':'\n','blank_line':'\n\n'}[payload['separator']]+payload['text']
            if preview.get('document_id')!=payload['document_id'] or preview.get('preview')!=inserted or preview.get('characters_added')!=len(inserted):raise DomainError('PREVIEW_MISMATCH','Document preview differs from the exact inserted text.')
        elif not isinstance(preview.get('preview'),dict) or any(preview['preview'].get(k)!=payload[k] for k in ('to','subject','body')) or preview['preview'].get('cc')!=[] or preview['preview'].get('bcc')!=[]:raise DomainError('PREVIEW_MISMATCH','Draft preview differs from the exact normalized recipients or body.')
        effect=Effect(id=id,kind=request.kind,artifact=source,payload=payload,payload_hash=hash,operation_key=key,preview={'status':'dry_run','no_effect':True,'tool':tool,'policy_codes':[row.get('code','POLICY_DIAGNOSTIC') for row in preview.get('policy_diagnostics',[]) if isinstance(row,dict)]})
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE');db.execute('INSERT OR IGNORE INTO effects(id,data) VALUES(?,?)',(id,effect.model_dump_json()));self.store.event(db,'effect_prepared',id,{'kind':effect.kind,'hash':hash,'artifact':source})
            return self.get(id,db)
    @staticmethod
    def tool(kind):return 'google_docs_append_text' if kind=='docs_append' else 'gmail_create_draft'
    def unchanged(self,effect):
        source,_,_=self.artifact(effect.artifact['kind'],effect.artifact['id'],effect.artifact['version'])
        if source!=effect.artifact or effect.renderer!=RENDERER or digest(effect.payload)!=effect.payload_hash or effect.operation_key!=effect.payload.get('idempotency_key') or effect.id!=digest({'kind':effect.kind,'source':source,'payload':effect.payload,'renderer':RENDERER}):raise DomainError('VERSION_CONFLICT','Action content or source changed.',409)
        if effect.kind=='docs_append':
            if effect.payload['document_id']!=self.config.document_id or effect.payload.get('tab_id','')!=self.config.tab_id:raise DomainError('EFFECT_TARGET_CHANGED','Configured document changed.')
        elif effect.payload['to']!=recipients(self.config.recipients):raise DomainError('EFFECT_TARGET_CHANGED','Configured recipients changed.')
    def decide(self,id,request):
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE');effect=self.get(id,db)
            if effect.version!=request.version or effect.payload_hash!=request.payload_hash or digest(effect.payload)!=effect.payload_hash:raise DomainError('VERSION_CONFLICT','Inspect the current exact action.',409)
            if effect.state in {'dispatching','confirmed','unknown','reconciliation_required','failed'}:raise DomainError('EFFECT_FENCED','This action cannot be approved or retried again.')
            if effect.state=={'approve':'approved','reject':'rejected'}[request.decision]:return effect
            if request.decision=='approve':
                if not request.exact_preview_reviewed:raise DomainError('REVIEW_REQUIRED','Review this action’s exact destination, inserted text and source version.')
                self.unchanged(effect);effect.approval={'version':effect.version,'payload_hash':effect.payload_hash,'at':now()};effect.state='approved'
            else:effect.state='rejected';effect.approval=None
            db.execute('UPDATE effects SET data=? WHERE id=?',(effect.model_dump_json(),id));self.store.event(db,'effect_'+effect.state,id,{'version':effect.version,'hash':effect.payload_hash})
        return effect
    def dispatch(self,id):
        candidate=self.get(id)
        if candidate.state=='approved':
            if not self.config.live_enabled:raise DomainError('EFFECTS_DISABLED','Live effects are disabled; previews remain available.')
            authorization=self.client.discover().get('authorization',{})
            capability='docs_append_enabled' if candidate.kind=='docs_append' else 'gmail_draft_enabled'
            scope='https://www.googleapis.com/auth/'+('documents' if candidate.kind=='docs_append' else 'gmail.compose')
            if authorization.get('connected') is not True or authorization.get('dry_run') is not False or authorization.get(capability) is not True or scope not in authorization.get('granted_scopes',[]):raise DomainError('EFFECT_CAPABILITY','Google authorization, scope or the server live gate is not ready.')
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE');effect=self.get(id,db)
            if effect.state=='confirmed':return effect
            if effect.state=='dispatching':
                if db.execute('SELECT lease_until FROM effects WHERE id=?',(id,)).fetchone()[0]<=time.time():
                    effect.state='unknown';effect.outcome={'code':'EXPIRED_DISPATCH_LEASE'};db.execute('UPDATE effects SET data=? WHERE id=?',(effect.model_dump_json(),id))
                    return effect
                raise DomainError('EFFECT_BUSY','Dispatch is already claimed.')
            if effect.state!='approved' or not effect.approval or effect.approval['payload_hash']!=effect.payload_hash or effect.approval['version']!=effect.version:raise DomainError('ACTION_APPROVAL_REQUIRED','This exact action has no dispatch approval.')
            if not self.config.live_enabled:raise DomainError('EFFECTS_DISABLED','Live effects are disabled; previews remain available.')
            self.unchanged(effect)
            for row in db.execute('SELECT data FROM effects WHERE id!=?',(id,)):
                other=Effect.model_validate_json(row[0])
                same_target=other.payload.get('document_id')==effect.payload.get('document_id') if effect.kind=='docs_append' else other.payload.get('to')==effect.payload.get('to')
                if other.kind==effect.kind and same_target and other.state in {'dispatching','unknown','reconciliation_required'}:raise DomainError('RECONCILIATION_REQUIRED','An earlier uncertain action for this target cannot be bypassed.')
            fence=db.execute('SELECT fence FROM effects WHERE id=?',(id,)).fetchone()[0]+1
            effect.state='dispatching';db.execute('UPDATE effects SET data=?,lease_until=?,fence=? WHERE id=?',(effect.model_dump_json(),time.time()+90,fence,id));self.store.event(db,'effect_dispatch_intent',id,{'hash':effect.payload_hash,'operation_key':effect.operation_key})
        try:
            tool=self.tool(effect.kind);result=self.client.call(tool,{**effect.payload,'dry_run':False,CONFIRMATIONS[tool]:True})
            outcome=self.confirmed(effect,result);effect.state='confirmed';effect.outcome=outcome
        except DomainError as error:
            effect.state='failed' if error.code in DEFINITIVE else 'unknown';effect.outcome={'code':error.code}
        except Exception:effect.state='unknown';effect.outcome={'code':'OUTCOME_UNKNOWN'}
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            if db.execute('SELECT fence FROM effects WHERE id=?',(id,)).fetchone()[0]!=fence:raise DomainError('EFFECT_FENCED','A later recovery owns this action.')
            db.execute('UPDATE effects SET data=?,lease_until=0 WHERE id=?',(effect.model_dump_json(),id));self.store.event(db,'effect_'+effect.state,id,effect.outcome)
        return effect
    @staticmethod
    def confirmed(effect,result):
        if effect.kind=='docs_append':
            expected=len({'none':'','newline':'\n','blank_line':'\n\n'}[effect.payload['separator']]+effect.payload['text'])
            if result.get('status')!='appended' or result.get('document_id')!=effect.payload['document_id'] or result.get('characters_added')!=expected:raise DomainError('RESULT_MISMATCH','Append confirmation does not match this action.')
            return {'document_id':result['document_id'],'characters':expected,'status':'appended'}
        if result.get('status')!='draft_created' or not isinstance(result.get('draft_id'),str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,200}',result['draft_id']):raise DomainError('RESULT_MISMATCH','Draft creation was not confirmed.')
        return {'draft_id':result['draft_id'],'status':'draft_created','sent':False}
    def reconcile(self,id):
        with self.store.connection() as db:
            effect=self.get(id,db)
            if effect.state=='confirmed':return effect
            if effect.state=='dispatching' and db.execute('SELECT lease_until FROM effects WHERE id=?',(id,)).fetchone()[0]>time.time():raise DomainError('EFFECT_BUSY','An active dispatch must finish first.')
            if effect.state not in {'unknown','reconciliation_required','dispatching'}:raise DomainError('RECONCILIATION_REQUIRED','This action has no uncertain effect to reconcile.')
        try:
            if effect.kind=='gmail_draft':
                result=self.client.call('gmail_get_operation_status',{'tool':'gmail_create_draft','idempotency_key':effect.operation_key})
                # The server hashes its normalized email values, not the application artifact.
                normalized={k:effect.payload[k] for k in ('to','subject','body')} | {'cc':[],'bcc':[]}
                expected=hashlib.sha256(json.dumps(normalized,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
                if result.get('status')!='ok' or result.get('operation_state')!='succeeded' or result.get('payload_hash')!=expected:raise DomainError('RECONCILIATION_INSUFFICIENT','No exact confirmed draft operation found.')
                effect.outcome=self.confirmed(effect,{'status':'draft_created','draft_id':result.get('draft_id')})
            else:
                args={'document_id':effect.payload['document_id']}
                if effect.payload.get('tab_id'):args['tab_id']=effect.payload['tab_id']
                result=self.client.call('google_docs_read_document',args)
                text=result.get('text','')
                inserted={'none':'','newline':'\n','blank_line':'\n\n'}[effect.payload['separator']]+effect.payload['text']
                marker=effect.payload['text'].split('\n',1)[0]
                if result.get('status')!='ok' or result.get('document_id')!=effect.payload['document_id'] or (effect.payload.get('tab_id') and result.get('tab_id')!=effect.payload['tab_id']) or not isinstance(text,str) or text.count(inserted)!=1 or text.count(marker)!=1:raise DomainError('RECONCILIATION_INSUFFICIENT','Bounded read does not establish one exact appended block.')
                effect.outcome={'status':'observed_append','document_id':effect.payload['document_id'],'bounded_readback':True}
            effect.state='confirmed'
        except Exception:effect.state='reconciliation_required';effect.outcome={'code':'RECONCILIATION_INSUFFICIENT'}
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE');current=self.get(id,db)
            if current.state=='confirmed':return current
            db.execute('UPDATE effects SET data=?,lease_until=0,fence=fence+1 WHERE id=?',(effect.model_dump_json(),id));self.store.event(db,'effect_reconciled',id,{'state':effect.state})
        return effect
    def work_once(self):
        with self.store.connection() as db:
            rows=db.execute('SELECT id,data,lease_until FROM effects ORDER BY rowid').fetchall()
        for row in rows:
            effect=Effect.model_validate_json(row['data'])
            if effect.state=='dispatching' and row['lease_until']<=time.time():
                self.dispatch(effect.id);return True
            if self.config.live_enabled and effect.state=='approved' and row['lease_until']<=time.time():
                try:self.dispatch(effect.id)
                except DomainError as error:
                    if error.code=='EFFECT_BUSY':continue
                    with self.store.connection() as db:
                        current=self.get(effect.id,db)
                        if current.state=='approved':
                            if error.code=='EFFECT_CAPABILITY' or error.code.startswith('MCP_'):
                                current.outcome={'code':error.code,'dispatch_attempted':False}
                                db.execute('UPDATE effects SET data=?,lease_until=? WHERE id=?',(current.model_dump_json(),time.time()+60,effect.id));return False
                            current.state='failed';current.outcome={'code':error.code,'dispatch_attempted':False};db.execute('UPDATE effects SET data=? WHERE id=?',(current.model_dump_json(),effect.id))
                return True
        return False
