import re
from urllib.parse import urlparse
from .domain import DomainError, Source

OFFICIAL_EVIDENCE_HOSTS = frozenset({"groww.in", "growwmf.in", "www.growwmf.in", "assets-netstorage.growwmf.in", "www.hdfcfund.com", "www.amfiindia.com", "portal.amfiindia.com", "www.sebi.gov.in", "investor.sebi.gov.in"})


IDENTIFIERS = (
    re.compile(r"\b(?:[A-Z][ .-]?){5}(?:\d[ .-]?){4}[A-Z]\b", re.I),
    re.compile(r"(?<!\d)\d{4}[ .-]?\d{4}[ .-]?\d{4}(?!\d)"),
    re.compile(r"(?<!\w)(?:\+?91[ -]?)?[6-9](?:[ -]?\d){9}(?!\d)"),
    re.compile(r"(?<!\w)\d{8,18}(?!\w)"),
    re.compile(r"\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b", re.I),
    re.compile(r"\b(?:otp|one.?time (?:password|code)|verification code)\D{0,20}\d{4,8}\b", re.I),
)
CREDENTIALS = (
    re.compile(r"\bpassword\s*(?:is\s+|[:=]\s*)\S+", re.I),
    re.compile(r"\b(?:upi\s+)?pin\s*(?:is\s+|[:=]\s*)\d{4,8}\b", re.I),
    re.compile(r"\b(?:api[ _-]?key|secret|access[ _-]?token)\s*(?:is\s+|[:=]\s*)[A-Za-z0-9_./-]{8,}", re.I),
    re.compile(r"\b(?:sk-(?:proj-)?|gsk_)[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bmy\s+name\s+is\s+[A-Za-z]{2,}", re.I),
)
OUT_OF_SCOPE = re.compile(
    r"\b(?:should i invest|which (?:fund|one) is better|best fund|recommend|compare|"
    r"calculate|comparing|compared|comparison|which fund.*(?:best|better)|guaranteed (?:profit|return)|buy this|sell this|predict|"
    r"my (?:account|portfolio|balance)|password|login credential|outperform|forecast|"
    r"expected return|rate of return|best mutual fund|guaranteed)\b", re.I
)


def sensitive(text: str) -> bool:
    if any(pattern.search(text) for pattern in (*IDENTIFIERS, *CREDENTIALS)):
        return True
    return any(len(re.sub(r"\D", "", part)) >= 10
               for part in re.findall(r"[+\d][\d\s().-]{8,}", text))


def safe_input(text: str) -> str:
    value = " ".join(text.split())
    if sensitive(value):
        raise DomainError("PRIVACY_BLOCKED", "Remove personal identifiers, contacts and verification codes, then ask a general question.")
    if not value:
        raise DomainError("INVALID_INPUT", "Enter a question.")
    return value


def policy_limited_input(text: str) -> bool:
    # General logout troubleshooting needs no account data or diagnosis. Keep all
    # other policy matches, including a second request in the same question.
    value = text
    value = re.sub(r'\bmy account\s+keeps?\s+logging(?:\s+me)?\s+out\b', 'the app keeps logging out', value, flags=re.I)
    return bool(OUT_OF_SCOPE.search(value))


def sentences(text: str) -> int:
    countable=re.sub(r'\b(Rs|Re)\.\s*',r'\1 ',text,flags=re.I)
    return len([part for part in re.split(r"(?<=[.!?])\s+", countable.strip()) if part])


def procedure_excerpt(text: str) -> str:
    """Retain a complete short procedure; fold list punctuation without dropping steps."""
    value = re.sub(r"(?m)^\s*\d+\.\s*", "", text)
    value = " ".join(value.split())
    if sentences(value) > 3:
        value = re.sub(r"[.!?]\s+", "; ", value)
    return value


def validate_reply(text: str, source: Source) -> str:
    value = safe_input(text)
    # Official instructions may name the password setting; credential values are
    # still blocked by safe_input, and account diagnosis stays outside scope.
    policy_text = re.sub(r'\b(?:reset your password|change password)\b', 'security setting', value, flags=re.I)
    if OUT_OF_SCOPE.search(policy_text):
        raise DomainError("POLICY_LIMITATION", "The reply must contain supported facts only.")
    parsed = urlparse(source.url)
    host = parsed.hostname or ""
    if parsed.scheme != "https" or parsed.username or parsed.password or host not in OFFICIAL_EVIDENCE_HOSTS:
        raise DomainError("SOURCE_BLOCKED", "Select an admitted official source.")
    if sentences(value) > 3 or len(value) > 700 or re.search(r"https?://|<[^>]+>", value):
        raise DomainError("SHAPE_BLOCKED", "Use at most three plain-text sentences; the citation is added separately.")
    if not source.date or not source.checked_at:
        raise DomainError("SOURCE_STALE", "The source needs its dated snapshot metadata.")
    for pattern in (r"\b(?:NAV|net asset value)\b", r"\b(?:BER|base expense)\b", r"\b(?:TER|total expense)\b"):
        if re.search(pattern, value, re.I) and not re.search(pattern, source.text, re.I):
            raise DomainError("GROUNDING_BLOCKED", "The selected source does not support that financial field.")
    allowed = set(re.findall(r"\b\d+(?:\.\d+)?\b", source.text + " " + source.date))
    if set(re.findall(r"\b\d+(?:\.\d+)?\b", value)) - allowed:
        raise DomainError("GROUNDING_BLOCKED", "Every numeric value and condition must match the selected evidence.")
    for pattern in (r"(\d+(?:\.\d+)?)\s*(?:%|percent\b)",
                    r"(\d+)\s*(?:st|nd|rd|th)?\s*(days?|months?|years?)\b",
                    r"(?:\bINR\s*|\b(?:Rs|Re)\.?\s*|₹\s*)(\d+(?:\.\d+)?)"):
        def units(text):
            return {tuple([match[0], match[1].lower().rstrip('s')]) if isinstance(match, tuple) else match
                    for match in re.findall(pattern, text, re.I)}
        if units(value) - units(source.text):
            raise DomainError("GROUNDING_BLOCKED", "Numeric units and conditions must match the selected source text.")
    return value


def validate_evidence_reply(text: str, sources: list[Source]) -> str:
    if not sources or len({source.url for source in sources}) != 1:
        raise DomainError("CITATION_SCOPE", "Each reply needs one official URL supporting every included claim.")
    if re.search(r"\b(current|today|latest|right now|up.to.date)\b", text, re.I):
        raise DomainError("SOURCE_STALE", "Use the evidence date instead of claiming live freshness.")
    combined = sources[0].model_copy(update={"text": " ".join(source.text for source in sources) + " " + " ".join(source.date for source in sources)})
    return validate_reply(text, combined)
