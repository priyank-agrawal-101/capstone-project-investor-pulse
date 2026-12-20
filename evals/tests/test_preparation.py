"""Offline P1.2 controls using labelled HTML/PDF/table fixtures and saved public bytes."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from candidate_extraction import html_blocks, pdf_blocks
from candidate_normalization import (conflicts, decimal_value, document_dates, document_schemes, expense_facts,
                                     fact, identities, liquid_ladder, platform_facts, quality_reasons)
from research_prepare_p1 import load_inputs, passage, snapshot, validate

FUND = {"search_id": "groww-test-fund-direct-growth", "house": "Groww", "isin": "fixture-isin", "direct_scheme_code": "123", "scheme_name": "Groww Test Fund Direct Growth", "expense_effective_date": "2026-12-17"}
IDENTITY = {"scheme_id": FUND["search_id"], "amc": "Groww", "scheme_code": "123", "isin": "fixture-isin", "name": FUND["scheme_name"], "aliases": [FUND["scheme_name"]], "verification": "unique_code_isin_plan"}
SOURCE = snapshot({"source_id": "fixture-source", "url": "https://groww.in/fixture", "sha256": "labelled-hash", "checked_at": "2026-12-20", "kind": "expense_disclosure"})


def help_html(answer):
    props = {"props": {"pageProps": {"initialLandingData": [{"questionTitle": "Labelled SIP fixture", "answerHtml": answer, "active": True}]}}}
    return ('<html><title>Help</title><nav>Repeated navigation</nav><script id="__NEXT_DATA__">' + json.dumps(props) + '</script></html>').encode()


class PreparationTests(unittest.TestCase):
    def test_saved_liquid_sid_has_dated_complete_day_seven_and_footnote_location(self):
        records = json.loads((ROOT / "data/acquisition/p1-20261220-verified/candidate-records.json").read_text())
        sid = next(r for r in records if r.get("source_id") == "src_60412ce58d83")
        result = pdf_blocks((ROOT / sid["snapshot_path"]).read_bytes(), sid | {"kind": "scheme_document"}, [6])
        block = next(b for b in result["blocks"] if b["location"]["pdf_pages"][0] == 6)
        self.assertEqual(document_dates(result["all_text"])["document_date"], "2026-10-30")
        self.assertEqual(liquid_ladder(block["raw_pages"][0]["text"])[-1]["rate"], "0.0000")
        self.assertEqual(block["location"]["pdf_pages"], [6, 7])
        self.assertIn("subscription", block["text"].lower())

    def test_saved_sebi_circular_has_own_issue_date_and_exact_page_reference(self):
        records = json.loads((ROOT / "data/acquisition/p1-20261220-verified/candidate-records.json").read_text())
        circular = next(r for r in records if r.get("source_id") == "src_1d23791d2045")
        result = pdf_blocks((ROOT / circular["snapshot_path"]).read_bytes(), circular | {"kind": "official_pdf"}, [1])
        self.assertEqual(document_dates(result["all_text"])["document_date"], "2026-02-26")
        self.assertEqual(result["blocks"][0]["location"]["pdf_pages"], [1])
        self.assertIn("Categorization", result["blocks"][0]["text"])

    def test_help_retains_ordered_steps_qualification_links_and_location(self):
        answer = '<h2 id="steps">Cancel SIP</h2><p>Use the official app to manage the selected SIP.</p><ol><li>Open the SIP dashboard.</li><li>Select the SIP and cancel.</li></ol><p>Note: An already scheduled instalment may still be processed. <a href="/help/fixture">Read the conditions</a>.</p>'
        result = html_blocks(help_html(answer), {"url": SOURCE["url"], "kind": "help_article"})
        block = result["blocks"][0]
        self.assertIn("1. Open", block["text"])
        self.assertIn("2. Select", block["text"])
        self.assertIn("already scheduled", block["text"])
        self.assertEqual(block["heading_ancestry"], ["Cancel SIP"])
        self.assertEqual(block["location"]["anchor"], "steps")
        self.assertEqual(block["links"][0]["url"], "https://groww.in/help/fixture")
        self.assertNotIn("navigation", block["text"])

    def test_plain_html_containers_keep_prerequisites_and_qualifications_in_order(self):
        answer = '<div>Before starting, have a valid mandate.</div><ol><li>Open SIP settings.</li><li>Choose the amount.</li></ol><div><strong>Note:</strong> An existing instalment may still be processed. <a href="/help/conditions">Check qualifications</a></div>'
        block = html_blocks(help_html(answer), {"url": SOURCE["url"], "kind": "help_article"})["blocks"][0]
        self.assertLess(block["text"].index("Before starting"), block["text"].index("1. Open"))
        self.assertGreater(block["text"].index("existing instalment"), block["text"].index("2. Choose"))
        self.assertEqual(block["links"][0]["url"], "https://groww.in/help/conditions")

    def test_all_captured_help_answers_retain_original_answer_words(self):
        records = json.loads((ROOT / "data/acquisition/p1-20261220-verified/candidate-records.json").read_text())
        import re
        words = lambda text: set(re.findall(r"[a-z0-9]+", text.lower()))
        for record in records:
            if record.get("kind") != "help_article":
                continue
            with self.subTest(source=record["source_id"]):
                extracted = html_blocks((ROOT / record["snapshot_path"]).read_bytes(), record)
                text = " ".join(block["text"] for block in extracted["blocks"])
                self.assertFalse(words(record["text"]) - words(text))

    def test_answer_shell_and_official_error_are_rejected(self):
        source = {"url": SOURCE["url"], "kind": "help_article"}
        self.assertEqual(html_blocks(b"<html><body><nav>Help</nav></body></html>", source)["reason"], "answer_unavailable")
        self.assertEqual(html_blocks(b"<html><title>404 Not Found</title></html>", source)["reason"], "blocked_shell")

    def test_html_table_keeps_headers_units_and_footnote_in_one_block(self):
        html = b'<html><main><h1>Charges</h1><table><tr><th>Holding days</th><th>Rate (%)</th></tr><tr><td>7</td><td>0.0000</td></tr></table><p>* Applies to the redemption amount for the stated plan.</p></main><footer>Footer fixture</footer></html>'
        block = html_blocks(html, {"url": SOURCE["url"], "kind": "official_education"})["blocks"][0]
        self.assertEqual(block["tables"][0]["headers"], ["Holding days", "Rate (%)"])
        self.assertIn("redemption amount", block["text"])
        self.assertNotIn("Footer", block["text"])

    def test_pdf_continuation_and_table_layout_are_retained(self):
        class Page:
            def __init__(self, text):
                self.text = text
            def extract_text(self, **kwargs):
                return self.text
        pages = [Page("XI. Load Structure\nExit load: Day 1 through Day 7. Complete labelled table %"), Page("* Load applies to redemptions of units from the stated allotment date.\nAll qualifications retained.")]
        reader = type("PDF", (), {"pages": pages, "is_encrypted": False})()
        with patch("candidate_extraction.PdfReader", return_value=reader):
            result = pdf_blocks(b"%PDF-labelled", {"kind": "scheme_document", "title": "Fixture SID"}, [1])
        block = result["blocks"][0]
        self.assertEqual(block["location"]["pdf_pages"], [1, 2])
        self.assertIn("allotment", block["text"])
        self.assertIn("Day 7", block["table_layout"])
        self.assertEqual(block["raw_pages"][1]["pdf_page"], 2)

    def test_image_only_pdf_does_not_become_passage(self):
        page = type("Page", (), {"extract_text": lambda self: ""})()
        reader = type("PDF", (), {"pages": [page], "is_encrypted": False})()
        with patch("candidate_extraction.PdfReader", return_value=reader):
            result = pdf_blocks(b"%PDF-labelled", {"kind": "official_pdf"}, [1])
        self.assertEqual(result["reason"], "ocr_required")
        self.assertEqual(result["blocks"], [])

    def test_document_date_does_not_borrow_historical_circular_or_fetch_date(self):
        text = "The rules cite a circular dated March 20, 2026. This Scheme Information Document is dated October 30, 2026."
        self.assertEqual(document_dates(text)["document_date"], "2026-10-30")
        self.assertIsNone(document_dates("Historical circular dated March 20, 2026.")["document_date"])
        dates = document_dates("Date: May 11, 2026. With effect from Monday, May 18, 2026.")
        self.assertEqual(dates["document_date"], "2026-05-11")
        self.assertEqual(dates["effective_dates"], ["2026-05-18"])

    def test_document_conflicting_issue_dates_remain_unresolved(self):
        dates = document_dates("Date: October 30, 2026. Date: November 30, 2026.")
        self.assertIsNone(dates["document_date"])

    def test_document_issue_date_is_not_invented_financial_effective_date(self):
        item = fact(IDENTITY, SOURCE, "exit_load", [{"holding_day": 7, "rate": "0.0000"}], "percent", {"pdf_pages": [6, 7]},
                    basis="document load structure", effective_date="2026-10-30")
        self.assertIsNone(item["effective_date"])
        self.assertEqual(item["document_date"], "2026-10-30")
        self.assertEqual(item["date_basis"], "document_issue")

    def test_renamed_urls_do_not_expand_roster_and_regular_plan_is_rejected(self):
        fields = {"isin": FUND["isin"], "direct_scheme_code": "123", "plan_type": "Direct", "scheme_type": "Growth"}
        record = {"kind": "fund_snapshot", "scheme_ids": [FUND["search_id"]], "source_id": "fixture", "fields": fields, "title": "Groww Renamed Fund", "url": "https://groww.in/old", "canonical_url": "https://groww.in/new"}
        rows, gaps = identities([FUND], [record])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["urls"], ["https://groww.in/new", "https://groww.in/old"])
        self.assertIn("Groww Renamed Fund", rows[0]["aliases"])
        record["fields"]["plan_type"] = "Regular"
        rows, gaps = identities([FUND], [record])
        self.assertEqual(rows[0]["verification"], "ambiguous_or_missing")
        self.assertEqual(gaps[0]["reason"], "identity_or_plan_mismatch")

    def test_duplicate_code_isin_and_aliases_are_ambiguous(self):
        other = FUND | {"search_id": "fixture-second"}
        rows, gaps = identities([FUND, other], [])
        self.assertTrue(all(r["verification"] == "ambiguous_or_missing" for r in rows))
        self.assertEqual(gaps[0]["reason"], "ambiguous_alias")

    def test_addendum_scope_uses_mentioned_scheme_not_catalog_roster(self):
        other = IDENTITY | {"scheme_id": "other", "name": "Groww Other Fund Direct Growth"}
        self.assertEqual(document_schemes("Notice: Groww Test Fund is amended.", [IDENTITY, other]), [IDENTITY["scheme_id"]])
        self.assertEqual(document_schemes("A general folio facility applies.", [IDENTITY, other]), [])

    def test_unavailable_mode_missing_lock_in_and_decimal_precision(self):
        record = {"kind": "fund_snapshot", "fields": {"lumpsum_allowed": False, "min_investment_amount": 0, "min_sip_investment": None, "lock_in": {"years": None}}}
        facts = {f["field"]: f for f in platform_facts(IDENTITY, record, SOURCE)}
        self.assertIsNone(facts["minimum_lumpsum"]["value"])
        self.assertEqual(facts["minimum_lumpsum"]["availability"], "unavailable")
        self.assertIsNone(facts["lock_in"]["value"])
        self.assertIsNone(facts["minimum_sip"]["value"])
        self.assertEqual(decimal_value("0.0000"), "0.0000")
        for value in (None, True, "NaN", "Infinity", -1):
            self.assertIsNone(decimal_value(value))

    def expense_fixture(self):
        row = {"Scheme Name": "Groww Test Fund", "NSDL Scheme Code": "fixture-group", "TER Date": "46373", "Direct Plan - Base Expense Ratio (BER) (%)": "0.50", "Direct Plan - Total TER (%)": "0.60"}
        expense = {"kind": "expense_disclosure", "source_id": "expense", "url": "https://www.amfiindia.com/api?MF_ID=63&excel=true", "rows": [row]}
        platform = {"kind": "fund_snapshot", "scheme_ids": [FUND["search_id"]], "fields": {"base_expense_ratio": "0.5", "expense_ratio": "0.6", "plan_type": "Direct", "scheme_type": "Growth", "isin": FUND["isin"], "direct_scheme_code": "123"}, "expense_history": [{"as_on_date": "2026-12-17"}]}
        return expense, platform

    def test_expenses_keep_labels_date_and_human_citation_separate(self):
        expense, platform = self.expense_fixture()
        facts = expense_facts(IDENTITY, FUND, [expense, platform], {"expense": SOURCE}, [])
        self.assertEqual([f["basis"] for f in facts], ["BER", "TER"])
        self.assertEqual([f["value"] for f in facts], ["0.50", "0.60"])
        self.assertTrue(all(f["effective_date"] == "2026-12-17" and f["disposition"] == "reviewable" for f in facts))
        self.assertFalse(facts[0]["conditions"]["direct_isin_key"])

    def test_expenses_reject_duplicate_groups_dates_regular_labels_and_values(self):
        expense, platform = self.expense_fixture()
        variants = [expense | {"rows": expense["rows"] * 2}, expense | {"rows": [expense["rows"][0], expense["rows"][0] | {"NSDL Scheme Code": "other"}]},
                    expense | {"rows": [expense["rows"][0] | {"TER Date": "46372"}]},
                    expense | {"rows": [{k.replace("Direct Plan", "Regular Plan"): v for k, v in expense["rows"][0].items()}]},
                    expense | {"rows": [expense["rows"][0] | {"Direct Plan - Total TER (%)": "0.70"}]}]
        for variant in variants:
            with self.subTest(variant=variant):
                facts = expense_facts(IDENTITY, FUND, [variant, platform], {"expense": SOURCE}, [])
                self.assertTrue(any(f["disposition"] != "reviewable" for f in facts))

    def test_expenses_reject_platform_regular_plan_and_alias_collision(self):
        expense, platform = self.expense_fixture()
        platform["fields"]["plan_type"] = "Regular"
        facts = expense_facts(IDENTITY, FUND, [expense, platform], {"expense": SOURCE}, [])
        self.assertTrue(all(f["basis"] == "unverified" for f in facts))
        expense, platform = self.expense_fixture()
        facts = expense_facts(IDENTITY | {"ambiguous_aliases": ["fixture"]}, FUND, [expense, platform], {"expense": SOURCE}, [])
        self.assertTrue(all("ambiguous_expense_name_alias" in f["quality_reasons"] for f in facts))

    def test_complete_liquid_ladder_and_missing_boundary(self):
        text = "Exit Load: Day 1 Day 2 Day 3 Day 4 Day 5 Day 6 Day 7\n0.00\n70% 0.0065% 0.0060% 0.0055% 0.0050% 0.0045% 0.0000%"
        self.assertEqual(liquid_ladder(text)[-1]["rate"], "0.0000")
        self.assertIsNone(liquid_ladder(text.replace(" Day 7", "")))
        identity = IDENTITY | {"scheme_id": "groww-liquid-fund-direct-growth"}
        record = {"kind": "fund_snapshot", "fields": {"exit_load": "0.0070% within 1 day, 0.0045% within 6 days."}}
        item = next(f for f in platform_facts(identity, record, SOURCE) if f["field"] == "exit_load")
        self.assertEqual(item["disposition"], "quarantined")

    def test_quality_quarantine_and_oversize_block_are_never_truncated(self):
        self.assertIn("placeholder_gst", quality_reasons("GST is XX%", "education"))
        self.assertIn("excluded_research_metadata", quality_reasons("category_info tax helper nfo_risk", "scheme_terms"))
        block = {"text": "Complete condition " * 1200, "heading_ancestry": ["Fixture"], "location": {"format": "html", "section": 1}}
        item = passage(block, SOURCE, "education", [], {}, [])
        self.assertEqual(item["text"], block["text"])
        self.assertEqual(item["disposition"], "quarantined")
        self.assertEqual(item["passage_id"], passage(block, SOURCE, "education", [], {}, [])["passage_id"])

    def test_conflicts_are_quarantined_without_collapsing_different_bases(self):
        a = fact(IDENTITY, SOURCE, "ber", "0.50", "percent", {"row": 2}, basis="BER", effective_date="2026-12-17")
        b = fact(IDENTITY, SOURCE, "ber", "0.60", "percent", {"row": 3}, basis="BER", effective_date="2026-12-17")
        c = fact(IDENTITY, SOURCE, "ter", "0.60", "percent", {"row": 3}, basis="TER", effective_date="2026-12-17")
        self.assertEqual(len(conflicts([a, b, c])), 1)
        self.assertEqual(a["disposition"], "quarantined")
        self.assertEqual(c["disposition"], "reviewable")

    def test_snapshot_and_derivative_tampering_are_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = root / "data/acquisition/fixture"
            batch.mkdir(parents=True)
            body = root / "labelled.bin"
            body.write_bytes(b"labelled official fixture")
            source = {"source_id": "fixture", "snapshot_path": "labelled.bin", "sha256": hashlib.sha256(body.read_bytes()).hexdigest()}
            records = batch / "candidate-records.json"
            records.write_text("[]")
            (batch / "sources.json").write_text(json.dumps([source]))
            (batch / "receipt.json").write_text(json.dumps({"batches": ["fixture"], "outputs": {"candidate-records.json": hashlib.sha256(records.read_bytes()).hexdigest()}}))
            self.assertEqual(len(load_inputs(root, "fixture")[0]), 1)
            body.write_bytes(b"tampered fixture")
            with self.assertRaisesRegex(ValueError, "snapshot_hash"):
                load_inputs(root, "fixture")
            records.write_text("[{}]")
            with self.assertRaisesRegex(ValueError, "candidate_record_hash"):
                load_inputs(root, "fixture")

    def test_referential_integrity_pending_and_roster_are_enforced(self):
        item = fact(IDENTITY, SOURCE, "nav", "25.1234", "INR", {"row": 2})
        result = {"sources": [SOURCE], "identities": [IDENTITY], "facts": [item], "passages": []}
        validate(result)
        item["source_id"] = "missing"
        with self.assertRaisesRegex(ValueError, "provenance"):
            validate(result)


if __name__ == "__main__":
    unittest.main()
