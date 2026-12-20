"""Preserve the first probes, then resolve specific evidence gaps at low concurrency."""
from __future__ import annotations

import concurrent.futures as futures
import io
import json
import re
import urllib.parse
import urllib.request
from collections import Counter

from bs4 import BeautifulSoup
from pypdf import PdfReader

import research_data as rd

OUT = rd.OUT


def article(item):
    source, body = rd.fetch(item["url"])
    source.update(kind="help_article", authority="Groww official platform", role="facts", title=item["title"])
    soup, props = rd.page(body)
    canonical = soup.find("link", rel="canonical")
    canonical_url = canonical.get("href") if canonical else item["url"]
    details = next((x for x in props.get("initialLandingData", []) if isinstance(x, dict) and "answerHtml" in x), {})
    text = rd.clean(details.get("answerHtml") or details.get("answerText") or "")
    if not text and source.get("http_status") == 200:
        # Some successful public reads expose an empty SSR payload. One bounded
        # alternate-header read is allowed; never retry a denied/challenged page.
        with urllib.request.urlopen(item["url"], timeout=rd.TIMEOUT) as response:
            alternate = response.read(rd.MAX_BYTES + 1)
        if len(alternate) <= rd.MAX_BYTES:
            alternate_soup, alternate_props = rd.page(alternate)
            details = next((x for x in alternate_props.get("initialLandingData", []) if isinstance(x, dict) and "answerHtml" in x), {})
            text = rd.clean(details.get("answerHtml") or details.get("answerText") or "")
            if text:
                alternate_canonical = alternate_soup.find("link", rel="canonical")
                canonical_url = alternate_canonical.get("href") if alternate_canonical else canonical_url
                source["transport_note"] = "one bounded alternate-header read after an empty HTTP 200 SSR payload"
    source.update(extraction_status="answer_extracted" if text else "answer_unavailable", canonical_url=canonical_url,
                  text_characters=len(text), source_effective_date=details.get("createdOn"))
    return source, {"source_id": source["source_id"], "url": canonical_url, "fetched_url": item["url"],
                    "topic": item["topic"], "title": details.get("questionTitle") or item["title"],
                    "text": text, "last_checked": rd.CHECKED, "publisher_date": details.get("createdOn"),
                    "language": details.get("language"), "active": details.get("active"),
                    "learning_video_url": details.get("videoUrl")}


def references(url):
    source, body = rd.fetch(url)
    source.update(kind="official_education", authority="SEBI" if "sebi.gov.in" in url else "AMFI investor education", role="facts")
    record = {"source_id": source["source_id"], "url": url, "last_checked": rd.CHECKED}
    if not body:
        return source, record
    if body.startswith(b"%PDF"):
        reader = PdfReader(io.BytesIO(body))
        excerpts = []
        for index, p in enumerate(reader.pages[:45]):
            text = p.extract_text() or ""
            if re.search(r"mutual fund|know your customer|\bKYC\b|\bOTP\b", text, re.I):
                excerpts.append({"pdf_page": index + 1, "text": rd.clean(text)[:6000]})
        record.update(pdf_pages=len(reader.pages), excerpts=excerpts)
        source.update(extraction_status="pdf_extractable", pdf_pages=len(reader.pages), selected_pages=len(excerpts))
    else:
        soup, _ = rd.page(body)
        title = soup.find("h1") or soup.title
        main = soup.find("article") or soup.find("main") or soup.find("body")
        for x in main.select("script,style,nav,header,footer") if main else []:
            x.decompose()
        text = rd.clean(str(main)) if main else ""
        record.update(title=title.get_text(" ", strip=True) if title else "Official education", text=text[:35000])
        source.update(title=record["title"], extraction_status="text_extracted", text_characters=len(text))
    return source, record


def main():
    initial = json.loads((OUT / "source-manifest.json").read_text())
    source_by_url = {x["url"]: x for x in initial["sources"]}
    candidates = {x["url"]: x for x in json.loads((OUT / "help-candidates.json").read_text())}
    unresolved = [{"url": s["url"], "title": s.get("title"), "topic": s["url"].split("/")[-2]}
                  for s in initial["sources"] if s.get("extraction_status") == "answer_unavailable"]
    # Include two observed short educational sources as known coverage candidates.
    extra = [
        {"url": "https://groww.in/help/mutual-funds/sip/will-i-be-charged-for-cancelling-my-sip--37", "title": "SIP cancellation charges", "topic": "mf-sip"},
        {"url": "https://groww.in/help/mutual-funds/sip/how-to-change-sip-date-or-amount", "title": "Change SIP date or amount", "topic": "mf-sip"},
        {"url": "https://groww.in/help/payments/withdrawal/how-long-does-it-take-for-an-instant-withdrawal--39", "title": "Instant withdrawal duration", "topic": "withdrawal"},
    ]
    probes = []
    records = json.loads((OUT / "help-articles.json").read_text())
    initial_answer_count = len(records)
    selected_sources = []
    selected_records = []
    with futures.ThreadPoolExecutor(max_workers=2) as pool:
        for source, record in pool.map(article, unresolved + extra):
            probes.append(source)
            if record["text"]:
                records.append(record)
            if source["url"] in {x["url"] for x in extra}:
                selected_sources.append(source)
                if record["text"]:
                    selected_records.append(record)
    # The question ID is stable even when the category path changes.
    records = list({x["url"].rsplit("/", 1)[-1]: x for x in records}.values())
    rd.save("help-articles-expanded.json", records)
    rd.save("help-selected-followup.json", {"sources": selected_sources, "records": selected_records})
    official_urls = [
        "https://www.mutualfundssahihai.com/en/what-is-a-mutual-fund",
        "https://www.mutualfundssahihai.com/en/kyc",
        "https://www.mutualfundssahihai.com/en/what-costs-does-one-incur-while-redeeming-mutual-fund-units",
        "https://investor.sebi.gov.in/secure_ur_inv_account.html",
        "https://investor.sebi.gov.in/consolidated_account_statement.html",
        "https://www.sebi.gov.in/sebi_data/commondocs/nov-2026/Samajh%20Se%20Investing%20Simple_p.pdf",
        "https://huggingface.co/api/datasets/Avaneeshkarthik/groww-app-reviews",
    ]
    education = []
    with futures.ThreadPoolExecutor(max_workers=2) as pool:
        for source, record in pool.map(references, official_urls[:-1]):
            probes.append(source)
            education.append(record)
    source, body = rd.fetch(official_urls[-1])
    source.update(kind="dataset_metadata", authority="Hugging Face dataset author", role="research_only")
    if body:
        data = json.loads(body)
        rd.save("hf-review-dataset-metadata.json", {k: data.get(k) for k in ["id", "lastModified", "cardData", "downloads", "tags"]})
    probes.append(source)
    rd.save("official-education.json", education)
    kyc_urls = ["https://cms.mutualfundssahihai.com/sites/default/files/2025-08/KYC-Infographic.pdf",
                "https://cms.mutualfundssahihai.com/sites/default/files/2025-08/SEBI-FAQsonKYCnorms.pdf"]
    kyc_sources = []
    kyc_records = []
    with futures.ThreadPoolExecutor(max_workers=2) as pool:
        for source, record in pool.map(references, kyc_urls):
            kyc_sources.append(source)
            kyc_records.append(record)
    rd.save("kyc-pdf-evidence.json", {"sources": kyc_sources, "records": kyc_records})
    aliases = []
    for url in ["https://groww.in/mutual-funds/hdfc-mid-cap-opportunities-fund-direct-growth",
                "https://groww.in/mutual-funds/groww-value-fund-direct-growth"]:
        source, body = rd.fetch(url)
        _, props = rd.page(body)
        fields = props.get("mfServerSideData", {})
        source.update(kind="scheme_alias_probe", authority="Groww official platform", role="discovery")
        aliases.append({"source": source, "fields": {k: fields.get(k) for k in ["scheme_name", "scheme_code", "isin", "search_id"]}})
    rd.save("scheme-alias-probes.json", aliases)
    rd.save("followup-source-probes.json", {"checked_at": rd.CHECKED, "sources": probes,
                                          "initial_help_answers": initial_answer_count, "expanded_help_answers": len(records)})
    print(json.dumps({"expanded_help_answers": len(records), "topics": dict(Counter(x["topic"] for x in records)),
                      "education_sources": len(education), "followup_failures": sum(x["status"] != "fetched" for x in probes)}))


if __name__ == "__main__":
    main()
