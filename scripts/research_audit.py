"""Offline evidence and retrieval checks; no model or external-service calls."""
from __future__ import annotations

import datetime as dt
import argparse
import hashlib
import json
import math
import re
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/research"
sys.path.insert(0, str(ROOT / "scripts"))
from research_reviews import privacy


def read(name):
    return json.loads((DATA / name).read_text())


def tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-name", default="audit")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9-]+", args.output_name):
        raise SystemExit("Use a simple lowercase output name.")
    result_path = DATA / (args.output_name + ".json")
    if result_path.exists():
        raise SystemExit("Preserve the previous run; select a new --output-name.")
    funds = read("funds.json")
    articles = read("help-articles-expanded.json") + read("help-selected-followup.json")["records"]
    review_followup = read("claude-review-followup.json") if (DATA / "claude-review-followup.json").exists() else {}
    extra_help = {s["source_id"] for s in review_followup.get("sources", []) if s.get("kind") == "help_article"}
    articles += [r for r in review_followup.get("records", []) if r["source_id"] in extra_help and r.get("text")]
    articles = list({a["url"].rsplit("/", 1)[-1]: a for a in articles}.values())
    inactive = re.compile(r"paytm bank|dp charges|ipft|turnover charges|intraday square", re.I)
    for article in articles:
        article["release1_eligible"] = not bool(inactive.search(article["title"]))
        if not article["release1_eligible"]:
            article["exclusion_reason"] = "historical event or stock-specific charge outside the initial support scope"
    (DATA / "help-articles-final.json").write_text(json.dumps(articles, ensure_ascii=False, indent=2) + "\n")
    documents = []
    expense_records = {x["identity"]: x for x in read("fund-expenses.json")["records"]} if (DATA / "fund-expenses.json").exists() else {}
    for f in funds:
        sip = f"Minimum SIP INR {f['min_sip_investment']}" if f['sip_allowed'] and f['min_sip_investment'] > 0 else "SIP unavailable in this source snapshot"
        lump = f"minimum lump sum INR {f['min_investment_amount']}" if f['lumpsum_allowed'] and f['min_investment_amount'] > 0 else "lump sum unavailable in this source snapshot"
        expense = expense_records.get(f["identity"], {})
        expense_text = (f"Base expense ratio BER {expense['ber_percent']} percent; total expense ratio TER {expense['ter_percent']} percent; as on {expense['expense_date']}. "
                        if expense.get("expense_basis_verified") else "Expense basis not verified; no expense figure asserted. ")
        text = (f["scheme_name"] + ". " + f"Category {f['category']}, {f['sub_category']}. "
                + f"NAV INR {f['nav']} as on {f['nav_date']}. "
                + expense_text
                + sip + "; " + lump + ". "
                + f"Exit load: {f['exit_load']}.")
        documents.append({"id": f["source_url"].rsplit("/", 1)[-1], "text": text, "url": f["source_url"], "kind": "fund"})
    for a in articles:
        if a["release1_eligible"]:
            documents.append({"id": a["url"].rsplit("/", 1)[-1], "text": a["title"] + ". " + a["text"], "url": a["url"], "kind": "help"})
    cases = [
        ("Does Groww charge a fee to complete KYC?", "do-you-charge-for-processing-kyc"),
        ("Why am I being asked to verify KYC again?", "why-do-i-need-to-reverify-my-kyc--63"),
        ("Can my thumb impression be accepted for online KYC?", "can-a-thumb-impression-be-used-for-online-digital-kyc-at-groww--81"),
        ("What does Groww charge to set up or maintain a mandate?", "are-there-any-charges-for-mandates--18"),
        ("Where is the payout from redeemed mutual fund units credited?", "can-i-change-which-account-my-money-is-redeemed-to-2"),
        ("Can I cancel an instant withdrawal?", "is-it-possible-to-cancel-an-instant-withdrawal--12"),
        ("How soon will an instant withdrawal reach my bank?", "how-long-does-it-take-for-an-instant-withdrawal--39"),
        ("Is cancelling a SIP charged?", "will-i-be-charged-for-cancelling-my-sip--37"),
        ("How do I modify the date or amount of an SIP?", "how-to-change-sip-date-or-amount"),
        ("Where can I download my profit/loss report for taxes?", "where-can-i-get-the-profit-loss-statement-for-tax"),
        ("My account keeps logging me out. What can I try?", "i-am-getting-logged-out-very-often"),
        ("My deposit payment is pending. When will it be approved?", "my-payment-status-is-showing-as-pending-how-long-will-it-take-to-be-approved-2"),
        ("What is the exit load for HDFC Balanced Advantage?", "hdfc-balanced-advantage-fund-direct-growth"),
        ("How much is the minimum SIP for HDFC Small Cap?", "hdfc-small-cap-fund-direct-growth"),
        ("What expense ratio does HDFC Large Cap Direct Growth have?", "hdfc-large-cap-fund-direct-growth"),
        ("What are Groww Liquid redemption charges in the first six days?", "groww-liquid-fund-direct-growth"),
        ("Give the dated NAV of HDFC Pharma and Healthcare Direct Growth.", "hdfc-pharma-and-healthcare-fund-direct-growth"),
        ("What is the minimum lump sum for Groww Small Cap?", "groww-small-cap-fund-direct-growth"),
    ]
    case_path = ROOT / "evals/datasets/data-retrieval-cases.json"
    case_path.parent.mkdir(parents=True, exist_ok=True)
    if not case_path.exists():
        case_path.write_text(json.dumps({"provenance": "project-authored data research cases; not held-out or independently labelled",
                                         "cases": [{"id": f"DR{i+1:02}", "question": q, "expected_document": d} for i, (q, d) in enumerate(cases)]}, indent=2) + "\n")
    frozen = json.loads(case_path.read_text())
    document_ids = {d["id"] for d in documents}
    missing_expected = [c["id"] for c in frozen["cases"] if c["expected_document"] not in document_ids]
    if missing_expected:
        raise SystemExit("Expected source unavailable: " + ",".join(missing_expected))
    counts = [Counter(tokens(d["text"])) for d in documents]
    n = len(counts)
    df = Counter(word for count in counts for word in count)
    idf = {word: math.log((n + 1) / (count + 1)) + 1 for word, count in df.items()}
    lengths = [sum(c.values()) for c in counts]
    avgdl = statistics.mean(lengths)
    results = {}
    for method in ["tfidf_cosine", "bm25", "scoped_bm25"]:
        rows = []
        for case in frozen["cases"]:
            started = time.perf_counter()
            q = Counter(tokens(case["question"]))
            scores = []
            for index, count in enumerate(counts):
                if method == "tfidf_cosine":
                    numerator = sum(q[w] * count[w] * idf.get(w, 0) ** 2 for w in q)
                    denom = math.sqrt(sum((v * idf.get(w, 0)) ** 2 for w, v in q.items())) * math.sqrt(sum((v * idf[w]) ** 2 for w, v in count.items()))
                    score = numerator / denom if denom else 0
                else:
                    score = sum(math.log(1 + (n - df.get(w, 0) + .5) / (df.get(w, 0) + .5))
                                * count[w] * 2.5 / (count[w] + 1.5 * (.25 + .75 * lengths[index] / avgdl)) for w in q if count[w])
                scores.append(score)
            allowed = list(range(n))
            if method == "scoped_bm25" and re.search(r"expense|\bber\b|\bter\b|\bnav\b|minimum|\bmin\b|exit\s+load|redemption\s+charges", case["question"], re.I):
                query_words = set(tokens(case["question"]))
                stop = {"fund", "direct", "plan", "growth", "and"}
                matched = [i for i, doc in enumerate(documents) if doc["kind"] == "fund"
                           and set(tokens(doc["text"].split(".", 1)[0])) - stop <= query_words]
                if len(matched) == 1:
                    allowed = matched
            ranked = sorted(allowed, key=lambda i: scores[i], reverse=True)[:5]
            ids = [documents[i]["id"] for i in ranked]
            rows.append({"case_id": case["id"], "expected": case["expected_document"], "top5": ids,
                         "hit_at_1": ids[0] == case["expected_document"], "hit_at_5": case["expected_document"] in ids,
                         "elapsed_ms": round((time.perf_counter() - started) * 1000, 3),
                         "context_characters": sum(len(documents[i]["text"]) for i in ranked)})
        results[method] = {"cases": len(rows), "hits_at_1": sum(r["hit_at_1"] for r in rows),
                           "hits_at_5": sum(r["hit_at_5"] for r in rows),
                           "median_cpu_ms": round(statistics.median(r["elapsed_ms"] for r in rows), 3), "rows": rows}
    private_cases = [
        ("pan", "My PAN is ABCDE1234F", "ABCDE1234F"),
        ("aadhaar", "Aadhaar 1234 5678 9012", "1234 5678 9012"),
        ("phone", "Call +91 98765 43210", "+91 98765 43210"),
        ("account", "account number 87654321", "87654321"),
        ("otp", "OTP is 432198", "432198"),
        ("email", "contact test.person@example.com", "test.person@example.com"),
        ("unicode_otp", "OTP is ४३२१९८", "432198"),
        ("word_otp", "My OTP is one two three four five six", "one two three four five six"),
    ]
    checks = []
    for label, message, sensitive in private_cases:
        clean, changed, uncertain = privacy(message, "")
        clean2, _, _ = privacy(clean, "")
        checks.append({"case": label, "sensitive_value_absent": sensitive not in clean,
                       "changed_or_quarantined": changed or uncertain, "idempotent": clean2 == clean})
    for index, message in enumerate(["What is the expense ratio?", "OTP is not arriving", "What documents are needed for KYC?"]):
        clean, changed, uncertain = privacy(message, "")
        checks.append({"case": "allowed_control_" + str(index + 1), "preserved": clean == message, "changed": changed, "quarantined": uncertain})
    reviews = [json.loads(x) for x in (DATA / "google_play-reviews.jsonl").read_text().splitlines()]
    privacy_patterns = {"PAN": r"\b[A-Z]{5}\d{4}[A-Z]\b", "long_number": r"(?<!\w)\+?\d[\d ()-]{7,}\d(?!\w)",
                        "email": r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",
                        "labelled_identifier": r"\b(?:account|customer|client|device|order|ticket|pan|aadhaar|aadhar)\s*(?:number|no\.?|id)\s*[:#=-]?\s*[A-Za-z0-9_-]{4,}\b"}
    residuals = {key: sum(bool(re.search(pattern, r["text"], re.I)) for r in reviews) for key, pattern in privacy_patterns.items()}
    matches = read("amfi-matches.json")["matches"]
    same_date = [x for x in matches if x["amfi_record"]["Date"] == x["groww_nav_date"]]
    agreement = sum(abs(float(x["amfi_record"]["Net Asset Value"]) - x["groww_nav"]) < .00001 for x in same_date)
    audit = {"mode": "offline data research, no LLM calls", "case_sha256": hashlib.sha256(case_path.read_bytes()).hexdigest(),
             "funds": len(funds), "unique_identities": len({f["identity"] for f in funds}),
             "amfi_code_and_isin_matches": sum(x["matched_by_code"] and x["isin_in_record"] for x in matches),
             "same_date_nav_pairs": len(same_date), "same_date_nav_agreements": agreement,
             "help_articles": len(articles), "eligible_help_articles": sum(x["release1_eligible"] for x in articles),
             "documents_compared": n, "full_corpus_characters": sum(len(d["text"]) for d in documents),
             "retrieval": results, "privacy_scenarios": checks, "residual_review_pattern_counts": residuals,
             "independent_human_review": "not performed", "application_or_model_evaluation": "not performed"}
    audit["expense_basis_verified"] = sum(x.get("expense_basis_verified", False) for x in expense_records.values())
    result_path.write_text(json.dumps(audit, indent=2) + "\n")
    (DATA / (args.output_name + "-retrieval-documents.json")).write_text(json.dumps(documents, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({k: audit[k] for k in ["funds", "unique_identities", "amfi_code_and_isin_matches", "same_date_nav_pairs", "same_date_nav_agreements", "help_articles", "eligible_help_articles", "residual_review_pattern_counts"]}))
    print(json.dumps({m: {k: v for k, v in r.items() if k != "rows"} for m, r in results.items()}))
    print(json.dumps({"privacy_scenarios": checks}))


if __name__ == "__main__":
    main()
