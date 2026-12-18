# Contributing to STARK

Start with the [local setup](README.md#run-locally), [architecture](ARCHITECTURE.md), and repository [working agreements](AGENTS.md). Use fictional evidence when developing or demonstrating the application.

## Development

Run FastAPI on `127.0.0.1:8000` and Next.js on `127.0.0.1:3000`. Keep environments, databases, originals, model weights, and secrets outside Git. Model setup scripts pin revisions and verify checksums.

Keep changes focused. Explain the concrete behavior being changed and how it was verified. Record material limits in [TASKS.md](TASKS.md) and [validation notes](docs/VALIDATION.md).

## Evidence and reasoning invariants

- Preserve original bytes, SHA-256 hashes, exact page/character citations, and processing provenance.
- Treat evidence and model output as untrusted. Escape rendered text and validate citations on the server.
- Keep evaluation labels outside `backend/stark` and HTTP inference inputs.
- Use actual pinned NLI inference for relation verdicts. Retain bidirectional thresholds, context guards, abstention, and visible coverage caps.
- Treat hypotheses as candidate accounts with cited relations. Count source clusters, expose mixed dependencies, and recompute after exclusions. Do not add automatic truth rankings.
- Report measured results honestly, including skipped integrations, development-set bias, and known false negatives.

## Verification

Install both models and activate the virtual environment, then run:

```bash
python -m pytest backend/tests -q
python -m evaluation.run
python -m evaluation.hypotheses
python -m evaluation.nli_api
python -m evaluation.integration
npm run typecheck --prefix frontend
npm run build --prefix frontend
```

Run `npm run test:e2e --prefix frontend` with both services available. Windows uses Edge; other platforms use Playwright Chromium. Install Chromium with `npm exec --prefix frontend -- playwright install chromium` when needed. Portable OCR is optional locally and installed explicitly in CI; see the README.

Runners overwrite evaluation JSON with actual measurements. Review outcome changes separately from machine-dependent timings. Citation validity does not imply a correct interpretation.

Hosted smoke tests create fictional investigations on the target deployment. Use a deployment you control; see [deployment instructions](docs/VERCEL.md). Never publish a database snapshot or credential to reproduce a failure.
