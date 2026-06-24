# TakeMeter — Setup & Reproduction Guide

This document provides step-by-step instructions to reproduce the fine-tuning pipeline and results.

## Quick Start

### 1. Environment Setup

```bash
# Clone the repository
git clone <your-repo-url>
cd ai201-finetuning

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure API Keys

The project uses Groq API for both pre-labeling and the zero-shot baseline.

```bash
# Create a .env file in the project root
echo GROQ_API_KEY="your_groq_api_key_here" > .env
```

Or manually create `.env`:
```
GROQ_API_KEY=your_groq_api_key_here
```

**Note:** `.env` is in `.gitignore` and will not be committed. Keep your API key safe.

---

## Full Reproduction Pipeline

### Phase 1: Data Collection (Already Done)

The raw comments have already been extracted from Reddit and are stored in:
- `data/classified_data.xlsx` — Original 41 hand-labeled comments
- `data/reddit_comments.csv` — 783 raw comments from 11 Reddit threads

If you need to re-extract comments:

```bash
# 1. Open a Reddit thread in Chrome and go to the browser console (F12 → Console)
# 2. Copy the script from scripts/extract_comments.js and paste into the console
# 3. The script will download a CSV with raw comments

# Alternatively, edit scripts/urls.md with your thread URLs and re-run the extraction
```

### Phase 2: Data Annotation

The annotation pipeline has three stages:

#### Stage 1: Rule-Based Filtering
Already applied in the extraction stage. Raw comments are filtered to remove:
- Deleted/removed posts
- Bot accounts and moderator posts
- Very short comments (< 8 words)
- One-liners ("thanks", "same", "lol")
- PII (usernames, URLs, images)
- Emojis and Unicode artifacts

Result: `data/reddit_comments.csv` (783 comments → ~300 after filtering)

#### Stage 2: Groq Pre-Labeling

Pre-label the raw comments using Groq llama-3.1-8b-instant:

```bash
python scripts/prelabel_groq.py
```

**What it does:**
- Reads `data/reddit_comments.csv`
- Sends each comment to Groq with the classification prompt
- Outputs `prelabeled.csv` with columns: `text`, `llm_suggestion`, `label`, `notes`
- Resumes from previous runs (crash-safe)

**Output:** `prelabeled.csv` (159 comments with Groq pre-labels + blank label column for human review)

#### Stage 3: Human Review & Balancing

Review the Groq pre-labels manually:
1. Open `prelabeled.csv` in Excel or your editor
2. For each row, verify/correct the `label` column based on `planning.md` definitions
3. Add any notes in the `notes` column
4. Save the file as `reviewed_groq.csv`

Then balance and merge all labeled data:

```bash
python scripts/select_balanced.py
```

**What it does:**
- Reads `data/classified_data.xlsx` (hand-labeled) and `prelabeled.csv` (Groq pre-labeled)
- De-duplicates
- Removes very long comments (unless labeled as `analysis`)
- Randomly samples per label to reach 200 rows
- Outputs `takemeter_dataset.csv` (balanced dataset)

Finally, merge all reviewed sources:

```bash
python scripts/merge_reviewed.py
```

**What it does:**
- Reads `reviewed_groq.csv` (Groq pre-labeled, human reviewed)
- Reads `data/classified_data.xlsx` (original hand-labeled)
- Merges into `results/takemeter_final.csv` (207 rows, final dataset)

**Output:** `results/takemeter_final.csv` ✅

---

### Phase 3: Baseline & Fine-Tuning (Colab Notebook)

All baseline and fine-tuning work is done in Google Colab (cloud-based, not in this repo).

**To run the full pipeline:**
1. Make a copy of the **TakeMeter starter Colab notebook** (link provided in your assignment)
2. Or create a new Colab notebook and copy the sections from your previous run

#### Step-by-Step in Colab:

**Before starting:**
- Click **Runtime → Change runtime type → T4 GPU** (select T4, not CPU)
- Save your changes

**Section 1: Load Dataset**
1. Upload `results/takemeter_final.csv` when prompted
2. Verify label distribution is balanced

**Section 2: Prepare Data**
- Tokenizes the dataset
- Splits into 70% train / 15% validation / 15% test
- Output: stratified splits with label preservation

**Section 3: Fine-Tune**
- Fine-tunes `distilbert-base-uncased` for 3 epochs
- Takes ~5–15 minutes on T4 GPU
- Saves checkpoints automatically

**Section 4: Evaluate Fine-Tuned Model**
- Runs inference on locked test set
- Computes accuracy, precision, recall, F1-score per class
- Generates confusion matrix and saves as `confusion_matrix.png`

**Section 5: Baseline (Groq Zero-Shot)**
1. Add your Groq API key via **Secrets panel** (🔑 icon, left sidebar)
   - Name: `GROQ_API_KEY`
   - Value: your key from `.env`
   - Enable notebook access
2. The prompt is pre-filled from `scripts/write_prompt.md`
3. Runs classification on the same locked test set

**Section 6: Compare Results**
- Prints side-by-side accuracy comparison
- Generates `evaluation_results.json` with metrics
- Download both JSON and PNG

#### Download Results:

After Section 6 completes:
1. Click **Files** (📁) in left sidebar
2. Right-click on:
   - `evaluation_results.json` → Download
   - `confusion_matrix.png` → Download
3. Move them to `results/` in your local repo

---

## File Structure

```
ai201-finetuning/
├── README.md                          ← Main project documentation
├── SETUP.md                           ← This file
├── requirements.txt                   ← Python dependencies
├── .env                               ← API keys (not committed)
├── .gitignore                         ← Files to exclude from git
│
├── data/                              ← Raw data & inputs
│   ├── classified_data.xlsx           ← Original 41 hand-labeled examples
│   ├── reddit_comments.csv            ← 783 raw extracted comments
│   └── reddit_comments_new.csv        ← Additional batch extraction
│
├── scripts/                           ← Python & JavaScript utilities
│   ├── extract_comments.js            ← Browser script for Reddit .json extraction
│   ├── extract_comments_new.js        ← Alternative extraction batch
│   ├── prelabel_groq.py               ← Groq pre-labeling (Stage 2)
│   ├── select_balanced.py             ← Dataset balancing
│   ├── merge_reviewed.py              ← Final merge & validation
│   ├── write_prompt.md                ← Groq baseline system prompt
│   └── urls.md                        ← Thread URLs used for extraction
│
├── (Colab notebook)                   ← See "Phase 3" section below for cloud notebook link
│
├── results/                           ← Final outputs
│   ├── takemeter_final.csv            ← ✅ Final labeled dataset (207 rows)
│   ├── evaluation_results.json        ← ✅ Metrics summary
│   └── confusion_matrix.png           ← ✅ Confusion matrix visualization
│
├── docs/                              ← Documentation
│   ├── planning.md                    ← Project specification & label definitions
│   ├── label_analysis.md              ← Dataset analysis & findings
│   └── plans/
│       └── takemeter.plan.md          ← Scope & design decisions
│
└── archive/                           ← Intermediate working files (not needed)
    ├── hand_done.csv                  ← Early hand-labeled batch
    ├── prelabeled.csv                 ← Groq output before review
    ├── reviewed_groq.csv              ← Groq output after human review
    ├── takemeter_dataset.csv          ← Balancing intermediate
    ├── to_review.csv                  ← Review batch 1
    └── to_review_2.csv                ← Review batch 2
```

---

## Key Parameters & Configuration

### Data Preparation
- **MAX_CHARS:** 2000 (Groq input truncation for token economy)
- **LONG_CHARS:** 1500 (threshold for filtering long comments)
- **SEED:** 42 (for reproducible random sampling)

### Fine-Tuning (in Colab)
- **Model:** `distilbert-base-uncased`
- **Learning rate:** 2e-5
- **Batch size:** 16
- **Epochs:** 3
- **Warmup steps:** 50
- **Weight decay:** 0.01

### Groq API (Baseline)
- **Baseline model:** `llama-3.3-70b-versatile` (production 70B)
- **Pre-label model:** `llama-3.1-8b-instant` (fast, efficient 8B)
- **Temperature:** 0 (deterministic)
- **Max tokens:** 5–20 (single label output)

---

## Expected Results

### Dataset
- **Total examples:** 207
- **Train:** 144 (70%)
- **Validation:** 31 (15%)
- **Test:** 32 (15%)
- **Distribution:**
  - `analysis`: 68 (33%)
  - `hot_take`: 72 (35%)
  - `reaction`: 67 (32%)

### Baseline (Groq Zero-Shot)
- **Accuracy:** 0.438
- **Macro-F1:** 0.38

### Fine-Tuned Model (DistilBERT)
- **Accuracy:** 0.531
- **Macro-F1:** 0.42
- **Improvement:** +9.4% over baseline

---

## Troubleshooting

### "ModuleNotFoundError: No module named 'groq'"
```bash
pip install --upgrade groq
```

### "GROQ_API_KEY not set"
1. Check that `.env` exists in the project root
2. Verify the key is set: `GROQ_API_KEY=your_key_here`
3. For Colab: use the Secrets panel (🔑), not environment variables

### "Rate limit 429 from Groq"
- Pre-labeling uses `llama-3.1-8b-instant` (higher TPM limit)
- Default delay is 2.2s between requests (~27 req/min)
- If still hitting limits, increase `DELAY_S` in `prelabel_groq.py`

### Colab notebook won't run
- Ensure **T4 GPU** is selected (Runtime → Change runtime type)
- Clear outputs and restart: Runtime → Restart runtime

### Missing confusion matrix in Colab
- Run **Section 4** completely before downloading
- The confusion matrix is generated in Section 4 and saved as `confusion_matrix.png`

---

## Reproducing Key Findings

### To verify dataset balance:
```bash
python
>>> import pandas as pd
>>> df = pd.read_csv("results/takemeter_final.csv")
>>> df["label"].value_counts()
# Expected: analysis ~68, hot_take ~72, reaction ~67
```

### To check model performance:
1. Run the Colab notebook end-to-end
2. Check `results/evaluation_results.json` for exact metrics
3. Compare against `results/confusion_matrix.png` for error patterns

### To analyze hard boundaries:
See `docs/label_analysis.md` §3 for empirical confusion matrix from annotation (9 of 17 human overrides on analysis↔hot_take boundary).

---

## Citation & Reproducibility

**Dataset:** 207 comments from r/AsianBeauty, r/SkincareAddiction, r/30plusskincare (2026-06-22)  
**Model:** distilbert-base-uncased, 3 epochs on 144 training examples  
**Baseline:** Groq llama-3.3-70b-versatile (zero-shot)  
**Seed:** 42 (all random sampling & model initialization)

To ensure reproducibility:
1. Use Python 3.9+
2. Install exact versions from `requirements.txt`
3. Set `SEED=42` in all sampling scripts
4. Use T4 GPU in Colab (results may vary slightly with different hardware)

---

## Questions?

- **Label definitions:** See `docs/planning.md` §2
- **Dataset analysis:** See `docs/label_analysis.md`
- **Annotation process:** See `docs/planning.md` §4–5
- **Design decisions:** See `docs/plans/takemeter.plan.md`
