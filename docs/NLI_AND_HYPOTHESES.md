# NLI and competing hypotheses

STARK supplements its property rules with real local natural-language inference and an evidence-backed hypothesis workspace. No hosted model or API key is required.

## Model and reproducibility

- Model: [cross-encoder/nli-MiniLM2-L6-H768](https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768), Apache-2.0.
- Revision: `b95119ce93d3e065de6214e38cd4a97b0f2f2c6d`.
- Weights: official `onnx/model_quint8_avx2.onnx`, 82.8 MB, SHA-256 `44391a5241a62e0083c1a8899a71e69a092b95aea5ba89e14062925468eceac7`.
- Runtime: ONNX Runtime CPU, two inference threads; no PyTorch or GPU required. The tokenizer and label mapping come from the same revision. Setup writes a checksum manifest, and runtime validates its files before inference.

Install using `python -m scripts.setup_nli`. Files live in `data/models/nli`, or use `STARK_NLI_DIR`. Set `STARK_NLI_ENABLED=0` for explicit rules-only operation. The app reports missing/disabled models, inference errors, assessed candidate counts and caps. No downloads occur during investigation requests.

## Contradiction pipeline

1. Preserve exact quotations and page/code-point spans. Broad propositions that cannot be parsed into a specific property are labeled `local-statement`; they are not represented as parsed facts. Legacy records receive an exact-span supplemental view without changing their stored extraction or original bytes.
2. Apply existing normalized-property rules.
3. Retrieve unresolved assertion/quantifier candidates using lexical overlap and optional MiniLM similarity. Embedding similarity selects candidates only.
4. Guard dates, event scope, differently timed locations, qualified language, distinct named people and unspecified existential subsets. “Some workers wore helmets” and “some workers did not” may coexist.
5. Run NLI in both directions. Each direction must reach **0.85 contradiction score** before promotion. Scores are uncalibrated model relation scores, not truth probabilities. Directional disagreement remains an ambiguity, not a detected contradiction.
6. Limit comparison to 96 selected passage pairs. Reject over-budget text rather than silently truncating it. Failures retain rule findings and expose incomplete NLI coverage. A bounded cache avoids repeated inference for unchanged pairs.

The threshold was chosen conservatively before inspecting the expanded challenge predictions; context guards were improved during development. The model still misses the “all crates sealed” versus “one unsealed” case under this symmetric policy. This remains recorded as a false negative. Context guards are heuristics, not full entity/event resolution.

## Competing accounts

The Hypotheses view derives alternative accounts from connected conflicts between actual source statements. It does not invent causal stories. Each statement retains seed claim identifiers and an alternative-set identity. Up to 12 evidence-derived accounts are shown, with truncation reported. An investigator can save up to 12 additional hypotheses, including keeping a derived account for later exclusion tests.

The `hypotheses` database table persists investigator statements per case. `POST /cases/{id}/hypotheses` validates and saves them. Forks copy these statements to the new investigation. Analysis recomputes their relations whenever evidence changes or is excluded.

Relations are `supports`, `challenges`, `neutral`, `context-different`, or `unresolved`. Exact statements and matched normalized properties can resolve a relation deterministically; otherwise the actual NLI model evaluates evidence → hypothesis entailment and bidirectional contradiction. Multi-property hypotheses require all parsed properties for rule-based support. Qualified or failed assessments remain unresolved.

Every evaluated relation links to a claim, document and source cluster. Counts deduplicate supporting and challenging source clusters. A cluster may contain both: it is exposed as mixed and is never counted as independent corroboration. There is no numerical truth score, posterior probability, automatic winner or claim that uncontested accounts are established facts.

Each hypothesis assesses at most 24 relevant unique passages, with eligible/evaluated counts. Neutral means the evaluated statement neither supports nor challenges the account; unresolved means insufficient relevance, qualifying language, model uncertainty or failure. Unretrieved passages are not treated as negative evidence. Exclusion baseline counts appear alongside current counts for saved hypotheses. Markdown exports include candidate accounts, evidence relations, citations, model identity and coverage.

## Evaluation

Run `python -m evaluation.run`, `python -m evaluation.hypotheses` and `python -m evaluation.nli_api`. Labels are read only by those evaluators and never sent to the inference pipeline. The source of record is the generated JSON, with the previous rules-only results preserved separately.

The hypothesis fixtures distinguish logically neutral evidence from low-confidence unresolved evidence. During evaluator development, the unrelated jacket/delivery example was corrected from the generic “unresolved” category to the model's defined “neutral” relation. These are development evaluations, with explicit limitations in each result file. See [validation](VALIDATION.md).
