# Validation and measured results

STARK runs real local ONNX NLI and persisted competing-hypothesis analysis. No evaluation labels are passed to inference or HTTP requests. This document distinguishes development-set measurements, workflow checks, and integrations that remain unverified.

## Verified workflows

| Check | Observed result / scope |
|---|---|
| Backend | 28 tests pass with actual model inference and portable OCR installed; no skips in the verified environment |
| Local browser | 3 Playwright workflows pass against a production frontend: ingestion/citations/lab/report, demo/mobile, and NLI/hypotheses/exclusions |
| Frontend | TypeScript and optimized Next.js production builds pass |
| OCR / originals | Windows OCR, Linux portable ONNX OCR, image reuse, immutable original downloads and hash validation verified |
| Hosted API | Actual Vercel HTTPS workflow passes without credentials: PostgreSQL originals, NLI, hypotheses, lab injections, exclusions, OCR, hashes, report export |
| Hosted browser | 1 fresh-browser workflow passes: public access, no password form or session cookie, OCR upload, cited time claim, original SHA-256, reload |
| GitHub Actions / Ubuntu | [Complete CI run passed](https://github.com/sai-jaswanth/STARK/actions/runs/50388511152): real models, headless ONNX OCR, backend tests, all evaluations, TypeScript, production build, and Chromium workflows |

The sanitized [cloud verification record](../artifacts/cloud-verification.json) retains observed results without credentials or operational account identifiers. Hosted workflow duration is one smoke-test measurement, not a latency benchmark.

## Contradiction development evaluation

Sources: [current results](../evaluation/results.json), [prior rules-only results](../evaluation/results-rules-previous.json), [original fixtures](../evaluation/fixtures.json), and [NLI challenge fixtures](../evaluation/nli-fixtures.json).

| Dataset / detector | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original 24 / rules | 10 | 0 | 2 | 12 | 1.0000 | 0.8333 | 0.9091 |
| Original 24 / rules + NLI | 12 | 0 | 0 | 12 | 1.0000 | 1.0000 | 1.0000 |
| Additional 20 / rules | 0 | 0 | 10 | 10 | 0.0000 | 0.0000 | 0.0000 |
| Additional 20 / rules + NLI | 9 | 0 | 1 | 10 | 1.0000 | 0.9000 | 0.9474 |
| Combined 44 / rules + NLI | 21 | 0 | 1 | 22 | 1.0000 | 0.9545 | 0.9767 |

Exact extracted citation validity is **102/102**. The original driver-identity and implicit-negation misses are detected by the actual NLI cross-encoder. The all-crates-sealed versus one-unsealed challenge remains a false negative: contradiction does not clear the conservative threshold in both directions. It remains ambiguous rather than being silently promoted; no threshold was lowered to force a pass.

The JSON includes measured model startup and extraction/comparison timings. Pair caches begin cold; model loading is measured separately. Timings exclude HTTP, database writes, OCR, and hypothesis reasoning, and vary by machine. Consult the committed JSON for the exact run rather than treating a local timing as a service guarantee.

**Interpretation limits:** these are small English development fixtures. Rules and fixtures were developed together, and guards were refined after challenge failures. Results are not blind, external, or general-world accuracy estimates. Exact citation resolution does not measure interpretation correctness. NLI scores are uncalibrated relation scores, not truth probabilities.

## Hypothesis development evaluation

Source: [hypothesis-results.json](../evaluation/hypothesis-results.json). Ten labeled API examples cover supports, challenges, neutral, context-different, and unresolved relations. **10/10** relations are correct and **10/10** citations resolve. Positive support/challenge examples include actual model entailment and contradiction.

This tiny set does not measure general causal explanation. During evaluator development, the unrelated delivery/jacket example was assigned the defined neutral relation rather than generic unresolved; qualified evidence has a separate unresolved fixture. Source-cluster deduplication, mixed dependencies, coverage caps, persistence, forks, and exclusion-driven recomputation also have backend/browser coverage. No account is ranked as true.

## Generated API probes

| Runner | Dataset | Observed results | Citation validity |
|---|---|---|---|
| [NLI API probes](../evaluation/nli-api-results.json) | 12 seeded English probes; fresh dock/parcel identifiers; six contradictions and six date/qualifier controls | 6/6 positives; 0/6 false positives | 24/24 |
| [Property API probes](../evaluation/integration-results.json) | 20 seeded templates; fresh entities, times, and counts; ten injections and ten controls | 10/10 positives; 0/10 false positives | 120/120 |

NLI API probes exercise multipart uploads, forks, injections, saved hypotheses, exclusions, recomputation, and preservation of the original case. Their seed is 4027. Property probes use seed 1729 and include an OCR/image-reuse check when available. Generated templates do not establish general-language accuracy.

These runners use FastAPI TestClient, not a TCP service. Each JSON defines its timing scope. The first NLI probe includes cold model startup. One printed-text PNG is a functional OCR check, not an OCR benchmark.

## Reproduce

Install dependencies and both models as described in the [README](../README.md#run-locally). Activate the virtual environment, then run from the root:

```bash
python -m pytest backend/tests -q
python -m evaluation.run
python -m evaluation.hypotheses
python -m evaluation.nli_api
python -m evaluation.integration
npm run typecheck --prefix frontend
npm run build --prefix frontend
```

With both local services running, run `npm run test:e2e --prefix frontend`. Windows defaults to Edge; other platforms default to Playwright Chromium. The [CI workflow](../.github/workflows/ci.yml) installs portable OCR, downloads checksum-verified models, and runs the complete sequence on Ubuntu. Runners overwrite result JSON with actual measurements; CI uploads its own results rather than committing them.

Hosted verification instructions are in [VERCEL.md](VERCEL.md). Those tests create fictional cases on the specified deployment.

## Remaining limits

- Actual external LLM extraction quality is unverified; controlled success/failure adapter responses are tested.
- Docker Compose, Linux Tesseract deployment, and macOS execution remain unverified. The successful Vercel deployment uses Linux ONNX OCR and actual Neon PostgreSQL.
- NLI discovery is capped at 96 candidate pairs. Hypotheses are capped at 12 generated and 12 saved accounts, each with up to 24 relevant passages. Missing/unassessed evidence is not negative evidence.
- Source clusters estimate dependence and may contain both support and challenges. Counts are not independent truth votes.
- The Investigator is extractive retrieval. No generative chatbot, visual scene understanding, internet truth lookup, pgvector index, GraphRAG, or autonomous agent loop is claimed.

See [reasoning details](NLI_AND_HYPOTHESES.md) and [task status](../TASKS.md).
