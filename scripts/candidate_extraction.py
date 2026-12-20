"""Structural extraction of saved official HTML/PDF bytes; no transport or admission."""
from __future__ import annotations

from collections import Counter
import copy
import io
import json
import logging
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup, NavigableString
from pypdf import PdfReader

VERSION = "p1.extract.v1"
MAX_PASSAGE_CHARS = 16000
TERM = re.compile(r"exit\s*load|load structure|lock[ -]?in|minimum.*(?:investment|application|amount)|instant access|\bBER\b|\bTER\b", re.I)
ERROR = re.compile(r"access denied|request rejected|captcha|just a moment|verify you are human|\b(?:404|500)\b|not found|server error", re.I)


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def html_blocks(body: bytes, source: dict) -> dict:
    """Keep one complete heading/procedure/table block, including list qualifications."""
    soup = BeautifulSoup(body, "html.parser")
    title = clean(soup.title.get_text()) if soup.title else source.get("title") or ""
    if ERROR.search(title):
        return {"blocks": [], "reason": "blocked_shell"}
    node = soup.find("script", id="__NEXT_DATA__")
    props = json.loads(node.string or node.get_text()).get("props", {}).get("pageProps", {}) if node else {}
    canonical = soup.find("link", rel="canonical")
    url = urljoin(source["url"], canonical.get("href")) if canonical and canonical.get("href") else source.get("resolved_url", source["url"])
    published = None
    active = None
    if source.get("kind") == "help_article":
        answer = next((x for x in props.get("initialLandingData", []) if isinstance(x, dict) and ("answerHtml" in x or "answerText" in x)), {})
        title = answer.get("questionTitle") or title
        published, active = answer.get("createdOn"), answer.get("active")
        content = answer.get("answerHtml") or answer.get("answerText")
        if not content:
            return {"blocks": [], "reason": "answer_unavailable", "canonical_url": url}
        main = BeautifulSoup(content, "html.parser")
    elif props.get("pageData", {}).get("content"):
        data = props["pageData"]
        main = BeautifulSoup(data["content"], "html.parser")
        title = data.get("title") or title
        published = data.get("publishedAt") or data.get("date")
    else:
        main = soup.find("article") or soup.find("main") or soup.find("body")
    if main is None:
        return {"blocks": [], "reason": "empty_shell"}
    for element in main.select("script,style,nav,header,footer,aside,form,[role=navigation],.breadcrumb,.breadcrumbs"):
        element.decompose()
    blocks, ancestry, parts, tables, links = [], [], [], [], []
    section = 0

    def flush() -> None:
        nonlocal parts, tables, links, section
        if not parts:
            return
        section += 1
        blocks.append({"text": "\n".join(parts), "heading_ancestry": [x[1] for x in ancestry] or [title],
                       "location": {"format": "html", "section": section, "anchor": anchor},
                       "tables": tables, "links": links})
        parts, tables, links = [], [], []

    anchor = None
    # HTML answers also put prerequisites/notes directly in div/span containers.
    # Traverse in document order and group those inline nodes into paragraph units.
    semantic = {"h1", "h2", "h3", "h4", "h5", "h6", "p", "ul", "ol", "table"}

    def walk(node):
        for child in node.children:
            if isinstance(child, NavigableString) or child.name in semantic or child.name == "a":
                yield child
            else:
                yield from walk(child)

    units, inline = [], []

    def flush_inline():
        if inline:
            paragraph = soup.new_tag("p")
            for child in inline:
                paragraph.append(copy.copy(child))
                paragraph.append(" ")
            if clean(paragraph.get_text(" ")):
                units.append(paragraph)
            inline.clear()

    for element in walk(main):
        if not isinstance(element, NavigableString) and element.name in semantic:
            flush_inline()
            units.append(element)
        else:
            inline.append(element)
    flush_inline()
    for element in units:
        if re.fullmatch(r"h[1-6]", element.name):
            flush()
            level = int(element.name[1])
            ancestry = [x for x in ancestry if x[0] < level] + [(level, clean(element.get_text(" ")))]
            anchor = element.get("id")
            continue
        if element.name == "table":
            rows = [[clean(c.get_text(" ")) for c in tr.find_all(["th", "td"], recursive=False)] for tr in element.find_all("tr")]
            tables.append({"caption": clean(element.caption.get_text()) if element.caption else None,
                           "headers": [clean(c.get_text(" ")) for c in element.find_all("th")], "rows": rows})
            parts.append("\n".join(" | ".join(row) for row in rows))
        elif element.name in {"ul", "ol"}:
            parts.extend(f"{i}. {clean(li.get_text(' '))}" for i, li in enumerate(element.find_all("li", recursive=False), 1))
        else:
            parts.append(clean(element.get_text(" ")))
        links.extend({"label": clean(a.get_text(" ")), "url": urljoin(url, a["href"])} for a in element.select("a[href]"))
    flush()
    if not blocks and clean(main.get_text(" ")):
        blocks = [{"text": clean(main.get_text(" ")), "heading_ancestry": [title],
                   "location": {"format": "html", "section": 1, "anchor": None}, "tables": [], "links": []}]
    blocks = [b for b in blocks if len(b["text"]) >= 40]
    # A procedure's substeps and its Help qualifications must travel together.
    grouped = []
    for block in blocks:
        prior = grouped[-1] if grouped else None
        same_procedure = prior and len(block["heading_ancestry"]) > 1 and len(prior["heading_ancestry"]) > 1 and block["heading_ancestry"][:-1] == prior["heading_ancestry"][:-1]
        if prior and (source.get("kind") == "help_article" or same_procedure):
            prior["text"] += "\n" + " > ".join(block["heading_ancestry"]) + "\n" + block["text"]
            prior.setdefault("section_locations", [prior["location"]]).append(block["location"])
            prior["tables"].extend(block["tables"])
            prior["links"].extend(block["links"])
        else:
            grouped.append(block)
    blocks = grouped
    return {"blocks": blocks, "reason": None if blocks else "empty_shell", "title": title,
            "canonical_url": url, "publisher_date": published, "active": active}


def pdf_blocks(body: bytes, source: dict, selected_pages: list[int]) -> dict:
    """Retain selected pages and continuation pages, including raw table layout."""
    if not body.startswith(b"%PDF"):
        return {"blocks": [], "reason": "not_pdf"}
    pdf = PdfReader(io.BytesIO(body))
    if pdf.is_encrypted:
        return {"blocks": [], "reason": "encrypted_pdf"}
    limit = min(len(pdf.pages), 180)
    texts = {i + 1: p.extract_text() or "" for i, p in enumerate(pdf.pages[:limit])}
    if not any(len(clean(t)) >= 40 for t in texts.values()):
        return {"blocks": [], "reason": "ocr_required", "page_count": len(pdf.pages)}
    # Repeated header/footer lines are removed only from search text, never raw evidence.
    edges = Counter(line.strip() for text in texts.values() for line in (text.splitlines()[:3] + text.splitlines()[-3:]) if line.strip())
    repeated = {line for line, count in edges.items() if count >= max(3, len(texts) // 2)}
    selected = set(selected_pages) | {i for i, text in texts.items() if TERM.search(text)}
    if source.get("kind") == "scheme_addendum":
        selected = set(texts)
    blocks = []
    for page in sorted(selected & texts.keys()):
        raw = texts[page]
        if len(clean(raw)) < 40:
            continue
        pages = [page]
        # A fee/minimum table may end at a page boundary; retain its following page.
        if source.get("kind") == "scheme_document" and TERM.search(raw) and page + 1 in texts:
            pages.append(page + 1)
        evidence = [{"pdf_page": n, "text": texts[n]} for n in pages]
        text = "\n\n".join("\n".join(line.rstrip() for line in texts[n].splitlines()
                                         if line.strip() not in repeated and not re.fullmatch(r"\s*(?:Page\s+)?\d+(?:\s+of\s+\d+)?\s*", line)) for n in pages)
        headings = [clean(line) for line in raw.splitlines() if re.match(r"\s*(?:SECTION\s+[IVX]+|[IVX]+\.\s+\w|\d+(?:\.\d+)+\s+\w)", line)][:8]
        class LayoutWarnings(logging.Handler):
            def __init__(self):
                super().__init__()
                self.found = False

            def emit(self, record):
                self.found = True

        logger = logging.getLogger("pypdf")
        handler = LayoutWarnings()
        logger.addHandler(handler)
        try:
            layout = pdf.pages[page - 1].extract_text(extraction_mode="layout") or raw
        finally:
            logger.removeHandler(handler)
        # Default text extraction includes rotations; an incomplete supplementary layout is withheld.
        layout_status = "excluded_parser_warning" if handler.found else "captured_pending_table_review"
        if handler.found:
            layout = None
        blocks.append({"text": text, "heading_ancestry": [source.get("title") or "Official document", *headings],
                       "location": {"format": "pdf", "pdf_pages": pages}, "raw_pages": evidence,
                       "table_layout": layout, "table_layout_status": layout_status, "tables": [], "links": []})
    return {"blocks": blocks, "reason": None if blocks else "unreliable_pdf_text",
            "page_count": len(pdf.pages), "complete_scan": len(pdf.pages) <= limit,
            "front_text": "\n".join(texts.get(n, "") for n in (1, 2)), "all_text": "\n".join(texts.values())}
