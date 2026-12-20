import json
import re
from urllib.parse import urlparse
from datetime import datetime
from pathlib import Path
from .domain import Admission, DomainError, Knowledge, Source
from .privacy import sensitive
from .store import Store, digest
from .corpus_versions import CorpusVersions


def read(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def date(value: str) -> str:
    try:
        return datetime.strptime(value, "%d-%b-%Y").date().isoformat()
    except ValueError:
        return value[:10]


class Corpus:
    def __init__(self, store: Store, research: Path):
        self.store = store
        self.versions = CorpusVersions(store)
        expenses = {r["identity"]: r for r in read(research / "fund-expenses.json", {}).get("records", [])}
        candidates: list[Knowledge] = []
        for fund in read(research / "funds.json", []):
            expense = expenses.get(fund["identity"], {})
            checked = fund["checked_at"]
            nav = Source(id="nav-" + fund["isin"], url="https://www.amfiindia.com/spages/NAVAll.txt",
                         date=date(fund["nav_date"]), checked_at=checked,
                         text=f'{fund["scheme_name"]}: NAV INR {fund["nav"]} as of {date(fund["nav_date"])}.')
            platform = Source(id=fund["source_id"], url=fund["source_url"], date=checked[:10], date_basis="snapshot",
                              checked_at=checked, text=f'{fund["scheme_name"]}: {fund["exit_load"]}')
            facts = {"nav": str(fund["nav"]), "exit_load": fund["exit_load"], "isin": fund["isin"]}
            sources = {"nav": nav, "exit_load": platform}
            if expense.get("expense_basis_verified"):
                facts.update(ber=expense["ber_percent"], ter=expense["ter_percent"])
                exp = Source(id=expense["amfi_source_id"] + "-" + fund["isin"], url=expense["amfi_citation_url"],
                             date=expense["expense_date"], checked_at=checked,
                             text=f'{fund["scheme_name"]}: BER {expense["ber_percent"]}%; TER {expense["ter_percent"]}%.')
                sources.update(ber=exp, ter=exp)
            candidates.append(Knowledge(id=fund["search_id"], kind="fund", title=fund["scheme_name"],
                                       topic="Fund facts", text=platform.text, source=platform, facts=facts, field_sources=sources))
        for item in read(research / "help-articles-final.json", []):
            if not item.get("release1_eligible") or sensitive(item["text"]):
                continue
            checked = item.get("last_checked") or item.get("checked_at")
            if not checked:
                continue
            source = Source(id=item["source_id"], url=item["url"],
                            date=(item.get("publisher_date") or checked)[:10],
                            checked_at=checked, text=item["text"], date_basis="effective" if item.get("publisher_date") else "snapshot")
            candidates.append(Knowledge(id=item["source_id"], kind="faq", title=item["title"],
                                       topic=item["topic"], text=item["text"], source=source))
        videos = read(research / "video-candidates.json", {}).get("items", [])
        for item in videos:
            if item.get("candidate") and item["title"].startswith("Introducing Daily and Weekly SIPs"):
                source = Source(id="learning-sip", url=item["url"], date="2026-12-20",
                                checked_at="2026-12-20", text=item["title"], date_basis="snapshot")
                candidates.append(Knowledge(id="learning-sip", kind="video", title=item["title"],
                                           topic="SIP", text="Optional official product tutorial.", source=source))
        insights = read(research / "home-insights.json", {})
        by_source = {s["source_id"]: s for s in insights.get("sources", [])}
        for item in insights.get("records", []):
            origin = by_source.get(item["source_id"])
            if not item.get("quote_verified") or not origin or origin.get("status") != "fetched":
                continue
            published = item.get("publisher_date")
            source = Source(id=item["source_id"], url=item["url"], date=published or item["checked_at"][:10],
                            checked_at=item["checked_at"], text=" … ".join(item["source_quote"]),
                            date_basis="effective" if published else "snapshot")
            myth = item["type"] == "myth_fact"
            candidates.append(Knowledge(id=item["id"], kind="insight", title=item["myth"] if myth else item["headline"],
                                       topic="Myth vs fact" if myth else "Did you know", text=item["fact"], source=source,
                                       facts={"label": "myth" if myth else "fact", "ask": item["ask"]}))
        with store.connection() as db:
            for item in candidates:
                value = item.model_dump()
                db.execute("INSERT OR IGNORE INTO knowledge VALUES(?,?,?)", (item.id, json.dumps(value), digest(value)))
                previous = db.execute("SELECT data,hash FROM knowledge WHERE id=?", (item.id,)).fetchone()
                if not json.loads(previous["data"])["active"] and previous["hash"] != digest(value):
                    db.execute("UPDATE knowledge SET data=?,hash=? WHERE id=?", (json.dumps(value), digest(value), item.id))

    def all(self, include_pending: bool = False) -> list[Knowledge]:
        with self.store.connection() as db:
            bundle = self.versions.bundle(db=db)
            active = self.versions.items(bundle, db) if bundle else []
            items = [Knowledge.model_validate_json(row["data"]) for row in db.execute("SELECT data FROM knowledge ORDER BY id")]
        if bundle:
            by_id = {item.id: item for item in active}
            if include_pending:
                by_id.update({item.id: item.model_copy(update={"active": False}) for item in items if item.id not in by_id})
            return list(by_id.values())
        return [item for item in items if include_pending or item.active]

    def get(self, id: str, active: bool = True) -> Knowledge:
        match = next((item for item in self.all(True) if item.id == id), None)
        if not match or (active and not match.active):
            raise DomainError("SOURCE_NOT_ADMITTED", "This entry needs source review before it can answer questions.", 409)
        return match

    def admit(self, id: str, request: Admission) -> Knowledge:
        if not request.reviewed:
            raise DomainError("REVIEW_REQUIRED", "Review the official source, dates, and reuse scope.")
        with self.store.connection() as db:
            row = db.execute("SELECT * FROM knowledge WHERE id=?", (id,)).fetchone()
            if not row or row["hash"] != request.source_hash:
                raise DomainError("VERSION_CONFLICT", "The source changed; inspect the current entry.", 409)
            item = Knowledge.model_validate_json(row["data"])
            if item.active:
                return item
            allowed = {"youtube.com", "www.youtube.com"} if item.kind == "video" else {
                "groww.in", "www.growwmf.in", "www.hdfcfund.com", "www.amfiindia.com", "portal.amfiindia.com", "www.sebi.gov.in"}
            for source in [item.source, *item.field_sources.values()]:
                parsed = urlparse(source.url)
                if parsed.scheme != "https" or parsed.hostname not in allowed or parsed.username or parsed.password:
                    raise DomainError("SOURCE_BLOCKED", "Only scoped official HTTPS sources can be admitted.")
            item.active = True
            db.execute("UPDATE knowledge SET data=? WHERE id=?", (item.model_dump_json(), id))
            self.store.event(db, "source_admitted", id, {"source_hash": row["hash"], "reviewer": "shared"})
        return item

    def sources(self) -> list[Source]:
        refs: dict[str, Source] = {}
        for item in self.all():
            if item.kind in {"fund", "faq"}:
                refs[item.source.id] = item.source
                refs.update({source.id: source for source in item.field_sources.values()})
        return list(refs.values())

    def current_source(self, source: Source, db) -> bool:
        bundle = self.versions.bundle(db=db)
        if bundle:
            return self.versions.sources(bundle, db).get(source.id) == source
        for row in db.execute("SELECT data FROM knowledge WHERE json_extract(data,'$.active')=1"):
            item = Knowledge.model_validate_json(row["data"])
            if item.kind in {"fund", "faq"} and source in [item.source, *item.field_sources.values()]:
                return True
        return False


def normal(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))
