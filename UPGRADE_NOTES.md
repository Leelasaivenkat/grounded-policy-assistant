# Upgrade verification

## Original bug

Before changing the original checkout, the CLI classified "How many maternity leave days can I take?" as answered and printed three sources: leave#annual-leave, leave#leave-requests and leave#sick-leave. None contains a maternity entitlement. The old gate required partial lexical coverage; high ranking on common leave words could hide the unsupported term.

The upgraded copy requires complete normalized content-term coverage in a single passage; when two clauses are joined with "and," each must independently satisfy coverage. The BM25 ranker and verbatim excerpts remain; the stricter gate does not claim semantic entailment. The exact reported question now abstains with no source. Related regressions include contractors, international meals, unsupported payouts and mixed supported/unsupported benefits.

## Verification

- CLI: exact original false positive reproduced; staged result abstains.
- Automated suite: 19/19 passed, including HTTP GET/POST and the exact maternity question.
- Four suites, same stricter evaluator: 41/73 before, 68/73 after. Across 42 unsupported cases, false accepts fell from 27 to zero. Five answerable questions were declined; individual failures remain visible.
- CLI output, JSON and HTML previews regenerated from actual retrieval and renderer.
- Browser visual screenshots/mobile test not verified because the available Chromium wrapper could not find its binary. HTTP integration tests passed. HTML snapshots are supplied and labeled, not claimed to be screenshots.
- Optional provider behavior remains mock-tested; no external model, API, real HR policies, private data, or production deployment used.

The evaluation is deliberately small and local; the result is evidence of an improvement to this corpus, not a guarantee of abstention, prompt-injection resistance, semantic reasoning or real employer performance.
