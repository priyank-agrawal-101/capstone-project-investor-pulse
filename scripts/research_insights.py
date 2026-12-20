"""Capture the official wording behind the homepage myth/fact slider.

Each card keeps verbatim source fragments. A card is only marked quote_verified when every fragment is
found on the live official page; the application loads verified cards only, and as pending candidates.
"""
from __future__ import annotations

import json
import re

import research_data as rd

OFFICIAL = {"www.amfiindia.com", "groww.in"}
AMFI_MYTHS = "https://www.amfiindia.com/investor/knowledge-center-info?zoneName=MythsAndFactsAboutMutualFunds"
AMFI_DIRECT = "https://www.amfiindia.com/investor/knowledge-center-info?zoneName=DirectPlan"
GROWW_BER = "https://groww.in/updates/groww-now-shows-base-expense-ratio-instead-of-total-expense-ratio"

# Plain-language card copy is ours; `fragments` must appear verbatim on the page. Copy is attributed ("AMFI says")
# and never presented as a universal rule or as advice.
CARDS = [
    {"id": "insight-nav", "type": "myth_fact", "url": AMFI_MYTHS, "authority": "AMFI",
     "myth": "A fund with a lower NAV is a better deal than one with a higher NAV.",
     "fact": "AMFI says NAV is the market value of a fund's investments, not a price tag, so the current NAV has no impact on returns.",
     "ask": "What is NAV in a mutual fund?",
     "fragments": ["NAV of a fund is irrelevant", "the current NAV of a fund does not have any impact on the returns"]},
    {"id": "insight-minimum", "type": "myth_fact", "url": AMFI_MYTHS, "authority": "AMFI",
     "myth": "You need a large sum of money to start investing in mutual funds.",
     "fact": "AMFI says a SIP can start at ₹500 a month, and a lump sum at ₹5,000 in most schemes. Minimums vary by scheme.",
     "ask": "What is the minimum SIP amount?",
     "fragments": ["as little as ₹500 per month", "₹5000 for a lump-sum / one-time investment"]},
    {"id": "insight-demat", "type": "myth_fact", "url": AMFI_MYTHS, "authority": "AMFI",
     "myth": "You need a demat account to invest in mutual funds.",
     "fact": "AMFI says holding units in demat form is optional, except for Exchange Traded Funds.",
     "ask": "Do I need a demat account to invest in mutual funds?",
     "fragments": ["Holding mutual fund Units in Demat mode is absolutely optional, except in respect of Exchange Traded Funds"]},
    {"id": "insight-direct", "type": "did_you_know", "url": AMFI_DIRECT, "authority": "AMFI",
     "headline": "Direct and Regular plans are the same scheme.",
     "fact": "AMFI says both share a portfolio and fund manager. Only the expense ratio differs, because a Direct Plan has no distributor or agent.",
     "ask": "What is the difference between a direct plan and a regular plan?",
     "fragments": ["managed by the same fund manager", "Direct Plan has lower expense ratio than the Regular Plan, as there is no distributor/agent involved"]},
    {"id": "insight-ber", "type": "did_you_know", "url": GROWW_BER, "authority": "Groww", "publisher_date": "2026-10-01",
     "headline": "Fund costs have two labels: BER and TER.",
     "fact": "Groww explains that TER is BER plus brokerage, transaction cost and statutory levies, and that its funds page now shows BER up front.",
     "ask": "What is the difference between BER and TER?",
     "fragments": ["the expense ratio number shown up front is now the Base Expense Ratio (BER), not the Total Expense Ratio (TER)",
                   "TER = Base Expense Ratio (BER) + Brokerage cost + Transaction cost + Statutory levies"]},
]


def normal(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\u00a0", " ")).strip().lower()


def main():
    path = rd.OUT / "home-insights.json"
    if path.exists():
        raise SystemExit("Preserve the existing home-insights snapshot before another collection.")
    pages: dict[str, tuple[dict, str]] = {}
    for url in dict.fromkeys(card["url"] for card in CARDS):
        source, body = rd.fetch(url, allowed_hosts=OFFICIAL)
        text = normal(rd.page(body)[0].get_text(" ", strip=True)) if body else ""
        source.update(authority=next(c["authority"] for c in CARDS if c["url"] == url), role="home_insight",
                      extraction_status="page_text" if text else "empty")
        pages[url] = (source, text)
    records = []
    for card in CARDS:
        source, text = pages[card["url"]]
        found = [fragment for fragment in card["fragments"] if normal(fragment) in text]
        records.append({**{k: v for k, v in card.items() if k != "fragments"}, "source_id": source["source_id"],
                        "checked_at": rd.CHECKED, "source_quote": found,
                        "quote_verified": len(found) == len(card["fragments"]),
                        "missing_fragments": [f for f in card["fragments"] if f not in found]})
    rd.save("home-insights.json", {"checked_at": rd.CHECKED, "sources": [s for s, _ in pages.values()], "records": records})
    print(json.dumps([{"id": r["id"], "quote_verified": r["quote_verified"], "missing": r["missing_fragments"]} for r in records]))


if __name__ == "__main__":
    main()
