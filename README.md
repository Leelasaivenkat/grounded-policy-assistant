# Policy Desk

![Policy Desk architecture and verified demonstration results](demo/architecture.svg)

An offline-first HR policy question-answering portfolio project. The goal is to help an employee locate the exact written policy behind an answer rather than trusting a chatbot's unsupported summary.

The included policies belong to **Cedarline Services, a fictional organization**. This is a newly built demonstration project, not a deployment for a past employer.

Development note: this portfolio demonstration was built with AI-assisted tooling and verified using the reproducible checks documented below.

## Quick start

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

The actual unwrapped output is the exact source passage. An unsupported question such as "What is the maternity leave duration?" returns an explicit insufficient-evidence message with no citation, not a guessed entitlement.

## Problem and scope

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
  -> minimum score and query-concept overlap
  -> exact cited passages OR abstain
  -> optional model selects quotes, then strict local validation
```

BM25 balances how specific a term is across the corpus with how often it occurs in each passage. Section headings receive extra weight, and a small alias table handles common workplace terms. The result includes exact source IDs such as `leave#annual-leave`. Those IDs identify a local filename and section heading, not an external website. Source text is preserved verbatim.

The relevance gate checks term overlap, coverage and score. Its numerical thresholds were chosen against demonstration cases; **they are not confidence probabilities**. This is deterministic document retrieval, not a neural embedding model, semantic entailment system or LLM.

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

| Check | Result |
| --- | ---: |
| Unit and local HTTP integration tests | 17 / 17 |
| Demonstration question benchmark | 24 / 24 |
| Answerable questions with correct citation and expected phrase | 14 / 14 |
| Unsupported/unsafe/empty queries correctly declined | 10 / 10 |

[Benchmark cases](eval/questions.json) and the [generated run output](eval/results.json) are checked in for reproducibility. Those are hand-authored demonstration cases against this specific small corpus, not an independent blind benchmark or evidence of real-world accuracy. Some questions were used to tune the retrieval thresholds. Tests include ranking, multi-source citations, abstention, query injection, untrusted document text, rejected fabricated quotes/references, model fallback, HTML escaping and local HTTP GET/POST behavior.

Additional examples: [multi-source answer JSON](demo/multi-source-answer.json), [abstention example](demo/abstention.json).

## Limitations and next steps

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
eval/                  Labeled demonstration questions and actual results
demo/                  Actual CLI outputs
.github/workflows/    Offline test workflow
```

For a portfolio review: describe this honestly as a recent independent document-Q&A project built with AI-assisted development, and be able to reproduce and explain the retrieval/evaluation logic. Do not represent it as past employment or a production GenAI deployment.
