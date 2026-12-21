"""Conservative canonical support scopes; details never collapse into an overview."""
from dataclasses import dataclass
import re
from .corpus import normal


@dataclass(frozen=True)
class SupportScope:
    key: str
    topic: str
    question: str
    title: str


UPI_OVERVIEW = SupportScope('support:sip-autopay:overview', 'SIP/AutoPay',
    'What is UPI AutoPay, and how does it work for Mutual Fund SIP payments on Groww?', 'UPI AutoPay overview')
MANDATE_SETUP = SupportScope('support:sip-autopay:setup-mandate', 'SIP/AutoPay',
    'How can I set up a mandate?', 'Mandate setup')
SIP_OVERVIEW = SupportScope('support:sip:overview', 'SIP/AutoPay', 'What is a systematic investment plan?', 'SIP definition')
EXPENSE_OVERVIEW = SupportScope('support:expenses:ber-ter', 'MF expenses',
    'What are the base expense ratio BER and total expense ratio TER?', 'BER and TER explanation')
SCOPES = {s.key: s for s in (UPI_OVERVIEW, MANDATE_SETUP, SIP_OVERVIEW, EXPENSE_OVERVIEW)}


def support_scope(text: str) -> SupportScope | None:
    query = normal(text)
    if re.search(r'\d|\b(?:cancel|stop|change|modify|limit|maximum|minimum|refund|pending|failed|failure|holiday|weekend|penalty|bank name|my account|date|amount)\b', query):
        return None
    generic = {'how','can','i','do','does','is','are','it','create','a','mandate','set','up','setup','start','the','please',
               'to','on','groww','what','steps','for','and','work','works','explain','meaning','of','in','an','briefly','summarize'}
    words = set(query.split())
    if re.search(r'\bupi (?:autopay|auto pay)\b', query) and not re.search(r'\b(?:set up|setup|create|start)\b', query):
        allowed = generic | {'upi','autopay','auto','pay','mutual','fund','funds','sip','sips','payments','payment','automate','automates'}
        if words <= allowed: return UPI_OVERVIEW
    if 'mandate' in words and re.search(r'\b(?:set up|setup|create|start)\b', query) and words <= generic:
        return MANDATE_SETUP
    if re.search(r'\b(?:sip|systematic investment plan)\b', query):
        if words <= generic | {'sip','sips','systematic','investment','plan','plans'}: return SIP_OVERVIEW
    if re.search(r'\b(?:ber|base expense ratio)\b', query) and re.search(r'\b(?:ter|total expense ratio)\b', query):
        if words <= generic | {'ber','ter','base','total','expense','ratio','ratios','difference','between'}: return EXPENSE_OVERVIEW
    return None
