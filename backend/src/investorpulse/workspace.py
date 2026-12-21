"""Bounded, allowlisted official MCP SDK adapter; no agent-facing write tools."""
from dataclasses import dataclass, field
from contextlib import contextmanager
from datetime import timedelta
import json
import logging
import re
from urllib.parse import urlsplit
import anyio
import httpx
from jsonschema import Draft202012Validator
from mcp import ClientSession, types
from mcp.client.streamable_http import streamable_http_client
from .domain import DomainError

TOOLS = frozenset({'google_auth_status','google_docs_get_document_info','google_docs_read_document','google_docs_append_text','gmail_create_draft','gmail_get_operation_status'})
CONFIRMATIONS={'google_docs_append_text':'confirm_append','gmail_create_draft':'confirm_create_draft'}
DEFINITIVE=frozenset({'AUTH_REQUIRED','AUTH_EXPIRED','INSUFFICIENT_SCOPE','PERMISSION_DENIED','APPEND_DISABLED','DRAFT_DISABLED','POLICY_DENIED','CONFIRMATION_REQUIRED','INVALID_ARGUMENT','UNAUTHORIZED','CLIENT_DENIED','MCP_UNAUTHORIZED','MCP_FORBIDDEN'})


@dataclass(frozen=True)
class WorkspaceConfig:
    endpoint: str = 'https://google-workspace-mcp-production-2af8bdc2.up.railway.app/mcp'
    token: str = field(default='',repr=False)
    document_id: str = ''
    tab_id: str = ''
    recipients: tuple[str,...] = ()
    live_enabled: bool = False

    @classmethod
    def load(cls, env):
        return cls(env.get('INVESTORPULSE_MCP_ENDPOINT',cls.endpoint),env.get('INVESTORPULSE_MCP_TOKEN',''),env.get('INVESTORPULSE_DOCS_DOCUMENT_ID',''),env.get('INVESTORPULSE_DOCS_TAB_ID',''),tuple(x.strip() for x in env.get('INVESTORPULSE_GMAIL_RECIPIENTS','').split(',') if x.strip()),env.get('INVESTORPULSE_EFFECTS_ENABLED')=='1')

    def connection(self):
        url=urlsplit(self.endpoint)
        if url.scheme!='https' or not url.hostname or url.path!='/mcp' or url.username or url.password or url.query or url.fragment:
            raise DomainError('MCP_CONFIGURATION','Use a credential-free HTTPS MCP endpoint.')
        if not self.token or not re.fullmatch(r'[A-Za-z0-9._~+/=-]{1,8192}',self.token):
            raise DomainError('MCP_CONFIGURATION','Configure the private Workspace client token.')


def schema_structure(value):
    if isinstance(value,list):return [schema_structure(x) for x in value]
    if not isinstance(value,dict):return value
    keep={'type','properties','required','additionalProperties','items','enum','anyOf','oneOf','allOf','$defs','$ref','minLength','maxLength','minimum','maximum'}
    return {k:{name:schema_structure(v) for name,v in item.items()} if k in {'properties','$defs'} else schema_structure(item) for k,item in value.items() if k in keep}


@contextmanager
def quiet_logs():
    saved=[]
    for name in ('mcp','httpx','httpcore','httpx2','httpcore2'):
        logger=logging.getLogger(name);saved.append((logger,logger.handlers[:],logger.propagate));logger.handlers=[logging.NullHandler()];logger.propagate=False
    try:yield
    finally:
        for logger,handlers,propagate in saved:logger.handlers=handlers;logger.propagate=propagate


class GuardedTransport(httpx.AsyncBaseTransport):
    def __init__(self,endpoint,allowed,delegate=None):
        self.endpoint,self.allowed=endpoint,allowed;self.delegate=delegate or httpx.AsyncHTTPTransport(retries=0,trust_env=False);self.requests=0;self.failure=None
    async def handle_async_request(self,request):
        try:
            if str(request.url)!=self.endpoint:raise DomainError('MCP_REDIRECT_BLOCKED','Workspace redirects are disabled.')
            self.requests+=1
            if self.requests>24:raise DomainError('MCP_REQUEST_LIMIT','Workspace request limit reached.')
            if request.method=='POST':
                body=await request.aread()
                if len(body)>65536:raise DomainError('MCP_REQUEST_LIMIT','Workspace payload is too large.')
                value=json.loads(body);method=value.get('method')
                if method=='tools/call':
                    params=value.get('params',{});name=params.get('name');args=params.get('arguments',{})
                    if name not in TOOLS or name not in self.allowed or args!=self.allowed[name]:raise DomainError('MCP_CALL_DENIED','This tool call is outside the exact application specification.')
                elif method not in {'initialize','notifications/initialized','tools/list','ping','notifications/cancelled'}:raise DomainError('MCP_METHOD_DENIED','This MCP method is unavailable.')
            elif request.method!='GET':raise DomainError('MCP_METHOD_DENIED','This MCP method is unavailable.')
            response=await self.delegate.handle_async_request(request)
            if response.status_code>=300:
                code={401:'MCP_UNAUTHORIZED',403:'MCP_FORBIDDEN',429:'MCP_RATE_LIMITED'}.get(response.status_code,'MCP_HTTP_ERROR');await response.aclose();raise DomainError(code,'Workspace request did not complete.')
            if response.headers.get('content-encoding','identity')!='identity' or int(response.headers.get('content-length','0'))>262144:
                await response.aclose();raise DomainError('MCP_RESULT_LIMIT','Workspace response encoding or size is unsupported.')
            response.stream=BoundedStream(response.stream)
            return response
        except DomainError as error:self.failure=error.code;raise
        except Exception:self.failure='MCP_TRANSPORT_FAILED';raise DomainError(self.failure,'Workspace transport did not complete.') from None
    async def aclose(self):await self.delegate.aclose()


class BoundedStream(httpx.AsyncByteStream):
    def __init__(self,stream):self.stream=stream
    async def __aiter__(self):
        size=0
        async for chunk in self.stream:
            size+=len(chunk)
            if size>262144:raise DomainError('MCP_RESULT_LIMIT','Workspace response exceeded the limit.')
            yield chunk
    async def aclose(self):await self.stream.aclose()


class WorkspaceClient:
    def __init__(self,config):self.config=config
    def call(self,name,args):
        if name not in TOOLS:raise DomainError('MCP_CALL_DENIED','Tool is not allowed by InvestorPulse.')
        self.config.connection()
        return anyio.run(self._request,name,args)
    def discover(self):
        self.config.connection();return anyio.run(self._request,None,{})
    async def _request(self,name,args):
        boundary=GuardedTransport(self.config.endpoint,{name:args} if name else {'google_auth_status':{}})
        try:
            with quiet_logs(),anyio.fail_after(60):
                async with httpx.AsyncClient(transport=boundary,headers={'Authorization':'Bearer '+self.config.token,'Accept-Encoding':'identity'},timeout=20,follow_redirects=False,trust_env=False) as http:
                    async with streamable_http_client(self.config.endpoint,http_client=http,terminate_on_close=False) as (read,write,_):
                        async with ClientSession(read,write,read_timeout_seconds=timedelta(seconds=20),client_info=types.Implementation(name='investorpulse-actions',version='1')) as session:
                            await session.initialize();schemas={};cursor=None;seen=set()
                            for page in range(4):
                                result=await session.list_tools(cursor=cursor)
                                for tool in result.tools:
                                    if tool.name in seen:raise DomainError('MCP_SCHEMA_DUPLICATE','Duplicate Workspace tool definition.')
                                    seen.add(tool.name)
                                    if tool.name in TOOLS:schemas[tool.name]=tool.inputSchema
                                if len(seen)>32:raise DomainError('MCP_SCHEMA_LIMIT','Too many Workspace tools.')
                                cursor=result.nextCursor
                                if not cursor:break
                            if cursor:raise DomainError('MCP_SCHEMA_LIMIT','Workspace schema pages exceeded the limit.')
                            chosen=name or 'google_auth_status'
                            if chosen not in schemas:raise DomainError('MCP_SCHEMA_MISSING','Required Workspace tool is unavailable.')
                            try:
                                def refs(value):
                                    if isinstance(value,dict):
                                        for key,item in value.items():
                                            if key in {'$ref','$dynamicRef'} and (not isinstance(item,str) or not item.startswith('#/')):raise ValueError()
                                            refs(item)
                                    elif isinstance(value,list):
                                        for item in value:refs(item)
                                refs(schemas[chosen]);Draft202012Validator(schemas[chosen]).validate(args)
                            except Exception:raise DomainError('MCP_SCHEMA_MISMATCH','Arguments do not match the deployed tool schema.') from None
                            result=await session.call_tool(chosen,args);value=self.normalize(result)
                            if name:return value
                            return {'tools':{key:schema_structure(schema) for key,schema in schemas.items()},'authorization':self.auth_summary(value),'http_requests':boundary.requests}
        except DomainError:raise
        except Exception as error:
            # SDK task groups wrap tool refusals during session cleanup.
            pending=[error];failures=[];unrecognized=False
            while pending:
                item=pending.pop()
                if isinstance(item,BaseExceptionGroup):pending.extend(item.exceptions)
                elif isinstance(item,DomainError):failures.append(item)
                else:unrecognized=True
            if failures and not unrecognized and len({item.code for item in failures})==1:
                failure=failures[0]
                raise DomainError(failure.code,failure.message,failure.status) from None
            raise DomainError(boundary.failure or 'MCP_UNAVAILABLE','Workspace session did not complete.') from None
    @staticmethod
    def normalize(result):
        if len(result.model_dump_json().encode())>262144:raise DomainError('MCP_RESULT_LIMIT','Workspace response exceeded the limit.')
        structured=result.structuredContent
        texts=[json.loads(c.text) for c in result.content if c.type=='text']
        if structured is None:
            if len(texts)!=1 or not isinstance(texts[0],dict):raise DomainError('MCP_RESULT_INVALID','Workspace result is invalid.')
            structured=texts[0]
        if not isinstance(structured,dict) or any(x!=structured for x in texts):raise DomainError('MCP_RESULT_INVALID','Workspace result representations differ.')
        if result.isError or structured.get('status')=='error':
            code=structured.get('code');raise DomainError(code if code in DEFINITIVE or code in {'OUTCOME_UNKNOWN','CONFLICT','RATE_LIMITED'} else 'MCP_TOOL_FAILED','Workspace tool did not confirm an effect.')
        return structured
    @staticmethod
    def auth_summary(value):
        if value.get('status')!='ok' or type(value.get('connected')) is not bool:raise DomainError('MCP_AUTH_INVALID','Workspace authorization response is invalid.')
        keys={'connected','dry_run','gmail_draft_enabled','docs_append_enabled','gmail_send_enabled','docs_create_enabled','docs_replace_enabled'}
        allowed={'https://www.googleapis.com/auth/documents','https://www.googleapis.com/auth/gmail.compose'}
        return {k:v for k,v in value.items() if k in keys and isinstance(v,bool)} | {'validation':value.get('validation') if value.get('validation') in {'validated','not_connected','unavailable'} else 'unknown',
            'granted_scopes':[scope for scope in value.get('granted_scopes',[]) if scope in allowed],
            'missing_scopes':[scope for scope in value.get('missing_scopes',[]) if scope in allowed]}
