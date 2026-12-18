# STARK delivery status

## Implemented and verified

- [x] Persistent cases, immutable originals, hashes, exact citations, and processing provenance.
- [x] Text/PDF ingestion, Windows OCR, portable ONNX OCR, and image-reuse indicators.
- [x] Evidence vault, claim inspector, graph, timeline, source provenance, and report export.
- [x] Pinned, checksum-verified local NLI with bidirectional 0.85 threshold, context guards, abstention, caps, and visible failures.
- [x] Cited competing accounts and saved investigator hypotheses; source-cluster counts, mixed dependencies, coverage caps, and exclusion recomputation.
- [x] Persisted isolated labs, arbitrary injections, file uploads, exclusions, and baseline comparison.
- [x] Local MiniLM semantic retrieval with BM25 fallback; extractive cited Investigator.
- [x] Independent evaluation labels and reproducible results: 44 contradiction pairs, 10 hypothesis fixtures, 12 NLI API probes, and 20 property API probes.
- [x] 28 backend tests; 3 local production-browser workflows; TypeScript and production build.
- [x] Public Vercel frontend/API with actual Neon PostgreSQL, immutable originals, real NLI, and Linux ONNX OCR.
- [x] Real hosted API workflow and fresh public browser test without password or session cookie.
- [x] Remove the password middleware, session endpoint, signing module, frontend unlock flow, and obsolete hosted password setting as requested.

## Repository presentation

- [x] Comprehensive README with live links, architecture, workflow, setup, configuration, evaluation scope, deployment, and limitations.
- [x] Actual workspace screenshots and downloadable fictional Aster-9 evidence.
- [x] Contribution guide, third-party notices, editor settings, and exclusions for secrets, local evidence, models, caches, and operational records.
- [x] Ubuntu CI definition for actual models/OCR, backend tests, evaluations, TypeScript, production build, and browser workflows.
- [x] Publish the clean source repository at [sai-jaswanth/STARK](https://github.com/sai-jaswanth/STARK).
- [x] Pass the first complete [GitHub Actions run](https://github.com/sai-jaswanth/STARK/actions/runs/50388511152) on Ubuntu: actual models/OCR, backend tests, all evaluation runners, TypeScript, production build, and Chromium browser workflows.

## Known limitations

- One expanded quantifier fixture remains an NLI false negative; directional scores disagree. The conservative threshold is preserved.
- The English development fixtures are small and were used to refine guards. They are not blind external validation or general-world accuracy measurements.
- Real external LLM extraction quality is unverified; controlled adapter responses are tested.
- Docker Compose, Linux Tesseract deployment, and macOS execution are unverified. Vercel/PostgreSQL/Linux ONNX OCR are verified separately.
- Source-cluster inference estimates dependence. Hypotheses remain candidate accounts, without a winning truth ranking.
- No generative chatbot, scene-authenticity certification, autonomous agent loop, pgvector, GraphRAG, or internet truth lookup is claimed.
- Hosted access is intentionally public with no user isolation. Anyone with the link can view and modify the shared workspace and download evidence.

Measured details and reproduction: [docs/VALIDATION.md](docs/VALIDATION.md).
