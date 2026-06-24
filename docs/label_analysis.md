# Label Analysis — TakeMeter dataset

Analysis of the labeled dataset after human review (197 rows; ~207 after the 10-row
backfill). Source: `reviewed_groq.csv` (156 reviewed Groq rows) + `hand_done.csv`
(41 hand-labeled). Drop these findings into the README evaluation report.

## 1. Distribution — balanced
| Label | Count | Share |
|---|---|---|
| analysis | 68 | 35% |
| hot_take | 67 | 34% |
| reaction | 62 | 31% |

No class near the 70% ceiling; each well above the 20% floor. Clean training signal.

## 2. Length is a confound to watch
| Label | Median | Mean | Range (words) |
|---|---|---|---|
| analysis | **70** | 95 | 12–387 |
| hot_take | 32 | 48 | 8–246 |
| reaction | 42 | 48 | 9–181 |

`analysis` comments are ~2× longer than the other classes. **Risk:** the model may learn
*"long ⇒ analysis"* rather than *"grounded ⇒ analysis."* Mitigation already in the data:
**9 short analysis (<30 words)** and **20 long non-analysis (>80 words)** force the model
to use content over length. **Evaluation check:** when listing misclassified `analysis`,
note whether the failures are disproportionately the *short* ones — that would confirm a
length shortcut.

## 3. Hardest boundary = analysis ↔ hot_take (confirmed empirically)
Of the 17 labels the human overrode from Groq's 8B pre-labels:

| Groq → Human | Count |
|---|---|
| hot_take → analysis | 5 |
| analysis → hot_take | 4 |
| reaction → hot_take | 3 |
| reaction → analysis | 2 |
| analysis → reaction | 2 |
| hot_take → reaction | 1 |

**9 of 17 overrides sit on the analysis↔hot_take boundary** (Boundary B). The LLM kept
confusing "a verdict with a little backing" for real analysis. **Prediction:** the
fine-tuned DistilBERT will likely show its largest confusion on the same pair — state
this before evaluating, then check the confusion matrix against it.

## 4. Applied definition of `analysis` drifted from the spec
Human override rationales (parenthetical notes), grouped:

- **`analysis`** — "tested and told" (×8), "realistic review of product." → grounding by
  **first-hand testing/results**, not only chemistry.
- **`hot_take`** — "no backup," "very little backing," "suggestion without explanation,"
  "expressing opinion." → verdict/rec with little/no grounding.
- **`reaction`** — "no analysis, agreeing to the analysis instead," "only expression is
  being captured." → emotion or agreement, no claim.

The original spec scoped `analysis` to *mechanism/ingredient science only*. In practice
the applied boundary is broader:

> **analysis** = claim is grounded (mechanism **or** specific first-hand testing/results)
> **hot_take** = verdict/recommendation with little/no grounding
> **reaction** = no claim, just emotion or agreement

`planning.md` §2 has been updated to match. This is a concrete **spec-vs-implementation
divergence** for the README reflection: the written label was narrower than the one the
annotator actually applied.

## 5. AI-usage stat (for README disclosure)
Groq `llama-3.1-8b-instant` pre-labeled 159 comments; the human reviewed all of them and
**overrode 17 (≈11%)** and dropped 3. The override rate is high enough to show genuine
review (not rubber-stamping) and low enough to show the pre-labels were a useful first
pass. Most overrides were on the analysis↔hot_take boundary (§3).
