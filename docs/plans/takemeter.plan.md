# TakeMeter — Data Collection Plan

Scope of this doc: **how** to collect and label ~200 comments. No implementation code
here — that comes in `/mock-test`.

---

## Calibration (quick inline)

- **What it's for:** a graded course project (AI201 Project 3). POC-quality deliverable
  that ships to a **public GitHub repo**.
- **Time budget:** Milestone 3 (data) is ~3–4h of the ~9–11h total.
- **Depth:** "good enough to train a usable classifier and analyze it honestly" — not a
  production scraper. Lowest-effort *reliable* path wins.
- **User skill:** not a heavy coder; wants minimal, robust tooling they don't have to
  babysit.

---

## Scope & Decisions

### Goal
Turn three subreddits' worth of scattered comments into **one clean CSV** of ≥ 200 rows
(`text`, `label`, `notes`), roughly balanced across `analysis` / `hot_take` /
`reaction`, with off-topic reply-noise and PII removed. Already have 41 labeled in
`classified_data.xlsx` to fold in.

### Sub-problem 1 — Gather raw comments
**Chosen: semi-automated helper using Reddit's public `.json` endpoints.**
- Append `.json` to any thread URL → full comment tree as structured data. No Reddit
  account, no API key, no PRAW app setup.
- User supplies the thread URLs (already has them). Helper fetches each, walks the
  comment tree, and emits rows.
- Polite rate limiting (~1 request / 1–2s) + a descriptive `User-Agent` header.
- **Rejected alternatives:** PRAW (needs app credentials — overkill for 200 rows);
  Pushshift (effectively defunct since 2023); pure manual copy-paste (kept as the
  fallback, not the primary).

### Sub-problem 2 — Filter the noise (the hard part)
Deeper replies are often non-takes ("same!", "where'd you buy?", "thanks"). Two stages:

**Stage 1 — rule-based, inside the helper (free, deterministic):**
- Drop `[deleted]`, `[removed]`, AutoModerator / bot accounts, empty bodies.
- Drop very short comments (< ~12 words / < ~80 chars).
- Drop pure-link comments and bare "@user" / "thanks" / "same lol" one-liners.
- **Strip PII:** keep comment *body only* — no usernames, no permalinks, no IDs.
- Keep a `depth` column (top-level vs. reply) as a hint, but **do not** filter on depth
  alone — good analysis often lives in deep replies.

**Stage 2 — relevance + pre-label, one LLM pass:**
- For each surviving comment ask: *"Is this a substantive take about a skincare product
  or its efficacy?"* → if no, mark `DROP`; if yes, assign
  `analysis` / `hot_take` / `reaction` from the locked definitions in `planning.md`.
- This single pass **does double duty**: removes off-topic replies *and* produces the
  first-pass labels.

### Sub-problem 3 — Label & finalize
**Chosen: pre-label + human review.**
- Human reviews **every** kept comment, correcting the LLM's label against the
  definitions and the Boundary A/B edge rules in `planning.md`. No rubber-stamping.
- Comments that gave genuine pause get a note in the `notes` column (feeds the
  "difficult examples" writeup).
- Merge the existing 41 labeled rows in; de-dup; confirm no label > 70% and each
  ≥ ~25%. `reaction` is the likely laggard → deliberately pull from emotional threads
  ("holy grail", "what do you love") to top it up.
- **Disclosure:** LLM pre-labeling is declared in the README AI-usage section (already
  in the AI Tool Plan).

### Ethics & legality
- **Source:** Reddit public `.json`. Low-volume academic collection with polite
  rate-limiting + a real User-Agent is acceptable. We are not running a commercial or
  high-volume scrape.
- **PII:** none stored — body text only, usernames/permalinks dropped at Stage 1.
- **Publish to public GitHub? Yes, with the above mitigation.** The assignment expects
  the labeled CSV committed. We store only comment body + label (no author identity),
  which is the standard, low-risk form for this kind of dataset. If any comment still
  contains self-identifying personal detail, drop it during review.

### Estimates
- Write + test helper (in `/mock-test`): ~30–40 min.
- Run collection over ~15–25 user-supplied threads: a few minutes; yields ~300–600 raw
  → ~250–300 after Stage 1.
- Stage 2 LLM pass: ~5–10 min.
- Human review of ~200: ~1–1.5h.
- **Total ≈ 2.5–3h** — inside the 3–4h Milestone 3 budget.

### Risks + pre-decided fallbacks
- **Reddit blocks default agent / 429 rate-limit** → set a descriptive User-Agent and
  back off to ~1 req/2s; if still blocked, open each `<url>.json` in a browser and save,
  or fall back to manual copy-paste for the affected threads.
- **Too few comments after filtering** → loosen the length threshold, or add more
  threads (especially for `reaction`).
- **LLM pre-labels too noisy / anchoring bias** → drop to pure-manual labeling; the
  helper + Stage-1 filter still save all the copy-paste effort.
- **Class imbalance after 200** → targeted top-up from emotional threads; never a
  catch-all "other" label.

### Open questions for the user
1. Roughly how many thread URLs do you have, and are they saved somewhere I can read
   (a file / list)?
2. Which LLM for the Stage-2 pass — Groq (already in your stack) or Claude?
3. Confirm pre-label+review (default) vs. pure-manual labeling.

---

## Next step
Review this doc. When you're happy, run **`/mock-test`** — I'll build a tiny probe that
pulls *one* of your threads end-to-end (fetch → Stage-1 filter → a few sample
pre-labels) so we can confirm the approach on real data before scaling to all 200.
