# Policy Desk | Evidence-first HR policy assistant

**Actual workflow video:** [Watch the captioned terminal walkthrough (MP4)](docs/project-walkthrough.mp4) — Actual evidence retrieval, a supported answer, abstention and regression checks. Recorded local interaction with synthetic data; no narration.

![Policy Desk architecture and verified demonstration results](demo/architecture.svg)

An offline-first HR policy question-answering portfolio project. The goal is to help an employee locate the exact written policy behind an answer rather than trusting a chatbot's unsupported summary.

The included policies belong to **Cedarline Services, a fictional organization**. This is a newly built demonstration project, not a deployment for a past employer.

**Overview:** A reproducible demonstration of document retrieval, abstention and citation validation. The default mode is not a generative model.

**Contributions and provenance:** The portfolio owner specified the career use case and requested a working project. An AI coding assistant implemented the synthetic corpus, retrieval, browser UI, CLI, evaluation and tests, and reproduced and repaired the reported false-positive behavior. User-led coding or production deployment has not been established; no claim of either is made. The project is for hands-on learning and interview discussion.

| Technology | Role |
| --- | --- |
| Python 3.10+ standard library | Retrieval, CLI, local HTTP service, tests |
| Markdown | Versionable synthetic policy corpus |
| BM25 | Keyword-based ranking |
| HTML/CSS | Local responsive form and cited excerpts |
| JSON | Labeled cases, results, provider response validation |
| GitHub Actions | Re-run test suite |
| OpenAI-compatible endpoint (optional) | Constrained quote selection |

## Installation and working demo

Python 3.10 or later. No third-party dependencies, account, API key or paid subscription is required.

```bash
python -m policy_assistant ask "What is the home-office equipment allowance?"
python -m policy_assistant serve
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765) for the local browser interface. The server binds only to the loopback address. Stop it with Ctrl+C.

Sample result:

```text
Mode: retrieval-only | Status: answered
New full-time employees may claim up to ₹6,000 once for approved home-office
equipment. Purchases require manager approval before ordering. Laptops are
issued by the IT team and are not included in the equipment allowance.
[workplace#equipment-allowance]
```

The actual unwrapped output is the exact source passage. An unsupported question such as "How many maternity leave days can I take?" returns an explicit insufficient-evidence message with no citation, not a guessed entitlement.

### Interface previews

These actual HTML snapshots were generated directly by the application's renderer using retrieval results. Download and open them locally, or use the live local server to submit other questions.

- [Supported equipment question](demo/policy-answer.html)
- [Unsupported maternity question](demo/policy-abstention.html)

HTTP integration tests exercised the route and content. The Chromium wrapper could not start because its binary was absent, so browser screenshots and visual/mobile verification remain unavailable. The architecture graphic above is a diagram, not a screenshot.

## Business problem and solution

Routine HR questions about leave, expenses, remote work and onboarding should be answered consistently. In particular, the system should be able to show its evidence and decline questions that cannot be supported by the available documents.

- Four small, original Markdown policy documents with 12 citable sections.
- Transparent lexical retrieval, with source attributes and relevance scores.
- Exact policy excerpts in default mode; multiple sources when useful.
- An explicit insufficient-evidence result for unsupported questions.
- A CLI and a form-based local browser UI, both running without internet access.
- Optional constrained model-assisted quote selection, disabled by default.

## Design

```text
Markdown policy documents
  -> split by section heading; assign stable source references
  -> tokenize, normalize common synonyms, build BM25 term index
Question
  -> length / instruction-pattern checks
  -> rank passages by BM25
  -> full content-term coverage per independent question clause
  -> exact cited passages OR abstain
  -> optional model selects quotes, then strict local validation
```

BM25 balances how specific a term is across the corpus with how often it occurs in each passage. Section headings receive extra weight, and a small alias table handles common workplace terms. The result includes exact source IDs such as `leave#annual-leave`. Those IDs identify a local filename and section heading, not an external website. Source text is preserved verbatim.

The relevance gate requires at least two meaningful terms, complete content-term coverage in one ranked passage per clause, and BM25 score ≥ 2. Two independently supported clauses may use two sources; no partial answer is returned if one clause lacks evidence. Its rules and threshold reflect the synthetic corpus; **they are not confidence probabilities**. This is deterministic document retrieval, not a neural embedding model, semantic entailment system or LLM.

### Optional provider mode (CLI only)

If you already have access to a compatible chat-completions endpoint, you may explicitly enable model-assisted quote selection:

```bash
export POLICY_LLM_URL="http://127.0.0.1:8080/v1/chat/completions"
export POLICY_LLM_MODEL="your-installed-model-name"
# Only if your provider requires authentication:
# export POLICY_LLM_KEY="..."
python -m policy_assistant ask --llm "What is the training allowance?"
```

The above URL and model name are configuration examples, not an included server or model. Non-local endpoints must use HTTPS. The explicitly requested mode sends the question and retrieved passages to your configured provider; remote providers may charge for requests or retain data. Never use real or confidential HR records without proper permission. No credentials are stored in code or committed files.

The model is asked to select up to three exact quotes and source references in JSON. Local validation permits only sufficiently long quotes actually found in a retrieved passage. Invalid output, unavailable configuration or provider errors return the original retrieval-only response. If retrieval already abstained, no model request is made. The benchmark and browser UI remain entirely offline. **The live provider was not exercised:** tests use simulated provider responses to verify payload shape, citation validation and fallback behavior.

## Reproduce the evaluation

```bash
python -m unittest discover -s tests -v
python -m policy_assistant evaluate
```

Observed on Python 3.12:

| Evaluation suite | Before | After | Purpose |
| --- | ---: | ---: | --- |
| Original demo | 22/24 | 24/24 | Existing examples, stricter exact source-set scoring |
| Regression | 1/13 | 13/13 | Unsupported benefits and one valid negation |
| Challenge | 14/24 | 22/24 | Paraphrases, mixed questions, adversarial prompts |
| Post-fix holdout | 4/12 | 9/12 | New queries written after freezing retrieval rules |
| **Total** | **41/73** | **68/73** | Synthetic local corpus only |
| Unsupported queries falsely accepted | 27 | 0 | Across 42 unsupported questions |
| Unit and HTTP tests (after) | – | 19/19 | Includes exact reported failure |

The original 24/24 result used looser scoring (expected reference merely present); this table compares both versions under the same stricter evaluator requiring the exact source set and expected phrases. Run each additional suite using the CLI evaluate --suite regressions, evaluate --suite challenge, or evaluate --suite holdout command.

Both before/after result JSONs and all [labeled cases](eval/) are included. The challenge set was authored before the fix and examined against the original implementation; it is not blind. The small post-fix holdout was authored after freezing retrieval rules and was not used to tune the gate. These are not independent third-party benchmarks. No live LLM endpoint was tested.

### Findings and recommendations

The previous broad coverage gate admitted "How many maternity leave days can I take?" and returned three unrelated annual/sick/general leave passages. The corpus does not mention maternity leave. The fix requires full question-concept coverage in each source and excludes partially supported multi-intent queries. The exact report became an automated regression; both the CLI and HTTP entry point now abstain.

The strict gate deliberately favors refusing unsupported requests. It now misses five answerable paraphrases or implied constraints, including "Does IT issue laptops?", "What proof of completion is required for training reimbursement?", and a question about claiming after the 30-day travel deadline. These failures remain in results. A production system should prioritize a larger blind labeled set, evaluate semantic relevance and false accepts by question class, and benchmark safe paraphrase handling before relaxing coverage.

Additional examples: [multi-source answer JSON](demo/multi-source-answer.json), [abstention example](demo/abstention.json), [upgrade notes](UPGRADE_NOTES.md).

## Limitations and future scope

- BM25 can miss paraphrases, miss negation, overmatch related words or return a relevant policy section that does not fully resolve a question. The UI calls these *supporting passages*, not verified conclusions.
- Hand-written synonym and injection rules are limited. Source content is rendered as evidence, not executed; the model has no tools. This is defense in depth, not a guarantee against every prompt-injection or misleading document scenario.
- Exact quote validation proves text provenance, not relevance, factual correctness or policy authorization. A real HR deployment would need reviewed documents, revision/effective dates, access control and completeness checks.
- The app does not ingest PDFs or personal employee data. Converting and chunking a larger verified corpus, comparing vector retrieval and lexical search, and using a separately labeled evaluation set are natural next steps.
- The local server is a demo, not hardened for public exposure. Its UI doesn't enable the external provider mode.
- A model configured by the user could add selection quality, but performance has not been measured for any specific model.

## Interview walkthrough

1. Explain why employees need traceable sources, not generic chatbot answers.
2. Open a policy file and follow a source reference back to its level-two heading.
3. Ask a question, then inspect the JSON output:

   ```bash
   python -m policy_assistant ask --json "What is the travel reimbursement deadline?"
   ```

4. Demonstrate an unsupported question and explain the choice to abstain instead of fabricate.
5. Run the evaluation. Discuss how the score and concept-coverage gate affect recall versus abstention, and be clear that the benchmark is small.
6. Explain the optional external model boundary, exact quote validator, and why testing live model behavior requires additional evaluation.

## Repository structure

```text
policies/              Fictional Markdown documents and dataset notes
policy_assistant/      Index, CLI, local web UI, evaluation, optional provider
tests/                 Standard-library unit and HTTP integration tests
eval/                  Four labeled suites and baseline/upgraded results
demo/                  Actual CLI outputs, HTML previews and diagram
```

For a portfolio review: describe this honestly as a recent independent document-Q&A project built with AI-assisted development, and be able to reproduce and explain the retrieval/evaluation logic. Do not represent it as past employment or a production GenAI deployment.
