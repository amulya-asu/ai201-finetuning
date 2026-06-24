# ── TODO: Write your classification prompt ────────────────────────────────
# Your prompt should:
#   1. Name your community and task
#   2. Define each label in plain language (copy from your planning.md)
#   3. Give one example post per label
#   4. Tell the model to output ONLY the label name — nothing else
#
# The model's response must match one of your label strings exactly,
# or the classify_with_groq() function below will mark it as unparseable.
#
# ─────────────────────────────────────────────────────────────────────────
# REPLACE the placeholders below with your actual prompt. As written, this
# skeleton will NOT classify correctly — you must fill it in.

SYSTEM_PROMPT = """
You are classifying comments from skincare subreddits (r/AsianBeauty, r/SkincareAddiction, r/30plusskincare).
Assign each comment to exactly one of the following categories based on discourse quality.

analysis: A claim grounded in either (a) mechanism/ingredient science/specific verifiable fact, or (b) specific first-hand testing and concrete results. The grounding must be presented confidently, not hedged or guessed.
Example: "I tried the Biodance mask and saw immediate brightness, but it was gone by the next day — a regular hydrating sheet mask gives the same result for less."

hot_take: A confident verdict, claim, or product recommendation asserted WITHOUT supporting mechanism or evidence. States rather than argues.
Example: "This mask in particular is a marketing scam."

reaction: An immediate, emotional, in-the-moment response expressing a feeling (delight, disgust, surprise), not making a claim or argument.
Example: "omg! it's the best one i have ever tried"

Respond with ONLY the label name.
Do not explain your reasoning.

Valid labels:
analysis
hot_take
reaction
"""

print("Prompt length:", len(SYSTEM_PROMPT), "characters")