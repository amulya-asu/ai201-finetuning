"""
TakeMeter - build a balanced ~200-row labeled dataset.

Combines:
  - your hand-labeled rows in classified_data.xlsx
  - the Groq pre-labeled pool in prelabeled.csv (reddit_comments + comments_new)

Steps:
  1. Keep only rows labeled analysis / hot_take / reaction (drop 'drop'/errors).
  2. Drop VERY long comments (likely product-list reviews) UNLESS label == analysis.
  3. Randomly sample per label to reach TARGET_TOTAL, as balanced as possible,
     counting the hand-labeled rows toward each label's quota.
  4. Write takemeter_dataset.csv  (columns: text,label,notes,source,llm_suggestion).

NOTE: groq-sourced rows are PRE-labels you still review by hand. The 'source' and
'llm_suggestion' columns let you see which rows came from the LLM.

Run:  python select_balanced.py
"""

import csv, random, collections, openpyxl

TARGET_TOTAL = 200
LABELS = ["analysis", "hot_take", "reaction"]
LONG_CHARS = 1500        # comments longer than this are dropped unless analysis
SEED = 42

random.seed(SEED)


def load_handlabeled(path="classified_data.xlsx"):
    wb = openpyxl.load_workbook(path)
    ws = wb["Sheet1"]
    out = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        text, label = r[0], r[1]
        if text and label and str(label).strip().lower() in LABELS:
            out.append({"text": str(text).strip(), "label": str(label).strip().lower(),
                        "notes": "", "source": "hand", "llm_suggestion": ""})
    return out


def load_pool(path="prelabeled.csv"):
    out = []
    for r in csv.DictReader(open(path, encoding="utf-8")):
        lab = (r.get("llm_suggestion") or "").strip().lower()
        if lab in LABELS:
            out.append({"text": r["text"].strip(), "label": lab,
                        "notes": "", "source": "groq", "llm_suggestion": lab})
    return out


def main():
    hand = load_handlabeled()
    pool = load_pool()

    # de-dupe pool against hand-labeled and within itself
    seen = {h["text"].lower() for h in hand}
    pool = [p for p in pool if not (p["text"].lower() in seen or seen.add(p["text"].lower()))]

    # drop very long non-analysis comments (product-list reviews)
    before = len(pool)
    pool = [p for p in pool if len(p["text"]) <= LONG_CHARS or p["label"] == "analysis"]
    dropped_long = before - len(pool)

    by_label = {l: [p for p in pool if p["label"] == l] for l in LABELS}
    for l in LABELS:
        random.shuffle(by_label[l])

    hand_counts = collections.Counter(h["label"] for h in hand)
    target_each = TARGET_TOTAL // len(LABELS)

    # initial quota from the LLM pool = target minus what we already hand-labeled
    take = {}
    for l in LABELS:
        need = max(0, target_each - hand_counts.get(l, 0))
        take[l] = min(need, len(by_label[l]))

    # if still short of TARGET_TOTAL, greedily add to whichever final class is
    # smallest and still has pool left (keeps it as balanced as possible)
    def final_count(l):
        return hand_counts.get(l, 0) + take[l]
    while sum(final_count(l) for l in LABELS) < TARGET_TOTAL:
        cands = [l for l in LABELS if take[l] < len(by_label[l])]
        if not cands:
            break
        l = min(cands, key=final_count)
        take[l] += 1

    selected = list(hand)
    for l in LABELS:
        selected.extend(by_label[l][:take[l]])
    random.shuffle(selected)

    with open("takemeter_dataset.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "notes", "source", "llm_suggestion"],
                           quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(selected)

    fc = collections.Counter(s["label"] for s in selected)
    sc = collections.Counter(s["source"] for s in selected)
    print(f"Pool available (labelable): {len(pool)+dropped_long} -> after long-filter {len(pool)}")
    print(f"Dropped very-long non-analysis comments (> {LONG_CHARS} chars): {dropped_long}")
    print(f"\nFINAL dataset: {len(selected)} rows -> takemeter_dataset.csv")
    for l in LABELS:
        print(f"  {l:>10}: {fc[l]:>3}  ({100*fc[l]/len(selected):.0f}%)  "
              f"[hand {hand_counts.get(l,0)} + groq {take[l]}]")
    print(f"\nSource: hand-labeled {sc['hand']} | groq pre-labeled {sc['groq']} (review these)")
    if len(selected) < TARGET_TOTAL:
        print(f"\n!! Only {len(selected)} rows - a class ran out of pool. "
              f"Wait for the Groq run to finish, or add more URLs.")


if __name__ == "__main__":
    main()
