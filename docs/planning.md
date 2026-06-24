# TakeMeter — Planning

A fine-tuned text classifier that measures **discourse quality** in online skincare
communities. Given a comment, it predicts whether the comment is grounded
*analysis*, a confident *hot_take*, or an emotional *reaction*.

---

## 1. Community

**Source:** a mix of three public skincare subreddits — **r/AsianBeauty**,
**r/SkincareAddiction**, and **r/30plusskincare**. Comments are drawn from threads
about sheet masks, collagen masks, and ingredient efficacy.

**Why this community is a good fit.** Skincare discourse spans an unusually wide
quality range *on the exact same topic*. Ask "do collagen sheet masks work?" and
you get, side by side: a chemical engineer citing molecule diameters in nanometers,
someone declaring a product "a marketing scam," and someone replying "omg this is
the best one I've ever tried!!!!". That spread — rigorous reasoning, confident
verdicts, and pure emotion all aimed at one question — is exactly what makes the
classification task interesting and non-trivial. The distinction also matters to
participants: these subreddits actively police "evidence vs. anecdote," and regulars
can tell a sourced explanation from a hype comment.

---

## 2. Labels

Three mutually exclusive labels. The dividing question is **what kind of support the
comment offers for its claim**: a mechanism/fact, nothing (just a verdict), or a
feeling.

### `analysis`
A comment whose claim is **grounded** — either by (a) a mechanism / ingredient science
/ specific verifiable fact (molecule size in nm/Da, pH, absorption, what an ingredient
does), **or** (b) specific first-hand testing and results ("I tested X and here is what
specifically happened / a realistic, detailed review"). The value is in the **grounding**
— reasoning, evidence, or concrete tested results — not in the verdict itself. The
grounding must be presented confidently and concretely, not hedged or guessed.

- *"Collagen has an average diameter of 1.6 nanometers. A human pore averages way
  smaller... so it can't be absorbed."* (mechanism)
- *"Sheet masks work by trapping the liquid against the skin and preventing it from
  drying out, so your skin has time to absorb it more."* (mechanism)
- *"I tried the Biodance mask and saw immediate brightness, but it was gone by the next
  day — a regular hydrating sheet mask gives the same result for less."* (tested + specific)

> **Definition note (spec drift, logged 2026-06-22):** the original spec scoped
> `analysis` to *mechanism/ingredient science only*. During annotation the applied
> boundary widened to also include **specific first-hand testing/results** ("tested and
> told"). Definition (b) above reflects that applied rule. See `label_analysis.md` and
> the README spec-reflection.

### `hot_take`
A confident **verdict, claim, or product recommendation asserted without supporting
mechanism**. It may draw on personal experience, but it *states* rather than *argues* —
another reader could act on it, but couldn't check it. Includes "scam" / "best" /
"redundant" claims and bare product recs.

- *"This mask in particular is a marketing scam."*
- *"In my experience, the only difference between cheap and not cheap is really how
  long the mask stays saturated on your face."*

### `reaction`
An immediate, **emotional, in-the-moment response**. The comment is expressing a
*feeling* — delight, disgust, surprise — rather than making a claim or argument. Often
exclamatory. Also covers hedged, unsure musing ("my gut reaction is...") that doesn't
actually commit to a verifiable claim.

- *"round lab dokdo water gel mask!!!!! omg! it's the best one i have ever tried"*
- *"I can't stand them. The fussiness, the sliminess, the cold feeling on my face..."*

**Label spelling:** lowercase `analysis`, `hot_take`, `reaction` everywhere (matches
the notebook label map).

---

## 3. Hard Edge Cases

The two boundaries that generate almost all the ambiguity, with the decision rules
locked in from real examples in our data.

### Boundary A — `hot_take` vs `reaction`
Both are personal and evidence-free, so they're easy to confuse.
**Rule:** if the comment is primarily *emotion/feeling* ("omg!", "I'm shocked",
"I love how it feels") → `reaction`. If it's an *evaluative claim, verdict, or
recommendation* someone else could act on ("X is the best", "this is a scam",
"cheap vs. expensive only differ in...") → `hot_take`.

### Boundary B — `analysis` vs (`reaction` / `hot_take`)
The trap is **science vocabulary without genuine, backed-up reasoning**.
**Rule:** using technical words is not enough. The comment must present a mechanism
or fact *confidently and as established*. If the writer hedges, admits they're unsure,
or only gives a vague/decorative version of the mechanism, it is **not** `analysis`.

#### Three genuinely difficult examples and what we decided

1. **The chemical-engineer hydrolysis comment** — explains hydrolysis in detail
   (H₂O → H⁺ and OH⁻ ions breaking bonds) but closes with *"My gut reaction is...
   I have not read into studies."*
   → **`reaction`.** Despite the science vocabulary, the writer explicitly hedges and
   doesn't commit to a backed-up claim about whether collagen works. It's a simple,
   unsure musing, not established reasoning. (This is the canonical case for Boundary B.)

2. **"Dear Klairs... No scent, no alcohol, no gimmick. Just goodies like ceramides,
   panthenol, beta-glucan, allantoin. Calmed my red skin in one day."**
   → **`hot_take`.** It *names* ingredients but doesn't explain how any of them work —
   the ingredient list is decorative, and the comment is fundamentally a confident
   positive verdict on a product. Naming ≠ analysis.

3. **"short answer no. collagen is a heavy molecule to penetrate the skin... this mask
   in particular is a marketing scam."**
   → **`hot_take`.** It gestures at a mechanism (collagen too heavy → sits on top), but
   it's a one-line assertion with an accusatory "scam" framing; the mechanism is
   decorative support for a verdict, not genuine reasoning. Borderline with `analysis`,
   resolved by the decorative-evidence rule.

---

## 4. Data Collection Plan

- **Where:** public comments copied manually from threads in r/AsianBeauty,
  r/SkincareAddiction, and r/30plusskincare (public posts only; no authenticated or
  private content). Manual collection keeps us close to the data.
- **Target:** **≥ 200 labeled comments** in a single CSV (`text`, `label`, `notes`),
  aiming for **roughly balanced** labels — at least ~25–30% each, never one label
  above 70%. Current pilot of 41 sits at `analysis` 37% / `hot_take` 39% /
  `reaction` 24%.
- **Format:** one combined CSV (not pre-split); the Colab notebook does the
  70/15/15 train/val/test split.
- **If a label is underrepresented after 200:** `reaction` is the most likely to lag,
  so we'll deliberately mine threads that attract emotional replies (product-love
  threads, "what's your holy grail" posts) and collect more of that class rather than
  down-sampling the others. We will not create a catch-all "other" bucket.

---

## 5. Evaluation Metrics

Accuracy alone is insufficient because (a) the task is subjective and (b) the classes
aren't perfectly balanced, so a model could score decently by leaning on the majority
class. We will report:

- **Overall accuracy** — headline number, comparable across both models.
- **Per-class precision, recall, and F1** — the core metrics. We specifically care that
  every class, including the smaller `reaction` class, has usable F1; a model that
  quietly ignores one label will show it here even if accuracy looks fine.
- **Confusion matrix** — to see the *direction* of errors. Our hypothesis is that the
  hardest confusions will be `hot_take ↔ reaction` (Boundary A) and `analysis →
  hot_take` (science-flavored verdicts). The matrix tells us whether the model learned
  the boundaries we actually designed.
- **Baseline vs. fine-tuned, same test set** — to quantify whether fine-tuning helped.

---

## 6. Definition of Success

- **Minimum bar:** the fine-tuned model **beats the zero-shot Groq baseline** on overall
  accuracy *and* on macro-F1, and every per-class F1 is **≥ 0.60** (no class is being
  ignored).
- **"Genuinely useful" bar:** overall accuracy **≥ 0.75** with **macro-F1 ≥ 0.70**, and
  the only systematic confusion is the genuinely-hard `hot_take ↔ reaction` boundary —
  i.e., the model reliably separates *grounded* discourse (`analysis`) from
  *ungrounded* discourse (`hot_take` + `reaction`), which is the distinction the
  community actually cares about.
- **Reality check:** because this is a subjective task on a few hundred examples,
  anything **> 0.95** accuracy is treated as a red flag for label leakage or
  too-easy labels, not a win.

---

## AI Tool Plan

There's no application code to generate here, so AI assistance is focused on the three
places it genuinely helps on a labeling/evaluation project.

### Label stress-testing
Give an LLM (Claude) the three label definitions and the Boundary A/B rules above and
ask it to generate 8–10 comments that deliberately sit *between* two labels (e.g.
science vocabulary used hedgingly, a recommendation with one decorative stat). If any
of them can't be classified cleanly with the current rules, the rules get tightened
**before** annotating all 200. *(The three edge cases in Section 3 already came out of
this kind of stress-testing against real comments.)*

### Annotation assistance
Optional pre-labeling: an LLM may be given the definitions and a batch of unlabeled
comments to assign a first-pass label, which a human then **reviews and corrects one by
one** — skimming is not allowed. Any pre-labeled batch will be tracked (a flag/note in
the CSV) and **disclosed in the README's AI usage section**. If pre-labeling proves
noisier than hand-labeling, we drop it.

### Failure analysis
After fine-tuning, paste the list of misclassified test examples into an LLM and ask it
to surface *patterns* (shared length, sarcasm, a recurring confused label pair, short
low-information posts). Every proposed pattern is then **verified by re-reading the
actual examples** before it goes in the evaluation report — the LLM proposes, we
confirm, and we note anything we had to discard.

---

## Status / Changelog

- **2026-06-22** — Community + labels finalized. Pilot of 41 comments labeled
  (`analysis` 15 / `hot_take` 16 / `reaction` 10). Label spelling normalized to
  lowercase. Edge-case rules (Boundary A/B) locked.
- **2026-06-22** — Scaled to ~207 labeled comments via Reddit `.json` extraction +
  Groq 8B pre-label + full human review (159 reviewed, overrode 17 ≈ 11%, dropped 3,
  10 backfilled). Final balance ≈ `analysis` 35% / `hot_take` 34% / `reaction` 31%.
  `analysis` definition widened to include first-hand testing (see Definition note in
  §2). Label findings recorded in `label_analysis.md`. Next: Milestone 4 baseline.
