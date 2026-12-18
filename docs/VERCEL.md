# Deploy STARK on Vercel

The verified deployment uses two ordinary Vercel projects: Next.js for the frontend and FastAPI for the backend. Neon supplies durable PostgreSQL. The frontend proxies `/api/*` to the backend production alias.

- [Live workspace](https://stark-forensics.vercel.app)
- [API health](https://stark-forensics-api.vercel.app/health)
- [Observed verification](../artifacts/cloud-verification.json)

The workspace is public, with no password or user isolation. Anyone with its URL can read and modify investigations and download originals. Deploy this configuration only for evidence intended to be shared.

## 1. Prepare clean deployment directories

Use Python 3.13 and the virtual environment from the local setup. Install portable OCR dependencies if not already present:

```bash
python -m pip install -r deployment/vercel/backend/requirements.txt
python -m pip install --no-deps rapidocr-onnxruntime==1.2.3
python -m scripts.prepare_vercel --destination ../stark-vercel
```

The destination must be empty. The script creates `backend/` and `frontend/` staging directories without copying databases, uploaded originals, secrets, local environments, or caches. It vendors the installed RapidOCR code/models and its MIT notice for headless Linux execution. Preparation metadata is written under ignored `data/`.

Pinned NLI and retrieval models are downloaded and checksum-verified in the remote backend build. They are not uploaded from your local investigation directory or committed to Git.

## 2. Configure and deploy the backend

Install the [Vercel CLI](https://vercel.com/docs/cli) and sign into your account. From the generated backend directory, create/link a dedicated project. Provision a Neon PostgreSQL database using Vercel Marketplace or your existing database provider.

```bash
cd ../stark-vercel/backend
vercel link
vercel env add DATABASE_URL production
vercel --prod
```

Enter the database URL through the CLI prompt or dashboard; never place the credential in source, README commands, screenshots, or Git. If a Marketplace integration already supplies `DATABASE_URL`, do not duplicate it. Confirm your account's plan and provider terms before provisioning resources.

The entrypoint and runtime configuration are in [deployment/vercel/backend](../deployment/vercel/backend). Python 3.13, a 300-second function duration, database original storage, and ONNX OCR are configured there. Hosted startup rejects SQLite because serverless filesystems are ephemeral. `/tmp` is used for processing, while originals and case records remain in PostgreSQL.

Open the deployed backend's `/health`. Confirm NLI availability, semantic search, and `auth_required: false` before continuing. A missing database or failed model download must be fixed rather than presented as a verified deployment.

## 3. Configure and deploy the frontend

From the generated frontend directory, link a separate Next.js project and set `API_URL` to the actual deployed backend production URL, without a trailing `/api` path:

```bash
cd ../frontend
vercel link
vercel env add API_URL production
vercel --prod
```

Enter the backend URL at the prompt. Hosted builds fail if `API_URL` is missing. Keep database and provider credentials on the backend only.

The deployment packager is the supported source boundary for this layout. The current live projects were deployed as CLI snapshots. This repository does not automatically enable Git deployments or silently change existing Vercel project roots. Regenerate an empty staging directory from updated source for each manual deployment.

## 4. Verify the real deployment

Return to the repository root with the virtual environment active:

```bash
python -m scripts.verify_hosted --api https://YOUR-BACKEND.vercel.app --output data/hosted-verification.json
```

This creates fictional investigations and checks public access, actual NLI, saved hypotheses, lab injections, exclusions, original SHA-256 downloads, portable OCR, and report export. It is a functional workflow check, not an accuracy benchmark.

For the hosted browser test, the config expects a staged `hosted-tests` directory. Copy the tracked files into the generated frontend package:

```powershell
# PowerShell; run from the repository root.
New-Item -ItemType Directory -Force ../stark-vercel/frontend/hosted-tests
Copy-Item deployment/vercel/hosted.spec.ts ../stark-vercel/frontend/hosted-tests/
Copy-Item deployment/vercel/hosted.playwright.config.ts ../stark-vercel/frontend/
$env:STARK_TEST_URL='https://YOUR-FRONTEND.vercel.app'
$env:STARK_TEST_IMAGE=(Resolve-Path artifacts/gate-note.png).Path
Set-Location ../stark-vercel/frontend
npm ci
npx playwright test --config hosted.playwright.config.ts
```

On Linux, use the equivalent directory copy commands, export the two environment variables, and install Playwright Chromium. The test checks a fresh public browser context, no password form/cookie, OCR ingestion, citations, original integrity, and persistence after reload.

## Runtime limits and observed build

- Hosted uploads are limited to **4 MiB**; local mode allows 15 MiB. Text PDFs have a 60-page limit; extracted text is capped at 150,000 characters per file.
- Originals use immutable, SHA-256-addressed PostgreSQL binary archives. Laboratory forks share archived bytes; downloads reject hash mismatches.
- The successful source package measured **13,828,514 bytes**. Build-time model downloads kept source under the then-applicable 100 MB Hobby upload limit.
- The successful remote build reported a **482.38 MB** Python bundle before optimization, below the then-applicable 500 MB limit. Dependency or platform changes can affect fit; inspect each new build.
- Cloud inference dependencies pin NumPy 2.2.6, ONNX Runtime 1.22.1, and headless OpenCV 4.11.0.86. RapidOCR is vendored to avoid its GUI OpenCV dependency. Third-party test fixtures are omitted from the runtime bundle.
- Existing local investigations are not automatically migrated. Load the fictional demo or deliberately upload selected shareable evidence.
- No external LLM is configured in the verified hosted deployment. Real provider quality is unverified.

See [validation](VALIDATION.md) for the exact successful workflow scope. Consult current [FastAPI deployment docs](https://vercel.com/docs/frameworks/backend/fastapi) and [function limits](https://vercel.com/docs/functions/limitations) before redeployment; provider limits may change.
