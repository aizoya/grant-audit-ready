"""Deterministic orchestrator. The model only EXTRACTS (with exact quotes);
rules, arithmetic and verification are code. Findings without verified quotes are dropped."""
from __future__ import annotations

import re

import json
from datetime import date

from . import checks
from .ledger import Ledger
from .schemas import (PRIOR_AUDIT_SCHEMA, SEFA_SCHEMA, STATEMENTS_SCHEMA, Report, ReportFinding)
from .scanned import confirmed
from .verifier import Evidence, verify_quote

RULES_PREFIX = (  # stable, cached prefix: rules first, volatile document last
    "You extract values from grant audit documents. Copy quotes verbatim. "
    "Return only JSON matching the schema. Do not compute or judge."
)


def _doc_text(pages: list[str]) -> str:
    return "\n\n".join(f"[page {i}]\n{p}" for i, p in enumerate(pages, 1))


def _ev(doc: str, pages, quote: str, out: list[dict]) -> bool:
    r = verify_quote(pages, Evidence(quote))
    if r.ok:
        out.append({"doc": doc, "page": r.page, "quote": quote})
    return r.ok


ALN_RE = re.compile(r"\b\d{2}\.(?:\d{3}|[A-Z]\d{2}|U\d{2})\b")


SUBTOTAL_RE = re.compile(r"^\s*(sub-?\s*total|total)\b", re.I)


def split_subtotals(rows: list[dict]) -> tuple[list[dict], int]:
    """Separates subtotal/total lines from program rows, judged by the program name or the start of the quote."""
    keep = [r for r in rows if not (SUBTOTAL_RE.match(r.get("program") or "") or SUBTOTAL_RE.match(r.get("quote") or ""))]
    return keep, len(rows) - len(keep)


PER_PAGE_ROWS = 25
# The audit-required sentence must be about the audit requirement itself. Oakland FY2025: the model quoted a
# note saying the Port's expenditures "are not included in the SEFA" and read it as "audit not required".
# The statements figure must come from a line about federal revenue, with the amount printed in it. Oakland FY2025
# (live, Dec 1): the model quoted the "TOTAL GOVERNMENTAL ACTIVITIES" row of a statement in thousands (all grants,
# not federal only), which produced a false mismatch. Without such a line the comparison is skipped and counted.
FEDERAL_REV_RE = re.compile(r"\bfederal\b", re.I)
AUDIT_REQ_RE = re.compile(r"single audit|audit\s+(is|was|is not|was not)\s+(not\s+)?required|subject to .{0,40}audit", re.I)


def amount_in_quote(amount: int, quote: str) -> bool:
    """True if the whole-dollar amount is printed in the quote (with or without thousands separators)."""
    if amount == 0:
        return True
    digits = re.sub(r"[^0-9]", " ", quote or "")
    flat = re.sub(r"(?<=\d)[,\s](?=\d{3}\b)", "", quote or "")
    return str(amount) in re.findall(r"\d+", flat) or f"{amount:,}" in (quote or "") or str(amount) in digits.split()


def merge_sefa_pages(parts: list[dict]) -> dict:
    """Merges per-page SEFA reads: all rows in page order; the grand total is the largest stated total
    that came with a quote (agency subtotals are smaller); dates and the audit-required statement come
    from the first page that has them."""
    out = {"rows": [r for p in parts for r in p.get("rows", [])], "stated_total": 0, "stated_total_quote": ""}
    for p in parts:
        if (p.get("stated_total_quote") or "").strip() and p.get("stated_total", 0) > out["stated_total"]:
            out["stated_total"], out["stated_total_quote"] = p["stated_total"], p["stated_total_quote"]
    for key in ("fiscal_year_start", "fiscal_year_end"):
        out[key] = next((p[key] for p in parts if p.get(key)), "")
    stated = next((p for p in parts if (p.get("audit_required_quote") or "").strip()), None)
    if stated is not None:
        out["audit_required_statement"], out["audit_required_quote"] = stated.get("audit_required_statement"), stated["audit_required_quote"]
    return out


def page_output_budget(page_text: str) -> int:
    """Per-page SEFA read: real rows quote a full printed line (grant numbers, four amount columns), so
    allow ~160 output tokens per row. Oakland FY2025 page reads overran 2,840 tokens."""
    rows = len(ALN_RE.findall(page_text))
    return max(3000, min(14000, 800 + 160 * rows))


def sefa_output_budget(text: str) -> int:
    """Output-token cap for the SEFA read, scaled to the number of program rows (one listing number per row)."""
    rows = len(ALN_RE.findall(text))
    return max(2000, min(14000, 600 + 80 * rows))


def run(adapter, ledger: Ledger, docs: dict[str, list[str]], effort: str = "minimal",
        confirm: dict[str, list[str]] | None = None) -> Report:
    """confirm: optional second-read pages for scanned documents (slot -> pages). A quote on a scanned
    document must also match numerically on the second read, or the finding is dropped."""
    unconfirmed = [0]

    def _ev(doc, pages, quote, out):
        r = verify_quote(pages, Evidence(quote))
        if r.ok and confirm and doc in confirm:
            b = confirm[doc]
            if not (r.page and r.page <= len(b) and confirmed(quote, b[r.page - 1])):
                unconfirmed[0] += 1
                return False
        if r.ok:
            out.append({"doc": doc, "page": r.page, "quote": quote})
        return r.ok

    sefa_text, fs_text, prior_text = _doc_text(docs["sefa"]), _doc_text(docs["statements"]), _doc_text(docs["prior"])
    # Real awards schedules can list 100+ programs; each row costs ~70 output tokens with its quote.
    # A fixed 2,000-token cap truncated the JSON on the City of Oakland FY2025 SEFA (110 rows).
    sefa_out = sefa_output_budget(sefa_text)
    prior_out = max(2000, min(6000, len(prior_text) // 3))
    # A long schedule (Oakland FY2025: ~70 programs over 4 pages) read in one call came back incomplete on
    # some runs (about 20 rows). Long schedules are read one page per call and merged in code.
    per_page = len(docs["sefa"]) > 1 and len(ALN_RE.findall(sefa_text)) > PER_PAGE_ROWS
    if per_page:
        sefa_jobs = [("extract_sefa", f"[page {i}]\n{p}", SEFA_SCHEMA, page_output_budget(p))
                     for i, p in enumerate(docs["sefa"], 1)]
    else:
        sefa_jobs = [("extract_sefa", sefa_text, SEFA_SCHEMA, sefa_out)]
    jobs = sefa_jobs + [("extract_statements", fs_text, STATEMENTS_SCHEMA, 800),
                        ("extract_prior", prior_text, PRIOR_AUDIT_SCHEMA, prior_out)]
    # The reads are independent, so they run at the same time (the ledger is thread-safe).
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=min(8, len(jobs))) as pool:
        futs = [pool.submit(adapter.complete, label, RULES_PREFIX, text, schema, effort, out)
                for label, text, schema, out in jobs]
        results = [f.result() for f in futs]
    *sefa_parts, fs, prior = results
    if per_page:
        # A page read that returns far fewer rows than the page has listing numbers is read once more.
        retry = [i for i, part in enumerate(sefa_parts)
                 if len(ALN_RE.findall(docs["sefa"][i])) >= 3
                 and len(part.get("rows", [])) < 0.8 * len(ALN_RE.findall(docs["sefa"][i]))]
        if retry:
            with ThreadPoolExecutor(max_workers=len(retry)) as pool:
                again = {i: pool.submit(adapter.complete, "extract_sefa_retry", RULES_PREFIX, sefa_jobs[i][1],
                                        SEFA_SCHEMA, effort, sefa_jobs[i][3]) for i in retry}
                for i, fut in again.items():
                    got = fut.result()
                    if len(got.get("rows", [])) > len(sefa_parts[i].get("rows", [])):
                        sefa_parts[i] = got
    sefa = merge_sefa_pages(sefa_parts) if per_page else sefa_parts[0]

    # Real schedules print subtotal and agency-total lines between programs. If the read returns them as
    # rows, the sum double-counts (Oakland FY2025: $138.6M summed vs $74.5M stated). Code drops them,
    # deterministically, and the report says how many it set aside.
    sefa["rows"], subtotal_rows = split_subtotals(sefa["rows"])

    findings: list[ReportFinding] = []
    passed: list[str] = []
    dropped = 0

    # 1. SEFA internal total
    amounts = [r["expended"] for r in sefa["rows"]]
    c = checks.check_sefa_total(amounts, sefa["stated_total"])
    if c.passed:
        passed.append(c.name)
    else:
        ev: list[dict] = []
        ok = _ev("sefa", docs["sefa"], sefa["stated_total_quote"], ev)
        for r in sefa["rows"]:
            ok &= _ev("sefa", docs["sefa"], r["quote"], ev)
        # Every amount in the sum must be printed in its own quoted line, or the mismatch may be a misread.
        ok &= all(amount_in_quote(r["expended"], r["quote"]) for r in sefa["rows"])
        ok &= amount_in_quote(sefa["stated_total"], sefa["stated_total_quote"])
        if ok:
            findings.append(ReportFinding("sefa_total", "likely", c.detail, ev))
        else:
            dropped += 1

    # 2. SEFA vs statements
    c = checks.check_sefa_vs_statements(sefa["stated_total"], fs["federal_revenue"])
    fq = fs.get("federal_revenue_quote") or ""
    if not (FEDERAL_REV_RE.search(fq) and amount_in_quote(fs["federal_revenue"], fq)):
        dropped += 1
    elif c.passed:
        passed.append(c.name)
    else:
        ev = []
        ok = _ev("sefa", docs["sefa"], sefa["stated_total_quote"], ev) & _ev("statements", docs["statements"], fs["federal_revenue_quote"], ev)
        if ok:
            findings.append(ReportFinding("sefa_vs_statements", "review", c.detail, ev))
        else:
            dropped += 1

    # 3. Threshold statement (needs fiscal year start)
    # Only when the schedule actually says whether an audit is required (a quote), not a filled-in default.
    if (sefa.get("fiscal_year_start") and sefa.get("audit_required_statement") is not None
            and AUDIT_REQ_RE.search(sefa.get("audit_required_quote") or "")):
        c = checks.check_threshold(date.fromisoformat(sefa["fiscal_year_start"]), sefa["stated_total"], sefa["audit_required_statement"])
        if c.passed:
            passed.append(c.name)
        else:
            ev = []
            if _ev("sefa", docs["sefa"], sefa.get("audit_required_quote", ""), ev):
                findings.append(ReportFinding("threshold_applicability", "likely", c.detail, ev))
            else:
                dropped += 1

    # 3b. ALN vs program name (reference list)
    for r in sefa["rows"]:
        c = checks.check_aln_program(r["program"], r["assistance_listing"])
        if c.passed:
            passed.append(f"aln_{r['assistance_listing']}")
        else:
            ev = []
            if _ev("sefa", docs["sefa"], r["quote"], ev):
                findings.append(ReportFinding("aln_program_match", "review", c.detail, ev))
            else:
                dropped += 1

    # 3c. Auditor report date vs fiscal year
    if fs.get("auditor_report_date") and sefa.get("fiscal_year_end"):
        c = checks.check_report_date(date.fromisoformat(sefa["fiscal_year_end"]), date.fromisoformat(fs["auditor_report_date"]))
        if c.passed:
            passed.append(c.name)
        else:
            ev = []
            if _ev("statements", docs["statements"], fs.get("auditor_report_quote", ""), ev):
                findings.append(ReportFinding("auditor_report_date", "review", c.detail, ev))
            else:
                dropped += 1

    # 3d. SEFA period vs financial statements period
    if fs.get("statements_year_end") and sefa.get("fiscal_year_end"):
        c = checks.check_period_match(date.fromisoformat(sefa["fiscal_year_end"]), date.fromisoformat(fs["statements_year_end"]))
        if c.passed:
            passed.append(c.name)
        else:
            ev = []
            if _ev("statements", docs["statements"], fs.get("statements_year_end_quote", ""), ev):
                findings.append(ReportFinding("period_mismatch", "review", c.detail, ev))
            else:
                dropped += 1

    # 4. Prior-year findings with no response text anywhere in this year's pack
    pack = " ".join(" ".join(p) for p in docs.values()).lower()
    for f in prior["findings"]:
        import re as _re
        m = _re.search(r"\d{4}-\d{2,}", f["reference"]) or _re.search(r"\d{4}-\d{2,}", f["quote"])
        if not m:
            passed.append("prior_finding_unreferenced_not_checked")  # no finding number to track: do not guess
            continue
        ref = m.group().lower()
        if pack.count(ref) <= 1:  # appears only where it was reported
            ev = []
            if _ev("prior", docs["prior"], f["quote"], ev):
                findings.append(ReportFinding("prior_finding_no_followup", "review",
                                              f"Prior finding {f['reference']} has no corrective-action or follow-up text in the pack.", ev))
            else:
                dropped += 1
        else:
            passed.append(f"prior_finding_{f['reference']}_referenced")

    ledger.mark_verified(len(findings))
    return Report(findings, passed, dropped, round(ledger.spent, 6), ledger.cost_per_verified_result,
                  unconfirmed_by_second_read=unconfirmed[0], subtotal_rows_set_aside=subtotal_rows)
