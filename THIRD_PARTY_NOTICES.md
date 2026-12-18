# Third-party models and runtime components

Model binaries and installed dependencies are not checked into this repository. Their upstream licenses apply independently of this project's source code.

| Component | Use | Upstream license / source |
|---|---|---|
| `cross-encoder/nli-MiniLM2-L6-H768` | Quantized local NLI | [Apache-2.0 model card](https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768) |
| `sentence-transformers/all-MiniLM-L6-v2` | Quantized local retrieval | [Apache-2.0 model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) |
| RapidOCR ONNX Runtime 1.2.3 | Portable transcription; code/models are copied into generated deployment packages only | [RapidOCR / MIT](https://github.com/RapidAI/RapidOCR) |
| ONNX Runtime | CPU inference | [Microsoft / MIT](https://github.com/microsoft/onnxruntime) |

Pinned model revisions and SHA-256 hashes are recorded in `scripts/setup_nli.py`, `scripts/setup_semantic.py`, and public manifests in `artifacts/`. Vercel builds use the same assets through `deployment/vercel/backend/build_models.py`.

The deployment packager preserves the installed RapidOCR wheel's license files and writes a vendoring notice. Preserve upstream notices when redistributing generated packages. Python and JavaScript manifests identify other dependencies; consult their distributions for their license terms.

Aster-9 names, documents, and scenarios are fictional demonstration material. This notice does not assign a license to the project's own source code.
