"""Shared lexical normalization; scope and condition checks remain separate."""
import re

ALIASES = {
    'fees': 'fee', 'charges': 'fee', 'charge': 'fee', 'charged': 'fee', 'cost': 'fee',
    'costs': 'fee', 'charging': 'fee', 'cancelling': 'cancel', 'canceling': 'cancel',
    'cancellation': 'cancel', 'cancelled': 'cancel', 'canceled': 'cancel', 'stop': 'cancel',
    'modify': 'change', 'modifying': 'change', 'modification': 'change', 'update': 'change',
    'changing': 'change', 'maintain': 'maintenance', 'complete': 'process', 'processing': 'process',
    'accepted': 'accept', 'accepts': 'accept', 'verify': 'verification', 'verified': 'verification',
    'reverification': 'reverify', 'redeemed': 'redemption', 'redeem': 'redemption',
    'payout': 'redemption', 'credited': 'credit', 'banking': 'bank', 'banks': 'bank',
    'sips': 'sip', 'instalment': 'installment', 'instalments': 'installment',
    'installments': 'installment', 'payments': 'payment', 'pay': 'payment',
    'funds': 'fund', 'statements': 'statement', 'reports': 'report', 'download': 'get',
    'deducted': 'debit', 'deduction': 'debit', 'automatically': 'automatic',
    'days': 'day', 'six': '6', 'first': 'initial',
    'penalties': 'penalty', 'transactions': 'transaction', 'payouts': 'redemption',
    'receives': 'credit', 'receive': 'credit', 'smallest': 'minimum',
}


def search_tokens(text: str) -> list[str]:
    text = re.sub(r'\b(?:set|setting) up\b', 'setup', text.lower())
    text = re.sub(r'\b(?:log(?:ging|ged)?(?: me)? out|logouts?)\b', 'logout', text)
    text = re.sub(r'\bexit load\b', 'exit fee', text)
    text = re.sub(r'\blump sum\b', 'lumpsum', text)
    text = re.sub(r'\b(?:log in|sign in)\b', 'login', text)
    text = re.sub(r'\bverify (?:kyc )?again\b', 'reverify kyc', text)
    return [ALIASES.get(word, word) for word in re.findall(r'[a-z0-9]+', text)]
