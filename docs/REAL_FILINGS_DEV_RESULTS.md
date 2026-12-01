# Real filings, dev set (Nov 30, 2026). No model calls yet.

Source: 26 public Single Audit reports downloaded from the Federal Audit Clearinghouse (FAC, audit year 2024, first 30 listed by the FAC search, 26 downloaded). Answer key: the FAC's own summary page for each report (federal awards, findings, total federal expenditure). Table: `docs/real/fac_dev_truth_2024.psv`. Re-run: `python3 scripts/real/split_eval.py`.

This is a DEV set: the splitter rules were tuned on these 26. Nothing here is a held-out score. A held-out set (different FAC reports, not looked at before) is still to be run once.

| Step | Before | After |
|---|---|---|
| Splitter finds all three sections | 17 of 26 | 24 of 26 |
| FAC total expenditure appears inside the SEFA part it found | not measured | 20 of 24 |
| Split parts fit the app's limits (40 pages, 60,000 characters) | 13 of 24 | 24 of 24 |

What broke on real reports: schedule title below a page header or "See notes" footer; title says "federal and state awards"; schedule table printed without its title; the auditor's "supplementary information" paragraph mistaken for the schedule; statements with 70+ pages of notes (11 of 24 would have been rejected by the upload limit).

Still failing: 2 of 26 not split (one has a text layer in a shifted font encoding: needs scanned mode); 4 of 24 split but the SEFA part does not contain the FAC total.

Not tested: the model's reading of these reports (needs the Meta Model API key in the environment; no key was available in this session). No claim about extraction accuracy on real filings yet.
