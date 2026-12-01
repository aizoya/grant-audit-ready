# Grant Audit Ready

**Catch the error before the auditor does.** A pre-audit screen for a nonprofit's or local government's Single Audit package, built on Meta's **Muse Ember** (muse-ember-1.0) during the Muse Ember Hackathon (first commit Nov 24, 2026).

- **Live:** https://grantaudit.aizoya.com · **App:** https://grantaudit.aizoya.com/app.html (open a recorded run, run a sample live with one click, or upload your own PDFs)
- **Code:** the default branch carries the current build; the live site deploys from `claude/scanned-mode` · **Submission text:** `docs/SUBMISSION.md`
- Readiness aid, not an audit opinion. Scope: `SCOPE.md` · Rules: `RULES.md` · Research: `RESEARCH.md`

## The problem
Every US nonprofit or local government that spends $1,000,000 or more of federal awards in a fiscal year (years starting on or after Oct 1, 2024; $750,000 before) needs a Single Audit. Mechanical errors in the package (an awards schedule that does not add up, totals that disagree with the statements, wrong award numbers, last year's findings left unanswered) cost auditor hours and can become findings. Finance staff and the CPAs who prepare these packages have no cheap way to screen for them before the auditor arrives.

## How it works: Muse Ember reads, code decides
1. Upload the awards schedule (SEFA), the financial statements and last year's findings, or one combined text PDF.
2. Muse Ember extracts each value **with an exact source quote** through strict JSON schemas.
3. Plain Python does the arithmetic and applies the rules: SEFA totals, awards vs statements, Single Audit threshold, report dates, period match, award numbers against the SAM.gov Assistance Listings (2,644 programs), and follow-up on prior findings.
4. **No quote, no flag.** Every quote is checked against the PDF's text layer (scanned pages: against a second, independent Ember read, labelled lower assurance). A flag whose quote cannot be verified is dropped and counted, never shown.
5. Every report shows its own model cost, computed from the token usage Ember returns at Meta's published muse-ember-1.0 rates. (Our hackathon account was billed $0.00 on event credits.)

## How we use Meta's Muse Ember
| Feature | Where |
|---|---|
| Responses API, muse-ember-1.0 only (no larger planner model) | `ember_ledger/` |
| Strict JSON-schema structured output with source quotes | extraction schemas in `ember_ledger/` |
| Native PDF input for scanned pages, read twice with two prompts and compared | scanned mode |
| Temperature 0, minimal reasoning effort | every extraction call |
| Stable system-prompt prefix with 24-hour prompt-cache retention | text extraction path |
| Usage fields to a cost ledger with a hard cap per run | every call; shown on every report |
| Long schedules read one page per call, in parallel, then merged | real-report path (110-line Oakland schedule) |

Muse Code was not used.

## Results
| Test | Result |
|---|---|
| 120 synthetic packages, live Ember (360 calls) | 18/18 seeded errors caught in every category; 0 of 30 clean packages flagged; $0.055 total |
| Holdout: 120 new packages, never used for tuning | 18/18 in every category; 0 of 30 clean flagged; $0.055 |
| Real report: City of Oakland FY2025 excerpt (110 award lines) | Nov 28, 5 runs: 0 false findings; total tied out in 3, withheld (not guessed) in 2. Dec 1: one false finding found live and fixed; then 5 of 5 runs with 0 findings and the total tied out (records: `public/oakland-live-runs.json`). About half a cent per run |
| Real report: Western South Dakota Community Action | exposed 2 false alarms, now fixed |

The benchmark documents are synthetic. Two real reports are a sanity check, not proof on real filings. Details and every caveat are in the development log below.

## Run it
```
pip install -r requirements.txt
export META_MODEL_API_KEY=...   # read from the environment; never commit it
python3 serve.py                # local app
python3 -m pytest -q            # 92 tests
python3 build_demo.py           # rebuild the recorded demo runs
```
Recorded runs: `public/demo-runs.json` · Benchmark record: `public/batch-run.json`

## Roadmap: from web app to phone app
- **Now:** web app at grantaudit.aizoya.com, installable from the browser on a phone or computer.
- **Started Dec 1, 2026:** native app in `mobile/` (Expo SDK 58, React Native, TypeScript). It shows the recorded runs with cost, findings and source quotes, and opens the web app for live checks. It typechecks and bundles for Android; it has not run on a device yet. See `mobile/README.md`.
- **Next:** upload PDFs from the phone through the same server endpoint (`api/check.py`), so the API key and cost cap never leave the server; then TestFlight and Google Play testing.
- **Then:** accounts and separate workspaces per organization, and a CPA-firm plan with review packs across many clients; tests on more public Single Audit reports.

## License
Copyright (c) 2026 Franklyn Rosario (AIZOYA). All rights reserved. The source is public so the hackathon organizers and judges can review and run it; see `LICENSE`. Third-party pieces keep their own terms (see `LICENSE`).

## Development log
What we built, tested and fixed, in order, with the honest limits.

### Eval harness (zero-spend stand-in extractor, not Ember)
`python3 eval_run.py` injects synthetic errors and scores recall by category. Dev seeds tune; held-out seeds are scored once.
Current gaps (honest): date 4/10, threshold-flip 0/10 (the stand-in extractor does not read "not required"), prior-finding rule needs a pack that contains the phrase. Real-model numbers are in the tables below.

### Measured results (live Ember, temperature 0, effort minimal; synthetic packs only)
| Check | Template A (dev, seeds 0-4) | Template B (different wording, 5 programs, seeds 100-104) |
|---|---|---|
| arithmetic | 5/5 | 5/5 |
| award ID | 5/5 | 3/5 (measured with a 3-program reference list; superseded by the 120-package benchmark below) |
| dates | 5/5 | 5/5 |
| threshold | 5/5 | 5/5 |
| prior finding omitted | not exercised | 5/5 |
| false positives on clean packs | 0/10 runs | 0/10 runs |

Cost: about $0.0004 per report. Caveats: template B was used to find two logic bugs (unknown-ALN treated as mismatch; prior-finding matching on free-text reference), which were then fixed, so B is no longer fully held out. These are generated documents, not real audits.


### 120-package synthetic benchmark (first run Nov 26, 2026; official ALN list)
Separate from the five-sample table above. The final Nov 27 run (below) is the one recorded in `public/batch-run.json`. Produced by the token-gated `/api/batch` (below), 3 runs of 40 generated packages (seeds 4000, 5000, 6000), live Muse Ember, synthetic documents only.
| Measure | Result |
|---|---|
| Packages / model calls / errors | 120 / 360 / 0 |
| Total cost / per package | $0.056152 / about $0.0005 |
| Arithmetic, date, threshold, omitted prior finding | 18/18 each |
| Award number | 10/18 on this first run; 18/18 on the final Nov 27 run below, after rule fixes |
| Clean packages flagged | 0 of 30 |
Reference list: official SAM.gov Assistance Listings (2,644 programs, file dated Nov 21, 2026). Not proof on real filings. A first run on the same day flagged all clean packages because `data/aln.csv` was not deployed; fixed in `fa058d6` and re-run.

**Final Nov 27, 2026 run (commit 8258ca5):** the same 120 packages and seeds (4000, 5000, 6000), 360 calls, 0 errors, $0.055039, about 179 packages per minute: every check 18/18, including award numbers (was 10/18, then 15/18 after the first rule fix), and 0 of 30 clean packages flagged. The fixes were three: flag an unlisted award number when the program name is a listed title; match titles on whole words only (no partial-word matches); fold plurals ('Grants' = 'Grant'). I designed them after seeing which mutations slipped through, so the 120 packages are in-sample. **Holdout:** 120 more packages (seeds 7000, 8000, 9000, never used while tuning), 360 calls, $0.054772: again 18/18 on every check and 0 of 30 clean flagged. Limits: the injected award-number errors change the last digits of a valid number, and the program names in the generator are common ones. Duplicate or ambiguous titles in the official list (for example several 'Railroad Safety' listings) are deliberately not flagged, and an offline test over the official list showed 0 false alarms on correct number and title pairs. Real filings are not tested at this scale.

### First live run on a real public report (Nov 26, 2026; results only)
One public Single Audit report (Western South Dakota Community Action, FY ended June 30, 2024) was split into its three parts and checked live with Muse Ember: cost $0.00162, 4 findings, 0 dropped, 17 checks passed. There is no ground truth for this report, so these are review flags, not confirmed errors:
- Awards total vs statement revenue ($5,303,201 vs $5,376,139): a legitimate flag by design (route to a person; timing and accrual differences are common).
- Two award-number findings (93.071, 93.048): false alarms. The schedule uses the common or act name, the official list uses a different title. The rule was too strict; it now flags only when the program name matches a different listing. Re-run on the fixed rule (cost $0.00154): those two flags are gone, 2 findings remain (the total difference and the mis-slotted prior finding), 19 checks passed.
- One prior-finding flag: the splitter left the report's corrective action plan (which answers the current-year finding) out of the findings slot, so the flag was a mis-slot, not a real gap. Fixed in the splitter afterwards (corrective action plan now stays with the findings); the model run after that fix has not been repeated.
The report itself stays out of the repo and the demo. This is one report, not a benchmark.

**Re-run Nov 27, 2026 after the splitter fix (same report, same three parts, results only):** cost $0.00162, 1 verified finding, 20 checks passed, 0 dropped for a missing quote. The remaining finding is the legitimate route-to-human: awards schedule total $5,303,201 vs financial-statement federal revenue $5,376,139 (differences can be timing or accrual items). The earlier false prior-finding flag is gone. One report, no ground truth: this shows the false alarms are fixed, not a recall measurement.

### Second real report: City of Oakland FY2025 Single Audit (Nov 28, 2026)
Unmodified pages from the City's published report (source and page numbers in `public/samples/real/SOURCE.md`): awards
schedule pp. 159-163 (110 award lines, $74,549,193, includes FEMA Public Assistance 97.036), statements pp. 31-32, findings and
prior findings pp. 164-167 and 177-179. What happened, in order:
- First live run failed ("model call failed"): the awards-schedule read was capped at 2,000 output tokens and the JSON was cut off.
- After raising the cap, single reads were inconsistent: one tied out, others returned ~20 of the rows, counted subtotal and
  agency-total lines as programs ($138.6M summed vs $74.5M), or read a note about the Port as "audit not required".
- Fixes (all deterministic code, tests added): subtotal/total lines set aside; long schedules read one page per call in parallel
  and merged; thin page reads re-read once; a total mismatch is only reported when every summed amount is printed in its own
  verified quote; the audit-required check needs a quote about the audit requirement.
- Then 5 live runs in a row: 0 false findings; the total tied out on 3 runs and could not be verified on 2 (counted as dropped,
  not shown); 110 award numbers matched the official list; 3 prior findings referenced; about $0.005 and 7 calls per run.
- Not covered: the auditor's own published finding 2025-002 (FEMA, $113,551 duplicate payroll charges) is about the audit
  results, which this tool does not re-judge. One report, no independent ground truth for the readiness checks.

**Dec 1, 2026: one-click live runs and a fix.** The app now runs the Oakland excerpt live with one click. The first live click
showed a false finding: the model quoted the "TOTAL GOVERNMENTAL ACTIVITIES" row of a statement in thousands ($221,484, all grants)
as federal revenue. Fix (`225a26c`, test added): the awards-vs-statements comparison runs only on a figure quoted from a line about
federal revenue with the amount printed in it; otherwise it is skipped and counted as dropped. Then 5 live runs in a row: 0 findings,
the awards total tied out in all 5, 115 checks passed each, $0.0048 to $0.0057 per run. Every run is recorded in
`public/oakland-live-runs.json`, including the one with the false finding.

### Scanned documents (added Nov 25)
A PDF with no text layer is sent to Muse Ember as a native PDF input (page images). It is read twice with different instructions.
Read 1 becomes the page text the pipeline quotes from. A finding is kept only if its quote matches read 1 and every number in the quote
also appears on the same page in read 2; otherwise it is dropped and counted ("dropped because the second read disagreed").
This is weaker than checking a real text layer, and the report says so. Limits: 12 pages per scanned document on the public demo.
Live probe on synthetic scanned PDFs (image-only, slight skew and noise): 3 documents, 9 model calls, about $0.0024, same 3 findings as the text version, 0 dropped.
Fixtures: `python3 scripts/make_scanned_fixture.py OUTDIR`; samples in `public/samples/`.

### Batch run (token-gated)
`/api/batch` runs generated synthetic packages (errors injected into template B, plus clean packs) with live Ember and reports total cost,
cost per package, packages per minute, recall by check and false alarms. It stays disabled unless `BATCH_TOKEN` is set on the server.
`LIVE_DISABLED=1` switches off all live model calls.


### Combined audit reports and scan quality
- Upload one combined audit report and the app finds the awards schedule, financial statements and findings by their headings (`ember_ledger/split.py`). Text PDFs only; scanned combined PDFs must be uploaded as three parts.
- The federal program list loads from `data/aln.csv` (columns `number,title`) when present. The built-in list has three demo programs.
- `scripts/make_noise_levels.py` builds scanned test pages at three quality levels; results are in `public/scanned-quality.json`.

### Real filings, first look (Nov 26, 2026; splitting only, no model run)
Three public Single Audit PDFs (Cameron Community Action Agency, Western South Dakota Community Action, Community Support Programs; downloaded by the owner from state sites, kept off the repo) were run through the free page splitter.
- Western South Dakota: found the awards schedule (2 pages), statements and findings correctly.
- Cameron: the awards table prints its title at the bottom of the page and the "Notes" page was mistaken for the schedule. Fixed by recognising the table header and treating Notes as a separate section.
- Community Support Programs: the awards schedule is a rotated table with an unreadable text layer. Combined mode now says so instead of guessing, and points to scanned mode or separate uploads.
- At the time of this first look the model had not read these filings; Western South Dakota was read live later (see "First live run on a real public report"). The public demo also caps uploads (reports of 7 to 15 MB are too large for it).
