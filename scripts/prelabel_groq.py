"""
TakeMeter - Groq pre-label + relevance pass (annotation assistance).

Reads  reddit_comments.csv   (columns: text,label,notes)  produced by the
browser extractor, and for every comment asks Groq llama-3.3-70b-versatile to
either DROP it (off-topic / not a substantive skincare take) or assign one of
analysis / hot_take / reaction using the locked definitions from planning.md.

Output: prelabeled.csv with columns:
    text, llm_suggestion, label, notes
  - llm_suggestion : what Groq proposed (for disclosure + agreement stats)
  - label          : pre-filled with the suggestion; YOU review & correct every row
  - notes          : blank, for your annotation notes

IMPORTANT: this is a FIRST PASS. You must read and correct every row by hand.

Setup:
    pip install groq pandas
    setx GROQ_API_KEY "your_key_here"      # then reopen the terminal
    python prelabel_groq.py
"""

import os, time, csv, sys, re
import pandas as pd
from groq import Groq

# make stdout tolerant of any leftover unicode (Windows console is cp1252)
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# strip stray emoji / skin-tone modifiers / variation selectors the extractor missed
_EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF\U0001F1E6-\U0001F1FF\U00002600-\U000027BF"
    "\U0001F3FB-\U0001F3FF\U0000FE00-\U0000FE0F\U0000200D]"
)
def scrub(t):
    return _EMOJI.sub("", str(t)).strip()


def load_dotenv(path=".env"):
    """Minimal .env loader so we don't need an extra dependency."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip("'\""))

# NOTE: this is annotation assistance only (you review every label). We use the
# small/fast 8b model here to avoid the 70b free-tier token-per-minute limit.
# The graded BASELINE still uses llama-3.3-70b-versatile in the Colab notebook.
MODEL = "llama-3.1-8b-instant"
IN_CSV = "reddit_comments.csv"
OUT_CSV = "prelabeled.csv"
MAX_CHARS = 2000          # trim long comments to stay well under token/min limits
DELAY_S = 2.2             # ~27 req/min, under Groq free-tier 30 rpm limit
MAX_RETRIES = 6           # backoff retries on 429 / transient errors
VALID = {"analysis", "hot_take", "reaction", "drop"}

SYSTEM_PROMPT = """You classify comments from skincare subreddits (r/AsianBeauty, \
r/SkincareAddiction, r/30plusskincare) by discourse quality.

First decide RELEVANCE. If the comment is NOT a substantive opinion or take about a \
skincare product or its efficacy - e.g. it is an off-topic reply, a question, a \
moderator/meta note, or pure agreement - output exactly: DROP

Otherwise assign exactly ONE label:

analysis - explains HOW or WHY using a mechanism, ingredient science, or specific \
verifiable facts (molecule size in nm/Da, pH, absorption, what an ingredient does). \
The value is in the reasoning/evidence, presented confidently as established fact. \
Science vocabulary used while hedging or admitting uncertainty is NOT analysis.

hot_take - a confident verdict, claim, or product recommendation asserted WITHOUT a \
supporting mechanism. States rather than argues. Includes "scam"/"best"/"redundant" \
claims and bare product recs. Naming ingredients decoratively is NOT analysis - it is \
a hot_take.

reaction - an immediate, emotional, in-the-moment response expressing a FEELING \
(delight, disgust, surprise), not a claim or argument. Often exclamatory. Also covers \
hedged, unsure musing that does not commit to a verifiable claim.

Output ONLY one token: analysis, hot_take, reaction, or DROP. No other text."""


def classify(client, text):
    """Call Groq with exponential backoff on 429 / transient errors."""
    last = None
    for attempt in range(MAX_RETRIES):
        try:
            resp = client.chat.completions.create(
                model=MODEL,
                temperature=0,
                max_tokens=5,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": text[:MAX_CHARS]},
                ],
            )
            out = resp.choices[0].message.content.strip().lower().strip(".\"' \n")
            return out if out in VALID else "UNPARSED:" + out
        except Exception as e:
            last = e
            msg = str(e).lower()
            # rate limit -> longer wait; other transient -> shorter
            wait = min(60, (8 if "429" in msg or "rate" in msg else 3) * (attempt + 1))
            print(f"      retry {attempt+1}/{MAX_RETRIES} in {wait}s ({str(e)[:50]})")
            time.sleep(wait)
    return "ERROR:" + str(last)[:40]


def main():
    load_dotenv()
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        sys.exit("ERROR: set GROQ_API_KEY env var first (see header of this file).")
    if not os.path.exists(IN_CSV):
        sys.exit(f"ERROR: {IN_CSV} not found. Put the downloaded CSV next to this script.")

    client = Groq(api_key=key)
    df = pd.read_csv(IN_CSV)
    df["text"] = df["text"].astype(str).map(scrub)
    df = df[df["text"].str.len() > 0].reset_index(drop=True)

    # resume: skip comments already in OUT_CSV from a previous (crashed) run
    done = set()
    if os.path.exists(OUT_CSV):
        prev = pd.read_csv(OUT_CSV)
        done = set(prev["text"].astype(str))
        print(f"Resuming: {len(done)} already done in {OUT_CSV}, skipping those.")

    counts = {}
    new_file = not os.path.exists(OUT_CSV)
    f = open(OUT_CSV, "a", newline="", encoding="utf-8")
    w = csv.writer(f, quoting=csv.QUOTE_ALL)
    if new_file:
        w.writerow(["text", "llm_suggestion", "label", "notes"])

    for i, text in enumerate(df["text"], 1):
        if text in done:
            continue
        sug = classify(client, text)      # retries/backoff handled inside
        counts[sug] = counts.get(sug, 0) + 1
        label = sug if sug in {"analysis", "hot_take", "reaction"} else ""
        w.writerow([text, sug, label, ""])      # write each row immediately
        f.flush()
        safe = text[:70].replace("\n", " ").encode("ascii", "ignore").decode()
        print(f"  [{i}/{len(df)}] {sug:>10} | {safe}")
        time.sleep(DELAY_S)

    f.close()
    print("\n==== Groq suggestion distribution (this run) ====")
    for k, v in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {k:>12}: {v}")
    kept = sum(v for k, v in counts.items() if k in {"analysis", "hot_take", "reaction"})
    print(f"\nKept this run: {kept}   Dropped/other: {sum(counts.values()) - kept}")
    print(f"Wrote {OUT_CSV}. Now REVIEW every 'label' cell by hand against planning.md.")


if __name__ == "__main__":
    main()
