"""
TakeMeter - merge all reviewed rows into the final dataset.

Combines:
    reviewed_groq.csv   (156 groq rows you reviewed in to_review.csv)
  + hand_done.csv       (41 rows you labeled earlier)
  + to_review_2.csv     (10-row backfill you review with a 'user_label' column)
into:
    takemeter_final.csv   <- upload THIS to Colab (text,label)

user_label convention (same as before):
    analysis / hot_take / reaction   (optionally with a reason in parentheses)
    drop                              -> row removed

The batch-2 file may get saved by Excel as 'to_review_2.csv.xlsx' in your
OneDrive folder; this script checks there too.

Run:  python merge_reviewed.py
"""

import csv, os, re, collections

LABELS = {"analysis", "hot_take", "reaction"}
ONEDRIVE = os.path.expanduser(r"~/OneDrive - Arizona State University")


def read_csv(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))


def parse_user_label(raw):
    """Return (base_label, reason). base_label is '' if blank, 'drop' to remove."""
    raw = (raw or "").strip()
    base = raw.split("(")[0].strip().lower()
    m = re.search(r"\((.*)\)", raw)
    return base, (m.group(1).strip() if m else "")


def load_batch2():
    """Find the reviewed backfill, from project CSV or the OneDrive xlsx."""
    xlsx = os.path.join(ONEDRIVE, "to_review_2.csv.xlsx")
    rows = []
    if os.path.exists(xlsx):
        import openpyxl
        ws = openpyxl.load_workbook(xlsx).active
        data = list(ws.iter_rows(values_only=True))
        hdr = [str(c).strip() for c in data[0]]
        for r in data[1:]:
            rows.append(dict(zip(hdr, r)))
        print(f"  (batch-2 read from OneDrive: {xlsx})")
    elif os.path.exists("to_review_2.csv"):
        rows = read_csv("to_review_2.csv")
        print("  (batch-2 read from project to_review_2.csv)")
    return rows


def main():
    final, problems, dropped = [], [], 0

    for r in read_csv("reviewed_groq.csv"):
        final.append({"text": r["text"].strip(), "label": (r["label"] or "").strip().lower(),
                      "notes": r.get("notes", "")})
    for r in read_csv("hand_done.csv"):
        final.append({"text": r["text"].strip(), "label": (r["label"] or "").strip().lower(),
                      "notes": r.get("notes", "")})

    b2_changed = 0
    for r in load_batch2():
        base, reason = parse_user_label(r.get("user_label"))
        if base == "drop":
            dropped += 1
            continue
        if base not in LABELS:
            problems.append((r.get("text", "")[:50], base or "<blank>"))
            continue
        if base != (str(r.get("llm_suggestion", "")).strip().lower()):
            b2_changed += 1
        final.append({"text": str(r["text"]).strip(), "label": base, "notes": reason})

    for r in final:
        if r["label"] not in LABELS:
            problems.append((r["text"][:50], r["label"] or "<blank>"))

    with open("takemeter_final.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "notes"], quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(final)

    dist = collections.Counter(r["label"] for r in final)
    print(f"\ntakemeter_final.csv: {len(final)} rows  (batch-2 dropped {dropped})")
    for l in sorted(dist):
        print(f"  {l:>10}: {dist[l]:>3}  ({100*dist[l]/len(final):.0f}%)")
    if problems:
        print(f"\n!! {len(problems)} invalid/blank labels - fix and rerun:")
        for txt, lab in problems[:20]:
            print(f"   label='{lab}'  {txt}")
    elif len(final) >= 200:
        print(f"\nAll labels valid and >=200 rows. Ready to upload to Colab.")
    else:
        print(f"\nOnly {len(final)} rows (<200). Need {200-len(final)} more.")


if __name__ == "__main__":
    main()
