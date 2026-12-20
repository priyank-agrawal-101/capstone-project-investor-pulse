"""Capture the additional official references without widening their scope."""
from __future__ import annotations

import concurrent.futures as futures
import io
import json
import re

from bs4 import BeautifulSoup
from pypdf import PdfReader

import research_data as rd


def walk(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def inspect(item):
    url, kind = item
    source, body = rd.fetch(url)
    source.update(kind=kind, authority="Groww AMC via AMFI" if kind == "scheme_document" else "Groww", role="reference")
    record = {"source_id": source["source_id"], "url": url, "checked_at": rd.CHECKED, "kind": kind}
    if not body:
        return source, record
    if body.startswith(b"%PDF"):
        pdf = PdfReader(io.BytesIO(body))
        text_pages = [(i + 1, p.extract_text() or "") for i, p in enumerate(pdf.pages[:70])]
        if kind == "scheme_document":
            selected = [(i, text) for i, text in text_pages if i <= 2 or re.search(r"expense ratio|exit load|minimum.*investment", text, re.I)]
            record.update(title="Groww Money Market Fund — Scheme Information Document", scheme="Groww Money Market Fund",
                          publisher_date="2026-10-30", scope="this scheme only; outside the active researched roster",
                          admission="reference_only_pending_scheme_identity_and_fact_admission")
        else:
            selected = [(i, text) for i, text in text_pages if re.search(r"password|confidential|complaint|internet trading", text, re.I)]
            record.update(title="Groww Equity Client Guidance", scope="selected investor-security / grievance background",
                          admission="security_reference_only; not mutual-fund fee authority")
        record.update(page_count=len(pdf.pages), passages=[{"pdf_page": i, "text": rd.clean(text)[:5000]} for i, text in selected[:12]])
        source.update(title=record["title"], extraction_status="selected_pdf_passages", page_count=len(pdf.pages))
    elif kind == "learning_channel":
        text = body.decode("utf-8", "replace")
        data = {}
        for marker in ["var ytInitialData = ", 'window["ytInitialData"] = ', "ytInitialData = "]:
            position = text.find(marker)
            if position >= 0:
                try:
                    data = json.JSONDecoder().raw_decode(text[position + len(marker):])[0]
                    break
                except ValueError:
                    pass
        videos = {}
        for obj in walk(data):
            metadata = obj.get("channelMetadataRenderer")
            if metadata:
                record.update(title=metadata.get("title"), channel_id=metadata.get("externalId"),
                              channel_url=metadata.get("channelUrl"), description=rd.clean(metadata.get("description", "")))
            video = obj.get("videoRenderer")
            lockup = obj.get("lockupViewModel")
            if video:
                identifier = video.get("videoId")
                title = "".join(p.get("text", "") for p in video.get("title", {}).get("runs", []))
            elif lockup:
                identifier = lockup.get("contentId")
                title = lockup.get("metadata", {}).get("lockupMetadataViewModel", {}).get("title", {}).get("content", "")
            else:
                continue
            if identifier and re.fullmatch(r"[A-Za-z0-9_-]{11}", identifier):
                matches = bool(re.search(r"bank account|kyc|sip|mutual fund|withdraw|autopay|log.?in", title, re.I))
                excluded = bool(re.search(r"US Stocks|stop.loss|scalper|profit|trading|best|top \d", title, re.I))
                videos[identifier] = {"title": title, "url": "https://www.youtube.com/watch?v=" + identifier,
                                      "learning_candidate": matches and not excluded,
                                      "content_review": "pending; metadata is not factual grounding"}
        record.update(videos=list(videos.values()), admission="learning_only")
        source.update(title=record.get("title"), extraction_status="channel_metadata", listed_videos=len(videos), role="learning_only")
    else:
        _, props = rd.page(body)
        landing = props.get("initialLandingData", [])
        detail = next((x for x in landing if isinstance(x, dict) and "answerHtml" in x), {})
        widget = next((x.get("contactUsWidgetInfoDto") for x in landing if isinstance(x, dict) and x.get("contactUsWidgetInfoDto")), {})
        answer = BeautifulSoup(detail.get("answerHtml") or "", "html.parser").get_text(" ", strip=True)
        record.update(title="Groww official support contacts", email="support@groww.in",
                      widget_phone=widget.get("call"), article_phone="+91 9108800000" if "9108800000" in answer else None,
                      phone_consistency="conflicting source presentations",
                      default_call_destination="official contact page; no direct phone choice until rechecked",
                      admission="public institutional contact reference; not investor personal data")
        source.update(title=record["title"], extraction_status="selected_institutional_contacts")
    return source, record


def main():
    path = rd.OUT / "additional-resources.json"
    if path.exists():
        raise SystemExit("Preserve the existing additional-resource snapshot before another collection.")
    items = [
        ("https://portal.amfiindia.com/spages/14353.pdf", "scheme_document"),
        ("https://resources.groww.in/wp-assets/forms/groww-client-guidance.pdf", "security_guidance"),
        ("https://www.youtube.com/@Gettoknowgroww/videos", "learning_channel"),
        ("https://groww.in/help/my-account/searchable/how-to-call-groww-customer-care", "institutional_contacts"),
    ]
    sources, records = [], []
    with futures.ThreadPoolExecutor(max_workers=4) as pool:
        for source, record in pool.map(inspect, items):
            sources.append(source)
            records.append(record)
    rd.save("additional-resources.json", {"checked_at": rd.CHECKED, "sources": sources, "records": records})
    print(json.dumps({"sources": len(sources), "results": [{"kind": r["kind"], "title": r.get("title"),
                                                             "admission": r.get("admission")} for r in records]}))


if __name__ == "__main__":
    main()
