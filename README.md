<div align="center">

# STARK

### Source Tracking, Analysis, Reasoning & Knowledge

**Follow the evidence. Compare the accounts. Challenge the narrative.**

A citation-first forensic investigation workspace with local NLI, competing hypotheses, source provenance, and an isolated evidence stress laboratory.

[**Open the live workspace →**](https://stark-forensics.vercel.app) · [Three-minute demo](docs/DEMO.md) · [Architecture](ARCHITECTURE.md) · [Measured results](docs/VALIDATION.md)

[![CI](https://github.com/sai-jaswanth/STARK/actions/workflows/ci.yml/badge.svg)](https://github.com/sai-jaswanth/STARK/actions/workflows/ci.yml)
![Next.js](https://img.shields.io/badge/Next.js-16-111827?logo=nextdotjs)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-009688?logo=fastapi&logoColor=white)
![Inference](https://img.shields.io/badge/Inference-local_ONNX-38b2ac)
![Deployment](https://img.shields.io/badge/Deployed_on-Vercel-111827?logo=vercel)

</div>

![STARK command center with cited claims, conflicting accounts, and an evidence graph](docs/images/command-center.png)

> **Claims are not established facts.** STARK makes disagreements and dependencies inspectable; evidence consistency is never proof of truth.
>
> **Public demo:** no login or password is required. Anyone with the link can view and modify shared investigations and download originals. Use fictional or non-sensitive evidence. For private exploration, run a local instance.

## Contents

- [What STARK does](#what-stark-does)
- [Try the investigation workflow](#try-the-investigation-workflow)
- [How the reasoning works](#how-the-reasoning-works)
- [Run locally](#run-locally)
- [Configuration and models](#configuration-and-models)
- [Evaluation and verification](#evaluation-and-verification)
- [Deploy](#deploy)
- [Repository guide](#repository-guide)
- [Boundaries](#boundaries)

## What STARK does

STARK was built for **The Stark Files** forensic investigation challenge. It turns reports, records, and images into a workspace where an investigator can inspect what each source actually says, compare incompatible accounts, and see which findings survive a change in evidence.

| Workspace | What you can do |
|---|---|
| **Evidence vault / Claim DNA** | Upload originals; inspect SHA-256 hashes, extraction provenance, atomic claims, and exact page/character citations; download the preserved file. |
| **Contradictions** | Compare property conflicts and actual NLI contradictions side by side, with context guards, uncertainty, and source links. |
| **Truth graph / Timeline** | Explore document, claim, and entity relationships, conflict edges, and cited chronological events. The graph name does not imply truth certification. |
| **Source provenance** | Inspect possible dependence from shared attribution, repeated passages, identical files, and image reuse. |
| **Competing hypotheses** | Compare candidate accounts and save investigator hypotheses with cited support, challenges, neutral passages, and unresolved relations. |
| **Stress laboratory** | Fork a persisted investigation, inject an unfamiliar report or upload evidence, and inspect the measured change. |
| **Counterfactual** | Exclude documents or source clusters and recompute conflicts and hypotheses against the baseline. |
| **Investigator / Reports** | Retrieve verbatim cited passages using local semantic search plus BM25, then export a Markdown investigation report. |

The interface includes desktop and mobile layouts, keyboard-accessible graph inspection, source highlighting, persisted case switching, and original-file downloads.

<details>
<summary><strong>More workspace screenshots</strong></summary>

![Competing hypotheses with source-cluster support and challenge counts](docs/images/hypotheses.png)

![Evidence graph connecting documents, claims, entities, and conflicts](docs/images/truth-graph.png)

</details>

## Try the investigation workflow

1. Open the [live workspace](https://stark-forensics.vercel.app) and select **The Aster-9 Incident**, or choose the demo from the investigations dialog.
2. Open **Evidence vault** and inspect a departure claim in the dispatch record. Follow the highlighted quotation, page, character range, engine label, and original hash.
3. Open **Contradictions** to compare the reported departure times and gates. Check both citations before interpreting the disagreement.
4. Use **Timeline** and context review to distinguish a planned departure from an observation and an approximate count from an exact one.
5. Open **Source provenance** to inspect the witness/wire relationship. Repeated accounts can belong to one source cluster.
6. Open **Hypotheses** to compare cited alternatives, or save your own candidate account.
7. Create an isolated **Stress laboratory** and inject a fresh report. Inspect the resulting conflicts and hypothesis relations.
8. Exclude the injected document in **Counterfactual**, compare with the baseline, and return to the original case.
9. Ask a question in **Investigator**, inspect the retrieved passages, and export the report.

The six Aster-9 documents are **fictional source material**, not precomputed detector results. Download them from [examples/aster9](examples/aster9), try the [sample injection](examples/stress-report.txt), or follow the [timed demo script](docs/DEMO.md). Shared demo contents can change as visitors use the site; a fresh local demo is reproducible.

## How the reasoning works

```mermaid
flowchart LR
    A[Documents and images] --> B[Immutable original + SHA-256]
    B --> C[Text / PDF extraction / OCR]
    C --> D[Cited claims + provenance]
    D --> E[Context and scope guards]
    E --> F[Property rules + bidirectional ONNX NLI]
    D --> G[Possible source dependencies]
    F --> H[Competing candidate accounts]
    G --> H
    D --> I[BM25 + local semantic retrieval]
    H --> J[Investigation workspace + report]
    I --> J
    J --> K[Isolated lab / evidence exclusions]
    K --> E
```

**Contradiction detection.** Deterministic property rules compare compatible subjects, properties, dates, and scopes. A pinned local NLI cross-encoder supplements those rules for assertions such as incompatible driver identities and implicit negation. An NLI contradiction requires a contradiction score of **at least 0.85 in both directions**. Entity, date, scope, qualifier, and quantifier guards can force abstention. Semantic similarity is used for retrieval, never substituted for an NLI relation verdict.

**Competing hypotheses.** Candidate accounts come from conflicting cited statements or an investigator. Relevant passages receive support, challenge, neutral, context-different, or unresolved relations. Counts are grouped by source cluster; mixed dependencies and coverage limits remain visible. Exclusions trigger recomputation. There is no winning account, truth score, or causal-certainty ranking.

**Bounded coverage.** NLI discovery assesses up to 96 candidate pairs per analysis. Hypothesis reasoning considers up to 12 generated accounts, 12 saved investigator hypotheses, and 24 relevant passages per account. The graph displays up to 100 claim nodes. Limits, inference failures, and unassessed evidence remain visible.

**Evidence integrity.** Originals are preserved separately from derived text. Citations resolve against stored page text with exact character spans validated server-side. Evidence and model output are untrusted. Original hashes establish integrity from ingestion onward; they do not establish authenticity before upload. OCR citations refer to the transcription, which must be checked against the image.

| Layer | Implementation |
|---|---|
| Frontend | Next.js App Router, React, TypeScript, custom CSS, Lucide icons |
| API | FastAPI, Pydantic, SQLAlchemy |
| Persistence | SQLite locally; PostgreSQL/Neon for the hosted deployment |
| Originals | Local immutable files; SHA-256-addressed PostgreSQL binary archives when hosted |
| Extraction | Local English rules; optional grounded OpenAI-compatible extraction adapter |
| Inference | ONNX Runtime on CPU, pinned NLI and MiniLM retrieval models |
| OCR | Windows OCR or Tesseract locally; portable RapidOCR/ONNX in the verified Vercel deployment |
| Verification | Pytest, independent evaluation runners, Playwright, TypeScript, production builds |

See [architecture and tradeoffs](ARCHITECTURE.md) and [NLI / hypothesis design](docs/NLI_AND_HYPOTHESES.md).

## Run locally

**Requirements:** Node.js 24, Python 3.13 recommended (3.14 also tested locally), Git, and internet access for initial dependency/model downloads. No GPU or paid API key is required. Run commands from the repository root.

```bash
git clone https://github.com/sai-jaswanth/STARK.git
cd STARK
```

<details open>
<summary><strong>Windows / PowerShell</strong></summary>

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm ci --prefix frontend
.\.venv\Scripts\python.exe -m scripts.setup_semantic
.\.venv\Scripts\python.exe -m scripts.setup_nli
```

Start the API in one terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.stark.main:app --host 127.0.0.1 --port 8000
```

Start the frontend in another:

```powershell
npm run dev --prefix frontend
```

</details>

<details>
<summary><strong>Linux / macOS</strong></summary>

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
npm ci --prefix frontend
python -m scripts.setup_semantic
python -m scripts.setup_nli
python -m uvicorn backend.stark.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, run `npm run dev --prefix frontend`. Text/PDF workflows need no OCR installation. For images, install Tesseract with English language data, or use the portable ONNX option below. macOS has not been runtime-tested.

</details>

Open [localhost:3000](http://127.0.0.1:3000). The API is at [localhost:8000](http://127.0.0.1:8000), with [interactive API docs](http://127.0.0.1:8000/docs) and a [/health](http://127.0.0.1:8000/health) endpoint reporting active engines. Create an investigation or load the fictional demo. SQLite and originals are created under the ignored `data/` directory.

### Supported evidence

| Input | Handling / limit |
|---|---|
| `.txt`, `.md`, `.csv` | Text extraction; CSV remains text, not a relational table |
| `.pdf` | Text PDFs, up to 60 pages; upload scanned pages as images separately |
| `.png`, `.jpg`, `.jpeg`, `.webp` | OCR transcription and image-reuse indicators |
| Upload size | 15 MiB per file locally; 4 MiB on the deployed Vercel API |
| Extracted text | Up to 150,000 characters per file |

For portable OCR, use your virtual environment's Python to install the headless runtime dependencies and RapidOCR code without its GUI OpenCV dependency:

```bash
python -m pip install -r deployment/vercel/backend/requirements.txt
python -m pip install --no-deps rapidocr-onnxruntime==1.2.3
```

Set `STARK_OCR_ENGINE=onnx` before starting the API (`$env:STARK_OCR_ENGINE='onnx'` in PowerShell; `export STARK_OCR_ENGINE=onnx` in bash). This option is exercised in backend tests and the hosted deployment.

## Configuration and models

No environment file is needed for default local use. Configure the API through environment variables; [`.env.example`](.env.example) documents optional Compose settings. Uvicorn does not automatically load that file.

| Variable | Purpose / default |
|---|---|
| `STARK_DATA` | Data directory; defaults to repository `data/` locally |
| `DATABASE_URL` | SQLAlchemy database URL; defaults to SQLite; PostgreSQL is mandatory on Vercel |
| `STARK_NLI_DIR` / `STARK_MODEL_DIR` | Override local NLI / embedding model directories |
| `STARK_NLI_ENABLED` | `1` by default; `0` explicitly selects rules-only contradiction detection |
| `STARK_OCR_ENGINE` | `onnx` selects RapidOCR; otherwise Tesseract / Windows OCR is used when available |
| `AI_BASE_URL`, `AI_MODEL`, `AI_API_KEY` | Optional OpenAI-compatible extraction endpoint and private server-side credentials |
| `API_URL` | Next.js proxy destination; defaults to `http://127.0.0.1:8000` locally; required on Vercel |

The setup scripts download immutable revisions and verify SHA-256 checksums. Model binaries are excluded from Git.

| Model | Role | Pinned revision |
|---|---|---|
| [`cross-encoder/nli-MiniLM2-L6-H768`](https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768) | Local entailment / contradiction / neutral relations | `b95119ce93d3e065de6214e38cd4a97b0f2f2c6d` |
| [`sentence-transformers/all-MiniLM-L6-v2`](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | Semantic retrieval, combined with BM25 | `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` |

Both models carry Apache-2.0 licenses. Public revision/hash manifests are in [artifacts](artifacts). Without embedding files, retrieval visibly falls back to BM25 and character similarity. Without NLI, rule-based conflicts remain available and missing model coverage is reported.

The optional extraction provider must support chat completions and JSON response format. Outputs undergo schema, quote-span, and grounding validation; failures fall back to visibly labeled local extraction. Existing claims retain provenance. **Real external LLM quality is unverified**; controlled adapter responses are tested. Configuring a remote endpoint sends evidence to that endpoint. Keep credentials server-side and out of Git.

## Evaluation and verification

The benchmark contains **44 English development pairs**: the original 24 plus 20 NLI challenge/control pairs. Labels live in `evaluation/`, outside inference and the HTTP application.

| Dataset / detector | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original 24 / rules | 10 | 0 | 2 | 12 | 1.0000 | 0.8333 | 0.9091 |
| Original 24 / rules + NLI | 12 | 0 | 0 | 12 | 1.0000 | 1.0000 | 1.0000 |
| Additional 20 / rules + NLI | 9 | 0 | 1 | 10 | 1.0000 | 0.9000 | 0.9474 |
| **Combined 44 / rules + NLI** | **21** | **0** | **1** | **22** | **1.0000** | **0.9545** | **0.9767** |

- **102/102** extracted citation spans resolve exactly in the primary evaluation.
- **10/10** development hypothesis relation fixtures are correct, with **10/10** valid citations.
- **12** seeded NLI API probes: 6/6 positives detected, 0/6 false positives, 24/24 valid citations.
- **20** generated property API probes: 10/10 positives detected, 0/10 false positives, 120/120 valid citations.
- Verified delivery includes **28 backend tests**, **3 local browser workflows**, TypeScript and production builds, plus a separate **public hosted browser workflow** and real HTTPS API verification on Vercel.
- The complete [GitHub Actions run on Ubuntu](https://github.com/sai-jaswanth/STARK/actions/runs/50388511152) also passes with real models, portable OCR, all evaluation runners, and Chromium workflows against the production build.

These are small development fixtures, **not blind external validation or general-world accuracy**. Guards were refined after inspecting challenge failures. One all-versus-one quantifier case remains a false negative because directional NLI scores disagree. Citation validity measures span resolution, not interpretation correctness. NLI scores are uncalibrated relation scores.

Read [validation scope and reproduction](docs/VALIDATION.md), the [primary results](evaluation/results.json), [hypothesis results](evaluation/hypothesis-results.json), and [hosted verification](artifacts/cloud-verification.json). Reruns overwrite evaluation JSON with actual new measurements; timings depend on the machine and include only the scope recorded in each file.

### Run the checks

With the virtual environment active and both models installed:

```bash
python -m pytest backend/tests -q
python -m evaluation.run
python -m evaluation.hypotheses
python -m evaluation.nli_api
python -m evaluation.integration
npm run typecheck --prefix frontend
npm run build --prefix frontend
```

With the API and frontend running on ports 8000/3000:

```bash
npm exec --prefix frontend -- playwright install chromium
npm run test:e2e --prefix frontend
```

Browser tests use installed Edge on Windows and Playwright Chromium elsewhere. Override with `STARK_BROWSER_CHANNEL=chromium` if needed. Portable OCR tests require the optional OCR installation above; otherwise that test is explicitly skipped. The [CI workflow](.github/workflows/ci.yml) installs portable OCR and real models, then runs backend tests, evaluations, frontend checks, and browser workflows against an isolated local workspace.

## Deploy

### Vercel + Neon

The live application uses **two Vercel projects**: Next.js and FastAPI, with **Neon PostgreSQL** for investigations and immutable original archives. The frontend proxies `/api/*` to the backend. No password prompt is present.

Deployment preparation copies only application source and required public assets, excluding local evidence, credentials, environments, and caches. Pinned models are downloaded and checksum-verified during the backend build. See the complete [Vercel deployment guide](docs/VERCEL.md) for packaging, database configuration, commands, limits, and smoke tests.

The current deployment was published through the CLI. Creating this GitHub repository does not itself configure automatic Vercel Git deployments.

### Docker Compose

```bash
# Copy .env.example to .env and set your local Compose configuration.
docker compose up --build
```

Compose defines PostgreSQL, a Tesseract-enabled FastAPI service, and a production Next.js frontend with persistent volumes. **Docker Compose has not been runtime-verified in the delivery environment.** The actual Vercel/PostgreSQL deployment is separately verified. For existing Compose evidence volumes, install NLI with `docker compose exec backend python -m scripts.setup_nli`; an image rebuild does not repopulate an existing mounted volume.

## Repository guide

```text
STARK/
├── backend/
│   ├── stark/           # API, persistence, extraction, NLI, reasoning, storage
│   └── tests/           # Workflow, model, hypothesis, archive, OCR tests
├── frontend/
│   ├── app/             # Next.js investigation workspace
│   └── tests/           # Playwright end-to-end workflows
├── evaluation/          # Independent labeled fixtures, runners, measured JSON
├── deployment/vercel/   # Serverless entrypoint, build config, hosted smoke test
├── scripts/             # Pinned model setup, deploy preparation, hosted checks
├── examples/            # Fictional Aster-9 evidence and a stress injection
├── docs/                # Design, validation, deployment, demo, screenshots
├── artifacts/           # Public manifests, OCR fixture, report, verification
├── .github/workflows/   # Reproducible CI
└── data/                # Local originals, database, models (ignored)
```

| Read next | Purpose |
|---|---|
| [Architecture](ARCHITECTURE.md) | Components, data flow, storage, security boundaries, tradeoffs |
| [NLI and hypotheses](docs/NLI_AND_HYPOTHESES.md) | Relation semantics, guards, abstention, dependency counts, coverage caps |
| [Validation](docs/VALIDATION.md) | Measured results, known miss, verification limits |
| [Vercel deployment](docs/VERCEL.md) | Reproduce the hosted setup and run actual hosted checks |
| [Demo script](docs/DEMO.md) | A three-minute walkthrough and live challenge |
| [Sample exported report](artifacts/aster9-investigation.md) | A real generated report from the fictional case |
| [Contributing](CONTRIBUTING.md) | Development agreements and verification commands |
| [Task status](TASKS.md) | Implemented features and remaining limitations |
| [Third-party notices](THIRD_PARTY_NOTICES.md) | Model and runtime attribution |

## Boundaries

STARK is an investigation aid. It does not establish truth, identify a deceptive witness, certify image authenticity, or determine forensic admissibility. Attribution is supplied by the uploader; source clusters indicate possible dependence. English-oriented extraction and NLI can miss coreference, repeated-event distinctions, paraphrases, and complex narratives. OCR can be wrong. Missing or excluded evidence can change the account.

The Investigator retrieves cited passages; it is not a generative chatbot. There is no autonomous agent loop, internet truth lookup, pgvector index, or GraphRAG integration. External LLM quality, macOS execution, and Docker/Tesseract deployment are not claimed as verified.

The hosted workspace is intentionally public and has no user isolation. Keep sensitive investigations on an appropriately controlled instance. Preserve originals and review every consequential interpretation against its cited source.
