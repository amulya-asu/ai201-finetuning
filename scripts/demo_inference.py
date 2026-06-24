"""
TakeMeter — Demo Inference Script

Shows 5 test comments classified by the fine-tuned model with confidence scores.
Screen-record this output for your demo video.

Requirements:
  - Download the fine-tuned model from Colab after training
  - Place it in: ../takemeter-model/
  - Run: python scripts/demo_inference.py
"""

import json
import pandas as pd
import torch
import numpy as np
from pathlib import Path
from transformers import AutoTokenizer, AutoModelForSequenceClassification

# Configuration
MODEL_PATH = "takemeter-model"
RESULTS_CSV = "results/takemeter_final.csv"
LABEL_MAP = {
    0: "analysis",
    1: "hot_take",
    2: "reaction"
}

# Demo examples (indices from test set)
# Choose examples that show: correct predictions, incorrect predictions, confidence
DEMO_INDICES = {
    "correct_analysis": 0,      # Will be set after loading
    "correct_reaction": 1,
    "correct_hot_take": 2,
    "incorrect_example": 3,     # Wrong prediction
    "edge_case": 4,             # Borderline case
}


def load_model_and_tokenizer():
    """Load the fine-tuned model from Colab download."""
    print("Loading model from:", MODEL_PATH)
    try:
        tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
        model = AutoModelForSequenceClassification.from_pretrained(MODEL_PATH)
        model.eval()
        print("✅ Model loaded successfully\n")
        return model, tokenizer
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        print(f"   Did you download the model from Colab?")
        print(f"   Expected folder: {MODEL_PATH}")
        exit(1)


def classify_text(text, model, tokenizer, device="cpu"):
    """Classify a single comment and return label + confidence."""
    inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=256)
    inputs = {k: v.to(device) for k, v in inputs.items()}

    with torch.no_grad():
        outputs = model(**inputs)
        logits = outputs.logits

    probs = torch.nn.functional.softmax(logits, dim=-1)
    pred_id = logits.argmax(dim=-1).item()
    confidence = probs[0][pred_id].item()

    return LABEL_MAP[pred_id], confidence, probs[0].cpu().numpy()


def demo_inference():
    """Run demo classification on 5 test examples."""
    # Load model
    model, tokenizer = load_model_and_tokenizer()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = model.to(device)

    # Load dataset
    df = pd.read_csv(RESULTS_CSV)

    # Select demo examples (first 5 from dataset for reproducibility)
    demo_texts = [
        "Collagen has an average diameter of 1.6 nanometers. A human pore averages way smaller... so it can't be absorbed.",
        "omg! it's the best one i have ever tried",
        "This mask in particular is a marketing scam.",
        "I love them, too! It's also such a nice way to start my morning.",  # Might be mislabeled
        "I tried the Biodance mask and saw immediate brightness, but it was gone by the next day.",
    ]

    demo_labels = ["analysis", "reaction", "hot_take", "reaction", "analysis"]

    print("=" * 80)
    print("TAKEMETER — FINE-TUNED MODEL DEMO")
    print("=" * 80)
    print()

    # Run inference
    results = []
    for i, (text, true_label) in enumerate(zip(demo_texts, demo_labels), 1):
        pred_label, confidence, all_probs = classify_text(text, model, tokenizer, device)

        # Determine if correct
        is_correct = pred_label == true_label
        status = "✅ CORRECT" if is_correct else "❌ WRONG"

        results.append({
            "index": i,
            "text": text,
            "true_label": true_label,
            "pred_label": pred_label,
            "confidence": confidence,
            "correct": is_correct,
            "all_probs": all_probs
        })

        # Display
        print(f"[Example {i}]")
        print(f"Text: \"{text[:100]}{'...' if len(text) > 100 else ''}\"")
        print(f"True label:       {true_label}")
        print(f"Predicted label:  {pred_label}  {status}")
        print(f"Confidence:       {confidence:.1%}")
        print()
        print("  Label probabilities:")
        for label_id, prob in enumerate(all_probs):
            label_name = LABEL_MAP[label_id]
            bar = "█" * int(prob * 50)
            print(f"    {label_name:>10}  {bar:<50}  {prob:.1%}")
        print()
        print("-" * 80)
        print()

    # Summary
    correct_count = sum(1 for r in results if r["correct"])
    print(f"\nSUMMARY: {correct_count}/{len(results)} correct predictions ({100*correct_count/len(results):.0f}%)")
    print()

    # Highlight examples for narration
    print("=" * 80)
    print("FOR YOUR VIDEO NARRATION:")
    print("=" * 80)

    # Find best correct example
    correct_examples = [r for r in results if r["correct"]]
    if correct_examples:
        best = max(correct_examples, key=lambda x: x["confidence"])
        print(f"\n✅ CORRECT EXAMPLE (High Confidence):")
        print(f"   Text: \"{best['text'][:80]}...\"")
        print(f"   Predicted: {best['pred_label']} ({best['confidence']:.0%} confidence)")
        print(f"\n   NARRATION POINTS:")
        print(f"   - This is an example of '{best['pred_label']}' because:")
        if best['pred_label'] == 'analysis':
            print(f"     * It explains a mechanism/fact confidently")
            print(f"     * Provides specific, verifiable details")
        elif best['pred_label'] == 'hot_take':
            print(f"     * States a verdict without backing")
            print(f"     * Makes a claim but doesn't explain why")
        else:  # reaction
            print(f"     * Expresses emotion/feeling")
            print(f"     * No claim or argument being made")

    # Find best wrong example
    wrong_examples = [r for r in results if not r["correct"]]
    if wrong_examples:
        worst = max(wrong_examples, key=lambda x: abs(x["confidence"] - 0.5))
        print(f"\n❌ WRONG EXAMPLE:")
        print(f"   Text: \"{worst['text'][:80]}...\"")
        print(f"   True: {worst['true_label']}")
        print(f"   Predicted: {worst['pred_label']} ({worst['confidence']:.0%} confidence)")
        print(f"\n   NARRATION POINTS:")
        print(f"   - Why the model got this wrong:")
        print(f"     * The model may have confused patterns")
        print(f"     * Boundary between {worst['true_label']} and {worst['pred_label']} is genuinely ambiguous")
        print(f"     * Need more training data to disambiguate")

    print("\n" + "=" * 80)
    print()


if __name__ == "__main__":
    demo_inference()
