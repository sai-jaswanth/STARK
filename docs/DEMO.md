# Three-minute demo / The record can be challenged

## 0:00–0:25 — The problem
“A conventional document assistant tells you what the documents say. STARK asks whether the accounts can coexist, whether sources are independent, and whether the finding survives a challenge.”

Open the Aster-9 fictional investigation. Point to computed counts and the evidence graph. State that every number comes from uploaded evidence.

## 0:25–0:55 — Claim DNA
Open Evidence vault → dispatch record → departure claim. Show the exact quotation highlighted in its source transcription, page and character range, engine label, SHA-256 and original download. “This is a reported claim. The citation is a navigable evidence chain.”

## 0:55–1:20 — Contradictions with context
Open Contradictions. Compare 21:14 and 22:40, North Gate and South Gate. Open both citations. Then show the planned 20:50 departure in Timeline and the approximate crate count in Context & ambiguity. “A schedule differing from an observation is not automatically a contradiction.”

## 1:20–1:40 — False corroboration
Open Source provenance. Show the witness/wire cluster and reasons. “Three documents can repeat one narrative. We show possible dependencies, not a fabricated independence score.”

## 1:40–2:20 — Live Truth Stress Test
Create an isolated laboratory. Invite a judge to choose a departure time and gate. Type a fresh report:

```text
Incident date: 2025-11-06
The Aster-9 convoy departed at 23:17 on 2025-11-06 from West Gate.
The Aster-9 convoy carried 14 sealed crates.
```

Inject. Observe actual deltas, inspect conflicts, and return to the original case to show it is preserved. No answer labels reach the detector. Text and image uploads can also be used in the fork.

## 2:20–2:45 — Counterfactual
In the lab, exclude the injected report. Show baseline/current counts, surviving properties and single-cluster dependencies. Restore it. “A conflict disappearing does not prove the remaining claim. It tells us what the conclusion depends on.”

## 2:45–3:00 — Evidence-backed delivery
Ask “When did the convoy leave?” in Investigator. Show cited verbatim passages and competing accounts. Export the report. Close with measured benchmark F1 and citation validity from `evaluation/results.json`, explicitly calling it a small development benchmark: the original identity/implicit-negation misses are now detected, while an expanded quantifier case remains unresolved.

## Preparation
Run verification, keep the API and frontend running, open the demo case, and clear prior exclusions. Internet is unnecessary after the model and fonts are cached. The font fallback works offline. Do not imply an LLM is connected when local rules are active. The strongest demo moment is the judge choosing an unfamiliar injection.

## NLI / competing-hypothesis demonstration

Create a case with two files. First: `The driver was Ivo Hart.` and `No vehicle crossed the bridge that night.` Second: `The driver was Nira Solan.` and `A truck crossed the bridge that night.` Open Contradictions to inspect the two model-detected conflicts and exact quotations. Open Hypotheses to compare the derived alternatives. Save `The driver was Ivo Hart.` as an investigator hypothesis. Fork the laboratory and inject `The driver was Sera Quinn.`; inspect the added NLI conflicts and challenging source clusters. Exclude the two competing reports and show the saved hypothesis's challenge count fall to zero alongside its baseline count. Explain that this changes evidential support, not truth. Export the report.
