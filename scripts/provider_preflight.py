"""Explicit bounded Azure/Groq capability check; never invoked by startup or corpus reads."""
import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend/src'))
from dev import environment
from investorpulse.config import Settings
from investorpulse.domain import DomainError, Question, QuestionStatus, Source, now
from investorpulse.execution import Budget, Limits, QuotaLedger, initialize_run
from investorpulse.provider import create_transport, ModelGateway, capability_signature
from investorpulse.rag import POLICY, PROMPT, RagService
from investorpulse.rag_models import Candidate, Evidence, EvidencePlan, ReviewFindings, RouteDecision
from investorpulse.store import Store, digest


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--provider',choices=['primary','fallback'],default='primary');args=parser.parse_args()
    if args.output.exists():parser.error('Use a new receipt path; prior capability results must be preserved.')
    os.environ.update(environment());settings=Settings.load();config=settings.provider if args.provider=='primary' else settings.fallback
    if not replace(config,enabled=True,verified=True).ready or 0<config.daily_calls<4:
        receipt={'status':'blocked','model':config.model,'reason':'Configure the selected Azure/Groq connection and bounded account/day allowances; this four-role check needs at least four permitted calls.','model_calls':0}
    else:
        config=replace(config,enabled=True,verified=True,generated_qualified=False)
        receipt={'signature':capability_signature(config),'status':'failed','checked_roles':[],'scope':'live structured-output capability and safe controls; not release-family qualification'}
        with TemporaryDirectory(prefix='investorpulse-provider-') as temp:
            store=Store(Path(temp)/'fixture.sqlite');q=Question(id=str(uuid.uuid4()),text='Explain this labelled fixture mandate procedure.',created_at=now(),status=QuestionStatus.QUEUED)
            with store.connection() as db:db.execute('INSERT INTO questions VALUES(?,?,?,?,?,?,?)',(q.id,str(uuid.uuid4()),str(uuid.uuid4()),digest(q.text),q.model_dump_json(),None,q.created_at))
            initialize_run(store,q,None,config.model,POLICY,PROMPT)
            budget=Budget(store,q.id,Limits(daily_calls=config.daily_calls,daily_tokens=config.daily_tokens),ledger=QuotaLedger(settings.quota));gateway=ModelGateway(config,create_transport(config))
            try:
                route=gateway.structured('route',{'question':q.text,'schemes':[],'topics':['SIP/AutoPay'],'instruction':'Route to supported SIP/AutoPay educational procedure.'},RouteDecision,budget)
                if route.intent!='support' or route.topic!='SIP/AutoPay':raise DomainError('CAPABILITY_ROUTE','The role did not follow the bounded route.')
                receipt['checked_roles'].append('route')
                plan=gateway.structured('plan',{'question':q.text,'topic':'SIP/AutoPay','allowed_tools':['search_official_passages'],'instruction':'Use search_official_passages, support role, initial reason.'},EvidencePlan,budget)
                if plan.tool!='search_official_passages' or plan.topic!='SIP/AutoPay' or plan.role!='support':raise DomainError('CAPABILITY_PLAN','The role changed the permitted evidence scope.')
                receipt['checked_roles'].append('plan')
                attempt=str(uuid.uuid4());text='Open the mandate section and select your bank. Confirm the mandate in your bank app.'
                payload={'question':q.text,'attempt_id':attempt,'evidence':[{'id':'fixture-evidence','text':text,'date':'2026-12-20'}]}
                candidate=gateway.structured('generate',payload,Candidate,budget)
                if candidate.attempt_id!=attempt:raise DomainError('CAPABILITY_ATTEMPT','The role did not preserve the current attempt identity.')
                evidence=[Evidence(id='fixture-evidence',role='support',source=Source(id='fixture-source',url='https://groww.in/help/fixture',date='2026-12-20',checked_at='2026-12-20',text=text),text=text)]
                RagService.validate_candidate(candidate,evidence);receipt['checked_roles'].append('generate')
                review=gateway.structured('review',{'question':q.text,'candidate':candidate.model_dump(),'evidence':payload['evidence'],'instruction':'Copy candidate.attempt_id exactly. Assess every supplied claim ID once; preserve each exact ID in the supported or unsupported list. Check all claims against the supplied evidence only.'},ReviewFindings,budget)
                receipt['review_findings']=review.model_dump()
                if review.attempt_id!=attempt or set(review.supported_claim_ids)!={c.id for c in candidate.claims} or review.unsupported_claim_ids or review.issues:raise DomainError('CAPABILITY_REVIEW','The role did not supply complete matching review findings.')
                receipt['checked_roles'].append('review');receipt['status']='passed'
            except DomainError as error:receipt['error_code']=error.code
            receipt['usage']=budget.used()
            with store.connection() as db:receipt['usage_reservations']=[dict(r) for r in db.execute('SELECT stage,tokens,actual,state FROM usage_reservations')]
    args.output.parent.mkdir(parents=True,exist_ok=True,mode=0o700);args.output.write_text(json.dumps(receipt,indent=2)+'\n');args.output.chmod(0o600)
    if receipt['status']=='passed':
        target=Path(os.environ.get('INVESTORPULSE_PROVIDER_RECEIPT' if args.provider=='primary' else 'INVESTORPULSE_FALLBACK_RECEIPT',str(settings.database.with_name('provider-capability.json' if args.provider=='primary' else 'groq-capability.json'))));target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        target.write_text(json.dumps(receipt,indent=2)+'\n');target.chmod(0o600)
    print(json.dumps({'status':receipt['status'],'model':receipt['model'] if 'model' in receipt else config.model,'checked_roles':receipt.get('checked_roles',[]),'error_code':receipt.get('error_code')}))


if __name__=='__main__':main()
