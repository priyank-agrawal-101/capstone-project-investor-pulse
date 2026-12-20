"""Offline acquisition checks; fake transport and labelled temporary snapshots."""
from contextlib import contextmanager
import copy
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.request import Request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import research_data as rd
import research_manifest as rm
from research_acquire_p1 import inspect, normalized_name
from research_acquisition import Acquisition, catalog, HOSTS
from research_finalize_p1 import expense_matches


class Response:
    status = 200
    url = "https://groww.in/test"
    headers = {"content-type": "text/html"}

    def __init__(self, body):
        self.body = io.BytesIO(body)

    def read(self, count):
        return self.body.read(count)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


@contextmanager
def fixture_root():
    with tempfile.TemporaryDirectory(prefix="investorpulse-acquisition-test-") as path:
        root = Path(path)
        (root / "scripts").mkdir()
        for name in ("research_data.py", "research_acquisition.py", "research_acquire_p1.py", "research_review.py"):
            (root / "scripts" / name).write_text("# labelled fixture\n")
        yield root


class AcquisitionTests(unittest.TestCase):
    def test_bounded_read_hash_and_redirect_provenance(self):
        body = b"<html>official fixture</html>"
        with patch("urllib.request.OpenerDirector.open", return_value=Response(body)):
            source, captured = rd.fetch("https://groww.in/test", allowed_hosts=HOSTS)
        self.assertEqual(captured, body)
        self.assertEqual(source["sha256"], hashlib.sha256(body).hexdigest())
        self.assertEqual(source["redirects"], [])

    def test_oversized_response_is_failure_without_partial_snapshot(self):
        with patch("urllib.request.OpenerDirector.open", return_value=Response(b"123456")):
            source, body = rd.fetch("https://groww.in/test", allowed_hosts=HOSTS, max_bytes=4)
        self.assertEqual(source["status"], "failed")
        self.assertEqual(body, b"")
        self.assertNotIn("sha256", source)

    def test_unofficial_redirect_is_blocked_before_request(self):
        handler = rd.OfficialRedirects(HOSTS)
        with self.assertRaises(ValueError):
            handler.redirect_request(Request("https://groww.in/test"), None, 302, "", {}, "https://unofficial.invalid/document.pdf")
        for url in ("http://groww.in/test", "https://name:password@groww.in/test", "https://groww.in:8020/test"):
            with self.assertRaises(ValueError):
                rd.require_official(url, HOSTS)

    def test_error_message_not_saved(self):
        with patch("urllib.request.OpenerDirector.open", side_effect=RuntimeError("private fixture payload")):
            source, body = rd.fetch("https://groww.in/test", allowed_hosts=HOSTS)
        self.assertEqual(source["error_type"], "RuntimeError")
        self.assertNotIn("private fixture payload", json.dumps(source))

    def test_http200_shell_and_fake_pdf_are_not_evidence(self):
        source = {"url": "https://groww.in/test", "source_id": "fixture", "kind": "help_article", "status": "fetched", "checked_at": "2026-12-20"}
        parsed, record = inspect(copy.deepcopy(source), b"<html><title>Help</title><body>Navigation only</body></html>")
        self.assertEqual(parsed["extraction_status"], "answer_unavailable")
        self.assertIsNone(record)

    def test_official_error_page_is_not_education(self):
        source = {"url": "https://www.amfiindia.com/test", "source_id": "fixture", "kind": "official_education", "status": "fetched", "checked_at": "2026-12-20"}
        parsed, record = inspect(source, b"<html><title>404 Not Found</title><body><h1>Not Found</h1></body></html>")
        self.assertEqual(parsed["extraction_status"], "blocked_shell")
        self.assertIsNone(record)

    def test_wrong_scheme_plan_not_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "data/research").mkdir(parents=True)
            (root / "data/research/funds.json").write_text(json.dumps([{"search_id": "fixture", "isin": "direct-isin", "direct_scheme_code": "123"}]))
            source = {"url": "https://groww.in/test", "source_id": "fixture", "scheme_ids": ["fixture"], "kind": "fund_snapshot", "checked_at": "2026-12-20"}
            fields = {"isin": "regular-isin", "direct_scheme_code": "123", "plan_type": "Regular", "scheme_type": "Growth"}
            body = ('<html><script id="__NEXT_DATA__" type="application/json">' + json.dumps({"props": {"pageProps": {"mfServerSideData": fields}}}) + '</script></html>').encode()
            with patch("research_acquire_p1.ROOT", root):
                parsed, record = inspect(source, body)
            self.assertEqual(parsed["extraction_status"], "identity_unresolved")
            self.assertIsNone(record)
        source["kind"] = "scheme_document"
        parsed, record = inspect(source, b"<html>Error</html>")
        self.assertEqual(parsed["extraction_status"], "not_pdf")
        self.assertIsNone(record)

    def test_immutable_snapshot_and_duplicate_request(self):
        with fixture_root() as root:
            run = Acquisition(root, "fixture-run")
            source = {"source_id": "fixture", "url": "https://groww.in/test", "status": "fetched", "sha256": hashlib.sha256(b"official").hexdigest()}
            with patch("research_data.fetch", return_value=(source, b"official")) as fetch:
                run.batch([{"url": source["url"], "kind": "test"}] * 2, lambda s, b: (s, None))
                run.batch([{"url": source["url"], "kind": "test"}], lambda s, b: (s, None))
            self.assertEqual(fetch.call_count, 1)
            run.finish()
            with self.assertRaises(FileExistsError):
                Acquisition(root, "fixture-run")
            snapshot = root / run.sources[0]["snapshot_path"]
            snapshot.write_bytes(b"tampered labelled fixture")
            another = Acquisition(root, "second-fixture")
            with self.assertRaises(ValueError):
                another.reprocess(run.sources[0], lambda s, b: (s, None))

    def test_complete_selected_pdf_page_and_no_invented_date(self):
        page = type("Page", (), {"extract_text": lambda self: "Exit load conditional table " + "term " * 2000})()
        pdf = type("PDF", (), {"pages": [page]})()
        source = {"url": "https://portal.amfiindia.com/test.pdf", "source_id": "fixture", "kind": "scheme_document", "title": "Labelled scheme", "checked_at": "2026-12-20"}
        with patch("research_acquire_p1.PdfReader", return_value=pdf):
            source, record = inspect(source, b"%PDF-labelled fixture")
        self.assertGreater(len(record["pages"][0]["text"]), 6000)
        self.assertIsNone(record["publisher_date"])

    def test_catalog_cannot_treat_spreadsheet_as_html(self):
        source, record = catalog({"url": "https://www.amfiindia.com/test", "source_id": "fixture", "content_type": "application/vnd.ms-excel"}, b"PK-binary fixture")
        self.assertEqual(source["extraction_status"], "not_html_catalog")
        self.assertIsNone(record)

    def test_catalog_name_spacing_without_expanding_roster(self):
        self.assertEqual(normalized_name("KIM_Groww Nifty Smallcap250 Index Fund.pdf"), normalized_name("Groww Nifty Smallcap 250 Index Fund Direct Growth"))
        self.assertNotEqual(normalized_name("Groww Money Market Fund"), normalized_name("Groww Liquid Fund"))

    def test_failed_refresh_preserves_previous_manifest_candidate(self):
        with fixture_root() as root:
            (root / "data").mkdir()
            previous = {"source_id": "fixture", "url": "https://groww.in/test", "candidate_corpus": True, "citation_url": "https://groww.in/test", "latest_candidate_snapshot": "retained.bin", "attempts": [{"sha256": "retained-hash"}]}
            (root / "data/source-manifest.json").write_text(json.dumps({"source_records": [previous], "official_candidate_sources": 1}))
            batch, output = root / "data/batch", root / "data/output"
            batch.mkdir(); output.mkdir()
            (batch / "sources.json").write_text(json.dumps([{"source_id": "fixture", "url": previous["url"], "attempt_id": "failed-fixture", "status": "failed", "extraction_status": "unavailable"}]))
            (batch / "records.json").write_text("[]")
            result = rm.merge_acquisitions(root, [batch], output)
            current = result["source_records"][0]
            self.assertTrue(current["candidate_corpus"])
            self.assertEqual(current["latest_candidate_snapshot"], "retained.bin")
            self.assertEqual(current["attempts"][0]["sha256"], "retained-hash")
            self.assertEqual(len(current["attempts"]), 2)

    def test_expense_join_rejects_duplicate_group_and_mismatched_date(self):
        fund = {"search_id": "fixture", "isin": "fixture-isin", "scheme_name": "Groww Test Fund Direct Growth", "house": "Groww"}
        old = {"isin": fund["isin"], "matching_candidate_names": ["Groww Test Fund"], "expense_date": "1899-12-31"}
        row = {"Scheme Name": "Groww Test Fund", "NSDL Scheme Code": "group-one", "TER Date": "1", "Direct Plan - Base Expense Ratio (BER) (%)": "0.5", "Direct Plan - Total TER (%)": "0.6"}
        source = {"kind": "expense_disclosure", "url": "https://www.amfiindia.com/api?MF_ID=63&excel=true", "source_id": "expense-fixture", "rows": [row]}
        platform = {"kind": "fund_snapshot", "scheme_ids": ["fixture"], "fields": {"base_expense_ratio": "0.5", "expense_ratio": "0.6"}}
        self.assertTrue(expense_matches([fund], [source, platform], [old])[0]["verified_candidate_pair"])
        source["rows"].append(row | {"NSDL Scheme Code": "group-two"})
        self.assertFalse(expense_matches([fund], [source, platform], [old])[0]["verified_candidate_pair"])
        source["rows"] = [row | {"TER Date": "2"}]
        self.assertFalse(expense_matches([fund], [source, platform], [old])[0]["verified_candidate_pair"])

    def test_original_manifest_renderer_preserves_acquisitions_and_owned_sections(self):
        with fixture_root() as root:
            (root / "data").mkdir()
            (root / "docs/source-manifest").mkdir(parents=True)
            previous = {"source_id": "new-doc", "url": "https://assets-netstorage.growwmf.in/test.pdf", "kind": "scheme_document", "role": "facts", "authority": "Groww AMC",
                        "candidate_corpus": True, "citation_url": "https://assets-netstorage.growwmf.in/test.pdf", "selected_title": "New document", "candidate_group": "P1 official acquisition",
                        "latest_candidate_snapshot": "retained.bin", "acquisition_batches": ["labelled batch"], "attempts": [{"attempt_id": "immutable-fixture", "sha256": "hash-fixture"}]}
            (root / "data/source-manifest.json").write_text(json.dumps({"source_records": [previous]}))
            (root / "docs/source-manifest/README.md").write_text("# Source manifest\n\n## Submission inventory\n\nRetained owner text.\n\n## P1.1 acquisition\n\nRetained acquisition receipt.\n")
            source = lambda id, url: {"source_id": id, "url": url, "authority": "official fixture", "kind": "facts", "role": "facts", "status": "fetched"}
            fund_source = source("fund", "https://groww.in/fixture")
            nav_source = source("src_57b989fdfee7", "https://portal.amfiindia.com/spages/NAVAll.txt")
            faq_source = source("faq", "https://cms.mutualfundssahihai.com/SEBI-FAQs-fixture.pdf")
            datasets = {"source-manifest.json": {"sources": [fund_source, nav_source, faq_source]}, "followup-source-probes.json": {"sources": []},
                        "help-selected-followup.json": {"sources": []}, "kyc-pdf-evidence.json": {"sources": [], "records": [faq_source]}, "scheme-alias-probes.json": [],
                        "funds.json": [{"source_id": "fund", "scheme_name": "Labelled Fund", "source_url": "https://groww.in/fixture", "nav_date": "18-Dec-2026"}],
                        "help-articles-final.json": [], "official-education.json": []}
            with patch.object(rm, "ROOT", root), patch.object(rm, "DATA", root / "empty-research"), patch.object(rm, "read", side_effect=lambda name: copy.deepcopy(datasets[name])):
                rm.main()
                rm.main()
            result = json.loads((root / "data/source-manifest.json").read_text())
            acquired = next(s for s in result["source_records"] if s["source_id"] == "new-doc")
            self.assertEqual(acquired["latest_candidate_snapshot"], "retained.bin")
            self.assertEqual(len(acquired["attempts"]), 1)
            content = (root / "docs/source-manifest/README.md").read_text()
            self.assertIn("Retained owner text.", content)
            self.assertIn("Retained acquisition receipt.", content)


if __name__ == "__main__":
    unittest.main()
