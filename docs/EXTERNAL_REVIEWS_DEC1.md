# External reviews, Dec 1, 2026 (opinions, not proof)

Same prompt (docs/REVIEW_PACKET.md, prompt P plus the three form drafts) sent to four assistants from Franklyn's accounts around 9:48 AM PT.

| Reviewer | Opened repo/site? | Impact 30% | Meta tooling 25% | Technical 20% | Demo 25% |
|---|---|---|---|---|---|
| ChatGPT (Codex) | yes; cloned cbb20cf, ran 92 tests, ran one live check (~$0.0005) | 7 | 8 | 7 | 8 (74.5/100) |
| Grok | yes (repo files and site) | 7.5 | 8.5 | 8 | 7 |
| Gemini | site yes, GitHub no (tool limit) | 7 | 8 | 7 | 7 |
| Perplexity | no (fetch failed); drafts only | 6 | 7 | 7 | not scored |

## Mistakes all or most reviewers found, and what we did
1. "Checks the package before the auditor does" / "flags what an auditor would flag" overclaims audit scope (all four). Form drafts rewritten as "pre-audit screen ... flags selected package inconsistencies ... not an audit". Site hero still says it: needs a redeploy (Franklyn's OK).
2. "Verifies every quote" and "both reads agree" were broader than the code (ChatGPT). Drafts now describe text-layer quote check and scan-mode number recurrence exactly.
3. "Every value must carry its quote", "24-hour cache" on all calls, "preflights every call" (ChatGPT). Drafts now say quotes on evidence fields, cache request on the text path only, cost estimated before sending.
4. Why-Meta text overreached ("only works at Ember's unit cost", "read every page", "verify each answer") (ChatGPT, Perplexity, Gemini). Rewritten from measured numbers.
5. Benchmark figures mixed Nov 26 and Nov 27 runs (ChatGPT). Review packet now cites the Nov 27 artifact; drafts name the date, the tuning set and that the holdout came from the same generator.
6. Oakland half-cent vs $0.0005 per package unexplained (Perplexity). Drafts say the excerpt is far longer.

## Not fixed yet (need a decision)
- Site copy: "Know before the auditor does", "flags what an auditor would flag", "Same answer every run", "Nothing unproven reaches the report" (ChatGPT, Grok, Gemini). Changing them means a production deploy.
- Show "unable to verify" in the report and drop skipped prior-finding checks from the pass count (ChatGPT, 2 to 3 hours, app change).
- Zero cached tokens seen on a live run (ChatGPT): caching is requested, benefit not shown. Do not claim savings from it.
- Judging video still not reachable for reviewers; it is the top-ranked fix by ChatGPT.
