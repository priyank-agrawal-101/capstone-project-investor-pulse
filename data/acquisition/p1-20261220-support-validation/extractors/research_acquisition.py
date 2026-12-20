"""Immutable official acquisition batches using the existing research transport."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import csv
import io
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit

import research_data as rd

HOSTS = {"groww.in", "www.growwmf.in", "www.hdfcfund.com", "www.amfiindia.com", "portal.amfiindia.com",
         "www.mutualfundssahihai.com", "cms.mutualfundssahihai.com", "investor.sebi.gov.in", "www.sebi.gov.in",
         "resources.groww.in", "assets.groww.in"}
# Published in Groww AMC's /downloads catalog; preserve that parent provenance.
HOSTS.add("assets-netstorage.growwmf.in")
EXTRACTOR = "p1.acquire.v2"


def write(path: Path, value) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def official_links(soup, url: str) -> list[dict]:
    links = {}
    for anchor in soup.select("a[href]"):
        link = urljoin(url, anchor["href"])
        try:
            rd.require_official(link, HOSTS)
        except ValueError:
            continue
        links[link] = {"url": link, "label": rd.clean(anchor.get_text(" ", strip=True))}
    return list(links.values())


class Acquisition:
    def __init__(self, root: Path, name: str):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", name):
            raise ValueError("Use a new simple output name")
        self.root, self.name = root, name
        self.path = root / "data/acquisition" / name
        self.path.mkdir(parents=True, exist_ok=False)
        (self.path / "snapshots").mkdir()
        (self.path / "attempts").mkdir()
        (self.path / "extractors").mkdir()
        for name in ("research_data.py", "research_acquisition.py", "research_acquire_p1.py", "research_review.py"):
            original = root / "scripts" / name
            with (self.path / "extractors" / name).open("xb") as stream:
                stream.write(original.read_bytes())
        self.sources: list[dict] = []
        self.records: list[dict] = []

    def capture(self, item: dict) -> tuple[dict, bytes]:
        source, body = rd.fetch(item["url"], allowed_hosts=HOSTS, max_bytes=12_000_000 if item.get("kind") == "scheme_document" else 6_000_000)
        source.update({k: v for k, v in item.items() if k != "url"})
        source.update(extractor_version=EXTRACTOR, admission="pending", scope_review="pending", attempt_id=self.name + ":" + source["source_id"])
        if body:
            suffix = ".pdf" if body.startswith(b"%PDF") else ".bin"
            snapshot = self.path / "snapshots" / (source["sha256"] + suffix)
            try:
                with snapshot.open("xb") as stream:
                    stream.write(body)
            except FileExistsError:
                if hashlib.sha256(snapshot.read_bytes()).hexdigest() != source["sha256"]:
                    raise ValueError("snapshot_hash_conflict")
            source["snapshot_path"] = str(snapshot.relative_to(self.root))
            source["snapshot_state"] = "immutable_unreviewed_official_candidate"
        return source, body

    def batch(self, items: list[dict], inspect) -> None:
        requested = {s["url"] for s in self.sources}
        unique = [item for url, item in {item["url"]: item for item in items}.items() if url not in requested]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = pool.map(lambda item: inspect(*self.capture(item)), unique)
            for source, record in results:
                self.sources.append(source)
                if record:
                    self.records.append(record)
                write(self.path / "attempts" / (source["source_id"] + ".json"), {"source": source, "record": record})
        print(json.dumps({"batch": self.name, "attempts": len(self.sources), "candidates": len(self.records)}), flush=True)

    def finish(self) -> None:
        write(self.path / "sources.json", self.sources)
        write(self.path / "records.json", self.records)
        write(self.path / "receipt.json", {"schema_version": "p1.acquisition.v1", "name": self.name,
             "created_at": datetime.now(timezone.utc).isoformat(), "extractor_version": EXTRACTOR,
             "sources": len(self.sources), "captured": sum(s["status"] == "fetched" for s in self.sources),
             "network_requests": sum(not s.get("reprocessed_from") for s in self.sources),
             "records": len(self.records), "model_calls": 0, "external_writes": 0, "admitted": 0,
             "extractor_hashes": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (self.path / "extractors").glob("*.py")},
             "snapshot_scope": "Official responses are private/backend preparation assets, never active financial evidence or public frontend assets"})

    def reprocess(self, source: dict, inspect) -> None:
        body = (self.root / source["snapshot_path"]).read_bytes()
        if hashlib.sha256(body).hexdigest() != source["sha256"]:
            raise ValueError("snapshot_hash_mismatch")
        updated = source | {"attempt_id": self.name + ":" + source["source_id"], "reprocessed_from": source["attempt_id"],
                            "processed_at": datetime.now(timezone.utc).isoformat(), "extractor_version": EXTRACTOR}
        updated, record = inspect(updated, body)
        self.sources.append(updated)
        if record:
            self.records.append(record)
        write(self.path / "attempts" / (source["source_id"] + ".json"), {"source": updated, "record": record})


def catalog(source: dict, body: bytes) -> tuple[dict, dict | None]:
    if not body:
        source["extraction_status"] = "unavailable"
        return source, None
    try:
        if source.get("content_type", "").startswith("text/csv"):
            reader = csv.DictReader(io.StringIO(body.decode("utf-8-sig")))
            wanted = {f["direct_scheme_code"] for f in json.loads((rd.OUT / "funds.json").read_text())}
            rows = [row for row in reader if row.get("Code") in wanted]
            source.update(extraction_status="scoped_scheme_csv" if len(rows) == 30 else "partial_scheme_csv")
            return source, {"source_id": source["source_id"], "url": source["url"], "headers": reader.fieldnames, "rows": rows,
                            "scope": "frozen 30-scheme roster only; minimum-amount basis/date require review"}
        if not re.search(br"<html|<!doctype|<body|<div", body[:1000], re.I):
            source["extraction_status"] = "not_html_catalog"
            return source, None
        soup, props = rd.page(body)
        title = rd.clean(str(soup.title))
        denied = bool(re.search(r"access denied|request rejected|captcha|just a moment|verify you are human", title, re.I))
        source.update(title=title, extraction_status="blocked_shell" if denied else "catalog_captured")
        if denied:
            return source, None
        return source, {"source_id": source["source_id"], "url": source["url"], "title": title,
                        "links": official_links(soup, source["resolved_url"]), "props": props}
    except (ValueError, AttributeError):
        source["extraction_status"] = "malformed_html"
        return source, None
