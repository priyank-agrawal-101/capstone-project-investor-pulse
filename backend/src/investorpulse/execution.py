"""Durable parent budgets and account-wide provider reservations."""
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import time
import uuid
from .domain import DomainError, now
from .store import Store


@dataclass(frozen=True)
class Limits:
    model_calls: int = 6
    tools: int = 4
    passages: int = 5
    context_tokens: int = 2000
    repairs: int = 1
    steps: int = 40
    active_seconds: float = 30
    daily_calls: int = 0
    daily_tokens: int = 0


class Budget:
    def __init__(self, store: Store, run_id: str, limits: Limits, *, job_id: str | None = None, fence: int | None = None, ledger=None, job_table: str = "jobs"):
        self.store,self.run_id,self.limits,self.job_id,self.fence=store,run_id,limits,job_id,fence
        if job_table not in {"jobs", "weekly_jobs"}: raise ValueError("Unsupported job repository")
        self.job_table=job_table
        self.ledger=ledger
        self.clock=time.monotonic()

    def _check_fence(self, db):
        if self.job_id is not None:
            row=db.execute(f'SELECT state,fence FROM {self.job_table} WHERE id=?',(self.job_id,)).fetchone()
            if not row or row['state']!='running' or row['fence']!=self.fence:raise DomainError('LEASE_LOST','The current worker owns this saved job.',409)

    def _change(self, kind: str, amount: float = 1) -> dict:
        elapsed=time.monotonic()-self.clock;self.clock=time.monotonic()
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE');self._check_fence(db)
            row=db.execute('SELECT data FROM workflow_runs WHERE id=?',(self.run_id,)).fetchone()
            if not row:raise DomainError('RUN_MISSING','The response run was not initialized.')
            data=json.loads(row['data']);used=data['used'];used['active_seconds']+=elapsed
            ceilings={'calls':self.limits.model_calls,'tools':self.limits.tools,'context':self.limits.context_tokens,'repairs':self.limits.repairs,'steps':self.limits.steps,'passages':self.limits.passages}
            if used['active_seconds']>self.limits.active_seconds or (kind in ceilings and used.get(kind,0)+amount>ceilings[kind]):
                # Persist consumed time even when the next attempt cannot fit.
                db.execute('UPDATE workflow_runs SET data=? WHERE id=?',(json.dumps(data),self.run_id))
                failure=True
            else:
                if kind in ceilings:used[kind]=used.get(kind,0)+amount
                db.execute('UPDATE workflow_runs SET data=? WHERE id=?',(json.dumps(data),self.run_id));failure=False
        if failure:raise DomainError('BUDGET_EXHAUSTED','The saved response reached its execution limit.')
        return data

    def step(self):self._change('steps')
    def repair(self):self._change('repairs')
    def context(self,text: str):self._change('context',len(text.encode()))
    def passages(self,ids: list[str]):
        self._change('passages',len(ids))

    def reserve_tool(self,name: str) -> str:
        self._change('tools');id=str(uuid.uuid4())
        with self.store.connection() as db:self.store.event(db,'tool_attempt',self.run_id,{'tool':name,'attempt_id':id})
        return id

    def reserve_model(self,stage: str,tokens: int,*,provider: str = 'app',daily_calls: int | None = None,daily_tokens: int | None = None) -> str:
        elapsed=time.monotonic()-self.clock;self.clock=time.monotonic();day=datetime.now(timezone.utc).date().isoformat();id=str(uuid.uuid4())
        tokens*=2  # Conservative allowance for system/schema overhead; known SDK usage replaces it.
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE');self._check_fence(db)
            row=db.execute('SELECT data FROM workflow_runs WHERE id=?',(self.run_id,)).fetchone();data=json.loads(row['data']);used=data['used']
            used['active_seconds']+=elapsed
            global_usage=db.execute('SELECT COUNT(*),COALESCE(SUM(COALESCE(actual,tokens)),0) FROM usage_reservations WHERE day=? AND provider=?',(day,provider)).fetchone()
            call_ceiling=self.limits.daily_calls if daily_calls is None else daily_calls
            token_ceiling=self.limits.daily_tokens if daily_tokens is None else daily_tokens
            if used['calls']>=self.limits.model_calls or used['active_seconds']>self.limits.active_seconds:
                code='BUDGET_EXHAUSTED'
            elif call_ceiling==0 or token_ceiling==0 or (call_ceiling>0 and global_usage[0]>=call_ceiling) or (token_ceiling>0 and global_usage[1]+tokens>token_ceiling):
                code='PROVIDER_QUOTA'
            else:code=None
            if code is None:
                if self.ledger:self.ledger.reserve(id,self.run_id,day,stage,tokens,Limits(daily_calls=call_ceiling,daily_tokens=token_ceiling),provider=provider)
                used['calls']+=1
                db.execute('INSERT INTO usage_reservations(id,run_id,day,stage,tokens,actual,state,provider) VALUES(?,?,?,?,?,?,?,?)',(id,self.run_id,day,stage,tokens,None,'reserved',provider))
            db.execute('UPDATE workflow_runs SET data=? WHERE id=?',(json.dumps(data),self.run_id))
        if code:raise DomainError(code,'The provider attempt cannot fit the configured shared allowance.')
        return id

    def reconcile(self,id: str,actual: int | None,elapsed_seconds: float,usage_detail: dict | None = None):
        if self.ledger:self.ledger.reconcile(id,actual)
        with self.store.connection() as db:
            db.execute("UPDATE usage_reservations SET actual=?,state=? WHERE id=?",(actual,'confirmed' if actual is not None else 'unknown',id))
            self.store.event(db,'model_attempt',self.run_id,{'attempt_id':id,'usage_known':actual is not None,'tokens':actual,'elapsed_ms':round(elapsed_seconds*1000,2),'usage':usage_detail})
        self._change('time')

    def used(self) -> dict:
        with self.store.connection() as db:return json.loads(db.execute('SELECT data FROM workflow_runs WHERE id=?',(self.run_id,)).fetchone()[0])['used']


def initialize_run(store: Store,question,corpus_version,model,policy,prompt):
    with store.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT data FROM workflow_runs WHERE id=?',(question.id,)).fetchone()
        if row:
            data=json.loads(row['data'])
            # Any abandoned provider call remains charged conservatively after restart.
            abandoned=db.execute("SELECT COUNT(*) FROM usage_reservations WHERE run_id=? AND state='reserved'",(question.id,)).fetchone()[0]
            if abandoned:
                data['used']['active_seconds']+=20*abandoned
                db.execute("UPDATE usage_reservations SET state='unknown' WHERE run_id=? AND state='reserved'",(question.id,))
            if data['input_revision']!=question.version:
                data.update(input_revision=question.version,corpus_version=corpus_version,model=model,policy=policy,prompt=prompt)
        else:
            data={'input_revision':question.version,'corpus_version':corpus_version,'model':model,'policy':policy,'prompt':prompt,'started_at':now(),
                  'used':{'calls':0,'tools':0,'context':0,'repairs':0,'steps':0,'passages':0,'active_seconds':0.0}}
        db.execute('INSERT INTO workflow_runs VALUES(?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data',(question.id,json.dumps(data)))
        return data


class QuotaLedger:
    """Shared account ledger across app, preflight and isolated live evaluation stores."""
    def __init__(self,path):
        import sqlite3
        self.path=path;path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS reservations(id TEXT PRIMARY KEY,run_id TEXT,day TEXT,stage TEXT,tokens INTEGER,actual INTEGER,state TEXT,provider TEXT NOT NULL DEFAULT 'app')")
            columns={r[1] for r in db.execute('PRAGMA table_info(reservations)')}
            if 'provider' not in columns:db.execute("ALTER TABLE reservations ADD COLUMN provider TEXT NOT NULL DEFAULT 'app'")
        path.chmod(0o600)

    def reserve(self,id,run_id,day,stage,tokens,limits,*,provider='app'):
        import sqlite3
        with sqlite3.connect(self.path,timeout=5) as db:
            db.execute('BEGIN IMMEDIATE')
            total=db.execute('SELECT COUNT(*),COALESCE(SUM(COALESCE(actual,tokens)),0) FROM reservations WHERE day=? AND provider=?',(day,provider)).fetchone()
            if (limits.daily_calls>0 and total[0]>=limits.daily_calls) or (limits.daily_tokens>0 and total[1]+tokens>limits.daily_tokens):raise DomainError('PROVIDER_QUOTA','The shared account allowance is exhausted.')
            db.execute('INSERT INTO reservations VALUES(?,?,?,?,?,?,?,?)',(id,run_id,day,stage,tokens,None,'reserved',provider))

    def reconcile(self,id,actual):
        import sqlite3
        with sqlite3.connect(self.path,timeout=5) as db:
            db.execute('UPDATE reservations SET actual=?,state=? WHERE id=?',(actual,'confirmed' if actual is not None else 'unknown',id))
