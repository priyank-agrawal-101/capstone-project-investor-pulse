from dataclasses import dataclass, field, replace
from pathlib import Path
import os
import json
from .provider import ProviderConfig, capability_verified, family_qualified
from .rag_models import FAMILIES
from .workspace import WorkspaceConfig


def ceiling(value: str) -> int:
    result=-1 if value.strip().lower() in {'unlimited','-1'} else int(value)
    if result < -1:raise ValueError('Use zero, a positive daily allowance, or unlimited.')
    return result


@dataclass(frozen=True)
class Settings:
    database: Path
    research: Path
    proxy_token: str = field(repr=False)
    preparation: Path | None = None
    checkpoint: Path | None = None
    provider: ProviderConfig = ProviderConfig()
    quota: Path | None = None
    fallback: ProviderConfig | None = None
    disabled_families: frozenset[str] = frozenset()
    workspace: WorkspaceConfig = WorkspaceConfig()
    preparations: tuple[Path, ...] = ()
    candidate_id: str | None = None
    nav_refresh: bool = False
    review_fetch: bool = False

    @classmethod
    def load(cls) -> 'Settings':
        root=Path(__file__).resolve().parents[3]
        token=os.environ.get('INVESTORPULSE_PROXY_TOKEN','')
        if len(token)<32:raise RuntimeError('Set a strong INVESTORPULSE_PROXY_TOKEN before starting.')
        database=Path(os.environ.get('INVESTORPULSE_DB_PATH',str(root/'.local/app.sqlite')))
        if database.with_name('recovery.json').exists() and os.environ.get('INVESTORPULSE_EFFECTS_ENABLED') == '1':
            raise RuntimeError('Restored history requires MCP reconciliation before enabling effects.')
        candidate_id = None
        candidate_path = os.environ.get('INVESTORPULSE_CANDIDATE_PATH')
        if candidate_path:
            from .deployment import verify_candidate
            candidate_id = verify_candidate(Path(candidate_path), root)
        enabled=os.environ.get('INVESTORPULSE_MODEL_ENABLED')=='1'
        kind=os.environ.get('INVESTORPULSE_PROVIDER','azure_openai')
        if kind=='openai':kind='azure_openai'
        model=os.environ.get('AZURE_OPENAI_DEPLOYMENT','') if kind=='azure_openai' else os.environ.get('GROQ_MODEL','openai/gpt-oss-120b')
        endpoint=os.environ.get('AZURE_OPENAI_ENDPOINT','') if kind=='azure_openai' else ''
        mode='v1' if endpoint.rstrip('/').endswith('/openai/v1') else os.environ.get('AZURE_OPENAI_API_MODE','versioned')
        provider=ProviderConfig(kind=kind,key=os.environ.get('AZURE_OPENAI_API_KEY','') if kind=='azure_openai' else os.environ.get('GROQ_API_KEY',''),
            model=model,deployment=os.environ.get('AZURE_OPENAI_DEPLOYMENT',''),endpoint=endpoint,
            model_name=os.environ.get('AZURE_OPENAI_MODEL_NAME',''),api_mode=mode,api_version=os.environ.get('AZURE_OPENAI_API_VERSION','2024-10-21'),enabled=enabled,
            daily_calls=ceiling(os.environ.get('INVESTORPULSE_DAILY_CALL_LIMIT','0')),daily_tokens=ceiling(os.environ.get('INVESTORPULSE_DAILY_TOKEN_LIMIT','0')))
        provider=replace(provider,verified=capability_verified(provider,Path(os.environ.get('INVESTORPULSE_PROVIDER_RECEIPT',str(database.with_name('provider-capability.json'))))))
        fallback=ProviderConfig(kind='groq',key=os.environ.get('GROQ_API_KEY',''),model=os.environ.get('GROQ_MODEL','openai/gpt-oss-120b'),
            enabled=enabled and os.environ.get('INVESTORPULSE_FALLBACK_ENABLED','1')=='1',
            daily_calls=ceiling(os.environ.get('GROQ_DAILY_CALL_LIMIT','0')),daily_tokens=ceiling(os.environ.get('GROQ_DAILY_TOKEN_LIMIT','0')))
        fallback=replace(fallback,verified=capability_verified(fallback,Path(os.environ.get('INVESTORPULSE_FALLBACK_RECEIPT',str(database.with_name('groq-capability.json'))))))
        provider=replace(provider,fallback_profile=fallback.profile() if kind=='azure_openai' and fallback.ready else {})
        family_path=Path(os.environ.get('INVESTORPULSE_GENERATED_FAMILY_RECEIPT',str(database.with_name('generated-family.json'))))
        qualified=os.environ.get('INVESTORPULSE_GENERATED_FAMILY_QUALIFIED')=='1' and family_qualified(provider,family_path)
        provider=replace(provider,generated_qualified=qualified,qualified_sources=frozenset(json.loads(family_path.read_text())['source_hashes']) if qualified else frozenset())
        disabled=frozenset(name.strip() for name in os.environ.get('INVESTORPULSE_DISABLED_FAMILIES','').split(',') if name.strip())
        if not disabled<=set(FAMILIES):raise ValueError('INVESTORPULSE_DISABLED_FAMILIES names an unknown reply family.')
        return cls(database,Path(os.environ.get('INVESTORPULSE_RESEARCH_PATH',str(root/'data/research'))),token,
            Path(os.environ.get('INVESTORPULSE_PREPARATION_PATH',str(root/'data/preparation/p12-20261220-final'))),
            Path(os.environ.get('INVESTORPULSE_CHECKPOINT_PATH',str(database.with_name('checkpoints.sqlite')))),provider,
            Path(os.environ.get('INVESTORPULSE_QUOTA_PATH',str(database.with_name('provider-usage.sqlite')))),fallback,disabled,WorkspaceConfig.load(os.environ),
            tuple(Path(p) for p in os.environ.get('INVESTORPULSE_EXTRA_PREPARATION_PATHS', '').split(',') if p), candidate_id,
            os.environ.get('INVESTORPULSE_NAV_REFRESH')=='1', os.environ.get('INVESTORPULSE_REVIEW_FETCH')=='1')
