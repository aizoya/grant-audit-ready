# Submission packet: Grant Audit Ready (Muse Ember Hackathon)

Status: NOT submitted. Franklyn submits. Deadline: **Dec 2, 6:00 PM PT** (9:00 PM ET), per the participant guide and the submit page.
Fields below were read from the live submit form on Nov 27 (nothing was typed into it).

## Required fields and status
| Field | Status | Value / owner |
|---|---|---|
| Team Name | ready | Grant Audit Ready (solo: Franklyn Rosario) |
| Project Description (3,000 chars) | draft below | paste |
| Public GitHub Repository | ready | https://github.com/aizoya/grant-audit-ready/tree/claude/scanned-mode (see note on default branch) |
| 3 Minute Demo Video (YouTube-style URL) | v3 recorded Nov 28: 2:13, 1080p, 8 scenes incl. the real City of Oakland FY2025 report; on hold for Franklyn's review | After OK: upload unlisted to the AIZOYA channel (Not for kids, thumbnail ready) and paste the link |
| Usage screenshot (Nov 23 to Dec 2, filter Muse Ember, total tokens and spend) | Franklyn | dev.meta.ai Usage page |
| Muse Code trajectory JSON | only if Muse Code was used | not used for this build, as far as the repo shows |
| Team ID used for credit redemption | Franklyn | from dev.meta.ai |
| Describe your use of Meta products (3,000) | draft below | paste |
| Why are Meta's models important (3,000) | draft below | paste |
| Survey questions (likelihood, opinion, obstacles) | Franklyn | his own opinion |
| X post link | optional | skip or Franklyn posts |
| Prompt/token trace (rule "Proof of usage") | partial | `public/batch-run.json` (360 calls, $0.056152); per-call token rows now returned as `trace` by `/api/check` (commit 8c45677, not yet deployed) |

## Rule checks
- Repo public: yes. Default branch is still `claude/foundation` (Nov 25 README). Either submit the branch URL above or make `claude/scanned-mode` the default (Franklyn's call: it changes repo settings).
- Demo must show only what was built during the event: first commit Nov 24, 2026; video badge reads "Built during the Muse Ember Hackathon".
- Avoid-list: not a dashboard, not basic RAG, not an image analyzer. Core is extraction with quotes plus deterministic verification.
- Spend stays under $10: confirm on the Usage page screenshot.
- Never claim accuracy on real filings in general. The model has read two real public reports: Western South Dakota Community Action (Nov 26 and 27, results only) and the City of Oakland FY2025 Single Audit excerpt (Nov 28, 5 runs, about half a cent each: the total tied out in 3 of 5 runs; in the other two the app withheld the unverified result). That is two documents, not a benchmark. The 120-package numbers are synthetic.

## Draft: Project Description
Grant Audit Ready is a pre-audit screen for a nonprofit's or local government's Single Audit package. It flags selected inconsistencies for the preparer to fix before the package goes out: totals that do not tie, dates and periods that do not match, threshold statements, award numbers, and prior findings with no follow-up. It is a readiness aid, not an audit: it does not test internal control or compliance. Upload the awards schedule (SEFA), financial statements and last year's findings, or one combined text PDF; each flag shows the source excerpt it rests on.

Muse Ember reads; code decides. Ember returns field values with source quotes through strict JSON schemas. Plain code does the arithmetic and applies the rules (SEFA totals, statements vs awards, Single Audit threshold, report dates, period match, award numbers looked up in a bundled snapshot of the SAM.gov Assistance Listings, 2,644 programs, and a reference check on prior findings). In text mode a flag is shown only if its quote is found in the document's text layer; otherwise it is dropped and counted. Scanned PDFs go to Ember as native PDF input and are read twice; a flag is kept only if its numbers recur on the same page of the second read, and the report labels scan mode lower assurance.

Each completed report shows its model cost, from Ember's reported token usage at Meta's published muse-ember-1.0 rates (our hackathon credits were billed $0.00). In a recorded synthetic benchmark (Nov 27), 120 generated packages took 360 Ember calls and $0.055 in total (about $0.0005 each, 179 per minute in parallel). It caught 18/18 seeded errors in each category: arithmetic, date, threshold, prior finding and award number. Award numbers were 10/18 before fixes tuned on this set; a holdout of 120 new packages was also 18/18. No false alarms on 30 clean packages. These are synthetic documents.

We also ran two real published Single Audits. The one in the app is an excerpt of the City of Oakland FY2025 report (unmodified pages, 110 award lines), which anyone can run live with one click for about half a cent. On Nov 28 the total tied out in 3 of 5 runs, and in the other 2 the app withheld it rather than guess. On Dec 1 a live run raised one false flag (a statement row of all grants, in thousands, read as federal revenue). We now compare only a figure quoted from a federal-revenue line; the next 5 runs had 0 findings and the total tied out each time (all runs recorded in the repo). A smaller report (Western South Dakota Community Action) exposed two false alarms, now fixed. Two reports are a sanity check, not proof on real filings.

Who it is for: finance staff and the CPAs who prepare Single Audit packages. A mechanical error is cheaper to fix before the auditor arrives.

Live at grantaudit.aizoya.com: open a recorded run, run a sample live with one click, or upload your own PDFs. Next: a phone app (started in the repo with Expo), then a CPA-firm plan with review packs across clients.

## Draft: Describe your use of Meta products
The runtime is muse-ember-1.0 only, through the Meta Model API Responses endpoint, with a deterministic orchestrator and no larger planner model. We use strict JSON-schema structured output, with source quotes on the fields used as evidence for a flag; native PDF input for scanned pages, read twice with two different prompts and compared; temperature 0 and minimal reasoning effort for extraction; and, on the text extraction path, a stable system-prompt prefix with a 24-hour prompt-cache retention request. A cost ledger estimates each call's cost before sending it, stops at a hard cap, and records the real token usage from each response, so every completed report shows its own model cost (at published rates; our event credits were billed $0.00). Every public request runs under its own hard cap of $0.04, and each benchmark package under $0.015. Long schedules are read one page per call in parallel and merged in code; a page read that returns far fewer rows than the page has award numbers is read once more, and a truncated response is detected from its status and reported, never half-used. Muse Code was not used.

## Draft: Why are Meta's models important
Ember makes repeated document screening cheap enough to run every time a package changes. In our recorded synthetic run, 120 packages cost $0.055 in model usage. Ember extracts field values and source excerpts from text and scanned PDFs, and code applies the rules and checks the evidence before any flag is shown. On the real Oakland excerpt, Ember cost about half a cent per run, and when the app could not verify the total it withheld it instead of guessing. A small, fast model that quotes its sources is what lets us keep a "no quote, no flag" rule at this price.
