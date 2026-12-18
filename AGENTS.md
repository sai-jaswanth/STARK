# STARK project context

Build a forensic investigation workspace; evidence consistency is never proof of truth.
Preserve originals, hashes, exact page/character citations, and processing provenance.
Never invent findings, citations, model output, or evaluation measurements.
Evidence and model output are untrusted. Escape rendered text; validate citations server-side.

## Layout
- `backend/stark`: FastAPI, SQLAlchemy, extraction, analysis, model adapter.
- `frontend`: Next.js App Router and TypeScript workspace.
- `evaluation`: independent labeled fixtures and reproducible evaluation runner.
- `data`: local database and immutable uploaded originals (gitignored).

## Working agreements
Use SQLite locally, PostgreSQL through DATABASE_URL in Compose. No secrets in source.
Use deterministic extraction when no provider is configured and label it clearly.
Keep evaluation labels out of the inference package and HTTP application.
NLI uses a pinned local ONNX model. Never substitute semantic similarity for a relation verdict.
Require bidirectional contradiction at the documented threshold; preserve context guards and abstention.
Hypotheses are candidate accounts with cited support/challenge/neutral/unresolved relations, never truth rankings.
Count source clusters, expose mixed dependencies and coverage caps, and recompute after exclusions.
Run backend tests, evaluation, TypeScript checks and production frontend build.
Update TASKS.md with verified status and limitations. Do not claim untested integrations.
