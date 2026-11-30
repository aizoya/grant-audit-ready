import unittest

from ember_ledger.split import page_role, split_package


def pg(title, body="line items and amounts"):
    return f"Harbor Youth Services Inc.\n{title}\nFor the year ended June 30, 2026\n{body}"


class SplitTests(unittest.TestCase):
    PAGES = [
        pg("Independent Auditor's Report", "We have audited the accompanying financial statements. See the Schedule of Expenditures of Federal Awards."),
        pg("Statement of Financial Position"),
        pg("Statement of Activities"),
        "Notes continued with no heading, still the financial statements.",
        pg("Schedule of Expenditures of Federal Awards"),
        "Notes to the Schedule of Expenditures of Federal Awards\nBasis of presentation",
        pg("Independent Auditor's Report on Compliance for Each Major Federal Program"),
        pg("Schedule of Findings and Questioned Costs"),
        "Finding 2025-001 continued.",
    ]

    def test_heading_beats_body_mentions(self):
        self.assertEqual(page_role(self.PAGES[0]), "statements")  # mentions SEFA in body only
        self.assertEqual(page_role(self.PAGES[6]), "other")

    def test_split_assigns_sections_and_continues_headingless_pages(self):
        parts = split_package(self.PAGES)
        self.assertEqual(len(parts["statements"]), 4)
        self.assertEqual(len(parts["sefa"]), 1)       # the Notes page is not part of the schedule (real filings put notes after it)
        self.assertEqual(len(parts["prior"]), 2)      # compliance report page is not included anywhere
        self.assertNotIn("Compliance", " ".join(parts["prior"]).split("Schedule of Findings")[0])

    def test_missing_section_is_named_not_guessed(self):
        with self.assertRaises(ValueError) as cm:
            split_package([pg("Statement of Financial Position")])
        self.assertIn("schedule of expenditures", str(cm.exception))
        self.assertIn("separately", str(cm.exception))


if __name__ == "__main__":
    unittest.main()


class CombinedPdfTests(unittest.TestCase):
    def test_merged_sample_pdfs_run_through_the_api(self):
        import base64
        import io
        try:
            from pypdf import PdfReader, PdfWriter
        except ImportError:
            self.skipTest("pypdf not installed")
        from ember_ledger.fakes import RegexAdapter
        from ember_ledger.webapi import handle_check
        w = PdfWriter()
        for n in ("statements", "sefa", "prior"):
            for page in PdfReader(f"public/samples/text-{n}.pdf").pages:
                w.add_page(page)
        buf = io.BytesIO()
        w.write(buf)
        status, body = handle_check({"package": base64.b64encode(buf.getvalue()).decode()}, env={}, ip="split-test",
                                    adapter_factory=lambda led: RegexAdapter(led))
        self.assertEqual(status, 200)
        self.assertEqual({f["code"] for f in body["report"]["findings"]}, {"sefa_total", "sefa_vs_statements"})


class RealWorldLayoutTests(unittest.TestCase):
    def test_notes_to_sefa_is_not_the_schedule(self):
        from ember_ledger.split import page_role
        self.assertEqual(page_role("25\nOrg Inc.\nNotes to Schedule of Expenditures of Federal Awards\nNote A"), "other")

    def test_table_with_title_in_footer_is_recognised(self):
        from ember_ledger.split import page_role
        page = ("Federal CFDA Total Federal \nFederal Grantor Program Number Expenditures\nHead Start 93.600 703,646\n"
                "Community Services Block Grant 93.569 47,395\nTotal 750,000\n24\nOrg Inc.\nSchedule of Expenditures of Federal Awards")
        self.assertEqual(page_role(page), "sefa")

    def test_garbled_text_layer_gives_a_clear_message(self):
        from ember_ledger.split import split_package
        noise = ("O co co (o co .0 ri co o\n" * 20) + "T\nrn o\nE\nco Z\n"
        with self.assertRaises(ValueError) as cm:
            split_package([noise])
        self.assertIn("no readable text layer", str(cm.exception))


class CorrectiveActionTests(unittest.TestCase):
    def test_corrective_action_plan_stays_with_findings(self):
        pages = ["Schedule of Expenditures of Federal Awards\n93.569 100", "Statement of Activities\nrevenue",
                 "Schedule of Findings and Questioned Costs\n2024-001 condition", "CORRECTIVE ACTION PLAN (UNAUDITED)\n2024-001 we will fix it"]
        parts = split_package(pages)
        self.assertEqual(len(parts["prior"]), 2)


# --- real-filing patterns found by running 26 public FAC reports (Nov 30 2026) ---
def _table(n=5):
    rows = "\n".join(f"Program {i} 93.{600 + i} 12-3 ${(i + 1) * 100_000:,}" for i in range(n))
    return "Federal Agency\n(Pass-Through Agency)\nFederal Program\nALN\nNumber\nExpenditures\n" + rows


def test_title_below_a_see_notes_footer_is_found():
    from ember_ledger.split import page_role
    page = "See notes to the financial statements.\n12\nHomebase\n(a nonprofit)\nSchedule of Expenditures of Federal Awards\nrow"
    assert page_role(page) == "sefa"


def test_state_and_federal_title_is_found():
    from ember_ledger.split import page_role
    assert page_role("TOWN\nSCHEDULE OF EXPENDITURES OF FEDERAL AND STATE AWARDS\nFor The Year Ended June 30") == "sefa"


def test_award_table_without_its_title_is_found_after_statements():
    from ember_ledger.split import page_role
    assert page_role(_table(), current="statements") == "sefa"


def test_auditor_paragraph_naming_the_schedule_is_not_the_schedule():
    from ember_ledger.split import page_role
    page = "Report on Supplementary Information\nOur audit was conducted for forming an opinion.\nThe accompanying schedule of expenditures of federal awards is presented for purposes of additional analysis"
    assert page_role(page) != "sefa"


def test_findings_page_with_award_numbers_is_not_a_table():
    from ember_ledger.split import page_role
    page = "Schedule of Findings and Questioned Costs\nFederal program 93.600 Head Start\n" + "Finding 2024-001 93.601 ok\n" * 5
    assert page_role(page, current="prior") == "prior"


def test_long_statements_keep_the_opinion_and_primary_statements_and_drop_notes():
    from ember_ledger.split import trim_statements, MAX_PART_PAGES
    pages = ["Independent Auditor's Report\nopinion text " * 3, "Statement of Activities\nrevenue 1,000"]
    pages += ["Notes to Financial Statements\nnote text " + "x" * 3000] * 60
    out = trim_statements(pages)
    assert len(out) == 2 and "Statement of Activities" in out[1] and len(out) <= MAX_PART_PAGES


def test_short_statements_are_left_alone():
    from ember_ledger.split import trim_statements
    pages = ["Statement of Activities\nrevenue", "Notes to Financial Statements\nnote"]
    assert trim_statements(pages) == pages
