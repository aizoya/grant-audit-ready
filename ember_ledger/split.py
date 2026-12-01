"""Split one combined audit report into the three documents the checks need.

Real Single Audit reports are one PDF. This finds the section each page belongs to from its heading, by plain
keyword rules (no model call, no cost). A page with no heading continues the section before it. Pages that
belong to other sections (compliance reports and so on) end the current section so they do not leak in.
If a section cannot be found we say which one, and never guess."""
from __future__ import annotations

import re

# Checked in this order. The first match in the top of the page wins.
_RULES = [
    ("other", ["notes to schedule of expenditures", "notes to the schedule of expenditures", "notes to the schedules of expenditures"]),
    ("sefa", ["schedule of expenditures of federal awards", "schedules of expenditures of federal awards",
              "schedule of expenditures of federal and state awards", "schedule of expenditures of state and federal awards",
              "schedule of expenditures of federal and state financial assistance"]),
    ("prior", ["schedule of findings", "prior year findings", "prior audit findings", "prior year audit findings", "summary schedule of prior audit findings", "schedule of prior audit findings",
               "schedule of findings and questioned costs", "status of prior audit findings",
               "corrective action plan"]),
    ("other", ["report on compliance for each major", "report on internal control over financial reporting and on compliance",
               "independent auditor's report on compliance",
               "independent auditors' report on compliance"]),
    ("statements", ["statement of financial position", "statements of financial position",
                    "statement of activities", "statements of activities", "statement of net position",
                    "statements of net position", "statement of revenues", "statements of revenues",
                    "statement of cash flows", "statements of cash flows", "balance sheet",
                    "notes to financial statements", "notes to the financial statements",
                    "independent auditor's report", "independent auditors' report", "independent auditor’s report"]),
]
HEAD_LINES = 3  # only the first non-empty lines (organization, title, period) count as the heading


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().replace("’", "'")).strip()


_ALN = re.compile(r"\b\d{2}\.\d{3}\b")


def _garbled(text: str) -> bool:
    """A rotated or scanned table can have a text layer that is noise. Real words are mostly 3+ letters."""
    words = re.findall(r"[A-Za-z]+", text)
    if len(text.strip()) < 200:
        return False
    return sum(1 for w in words if len(w) >= 3) / max(len(words), 1) < 0.55


_NARRATIVE = re.compile(r"\b(accompanying|we have audited|our audit|is presented for|was conducted|we conducted|in our opinion)\b")
_ALN_HEADER = ("assistance listing", "listing", "cfda", "al no", "aln", "federal grantor", "federal agency",
               "pass-through", "pass through")
_SEE_NOTES = re.compile(r"^\s*see\b.*\bnotes?\b", re.I)


def _title_line_marker(lines: list[str]) -> bool:
    """The schedule title can sit below a page header, a footer note or a drop-cap fragment, so look a little
    further down (6 lines) but only at short heading-like lines, never at auditor narrative."""
    for ln in lines[:6]:
        n = _norm(ln)
        if len(n) < 110 and not _NARRATIVE.search(n) and any(m in n for m in _RULES[1][1]):
            return True
    return False


def _sefa_table(text: str, lines: list[str]) -> bool:
    """A page that is the award table itself even when its title is on an earlier page: an award-number column
    header near the top, at least four award numbers and dollar amounts. Findings pages and notes do not look like this."""
    top = _norm(" ".join(lines[:8]))
    return any(h in top for h in _ALN_HEADER) and "expend" in text.lower() and len(_ALN.findall(text)) >= 4 \
        and len(re.findall(r"\d{1,3}(?:,\d{3})+", text)) >= 4


def page_role(text: str, current: str | None = None) -> str | None:
    lines = [ln for ln in text.splitlines() if ln.strip() and not _SEE_NOTES.match(ln)]  # "See notes to ..." footers
    head = _norm(" ".join(lines[:HEAD_LINES]))
    for role, markers in _RULES:
        if any(m in head for m in markers):
            if role == "sefa" and _NARRATIVE.search(head):
                continue  # an auditor's report paragraph that mentions the schedule is not the schedule
            return role
    if _title_line_marker(lines):
        return "sefa"
    # Some schedules print the title in the page footer. Recognise the table itself: the column header at the
    # top and several award numbers on the page.
    top = _norm(" ".join(lines[:6]))
    if "federal grantor" in top and ("cfda" in top or "assistance listing" in top or "listing number" in top) \
            and len(_ALN.findall(text)) >= 2:
        return "sefa"
    if current in (None, "statements", "other") and _sefa_table(text, lines):
        return "sefa"
    return None


MAX_PART_PAGES = 40       # same limits as the public upload (ember_ledger.webapi)
MAX_PART_CHARS = 60_000


def _fits(pages: list[str]) -> bool:
    return len(pages) <= MAX_PART_PAGES and sum(len(p) for p in pages) <= MAX_PART_CHARS


def _statement_kind(text: str, inherit: str) -> str:
    """notes | report | primary for a page in the statements section. Headless pages continue the page before."""
    lines = [ln for ln in text.splitlines() if ln.strip() and not _SEE_NOTES.match(ln)]
    head = _norm(" ".join(lines[:HEAD_LINES]))
    if "notes to" in head:
        return "notes"
    if "independent auditor" in head:
        return "report"
    if any(m in head for m in _RULES[4][1]):
        return "primary"
    return inherit


def trim_statements(pages: list[str]) -> list[str]:
    """Real financial statements run to dozens of pages of notes. The checks need the auditor's opinion and the
    primary statements (revenue, year end), so when the section is too big for one read keep those and drop the
    notes. Never reorders; never invents text. If it still does not fit, keep the first pages that do."""
    if _fits(pages):
        return pages
    kept, kind, report_pages = [], "primary", 0
    for text in pages:
        kind = _statement_kind(text, kind)
        if kind == "notes":
            continue
        if kind == "report":
            report_pages += 1
            if report_pages > 4:
                continue
        kept.append(text)
    def cap(items):
        out, chars = [], 0
        for text in items:
            if len(out) >= MAX_PART_PAGES or chars + len(text) > MAX_PART_CHARS:
                break
            out.append(text)
            chars += len(text)
        return out
    return cap(kept) or cap(pages)


def split_package(pages: list[str]) -> dict:
    """Returns {"sefa": [...], "statements": [...], "prior": [...]} page texts, or raises ValueError naming what is missing."""
    out = {"sefa": [], "statements": [], "prior": []}
    current = None
    for text in pages:
        role = page_role(text, current)
        if role is not None:
            current = role
        if current in out:
            out[current].append(text)
    out["statements"] = trim_statements(out["statements"])
    missing = [k for k, v in out.items() if not v]
    if missing and any(_garbled(t) for t in pages):
        raise ValueError("Part of this PDF has no readable text layer (for example a rotated or scanned table), "
                         "so the " + ", ".join(missing) + " section could not be found. Use scanned mode or upload the parts separately.")
    if missing:
        names = {"sefa": "the schedule of expenditures of federal awards", "statements": "the financial statements",
                 "prior": "the schedule of findings or prior findings"}
        raise ValueError("Could not find " + ", ".join(names[m] for m in missing)
                         + " in this PDF. Upload the three parts separately instead.")
    return out
