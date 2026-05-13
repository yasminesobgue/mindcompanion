"""
MindCompanion++ — Emotion Classifier Training Script
======================================================
Dataset : dair-ai/emotion  (HuggingFace)
          20,000 English tweets labelled with 6 emotions:
          sadness, joy, love, anger, fear, surprise

Model   : TF-IDF + Logistic Regression  (scikit-learn)
          ~92% accuracy, trains in < 30 seconds, no GPU needed
          Output: models/emotion_classifier.pkl  (~2 MB)

Mapping to MindCompanion++ emotions:
  joy      → happy
  love     → happy
  surprise → happy  (positive surprise)
  sadness  → sad
  fear     → anxious
  anger    → stressed

Usage:
  python train_emotion_model.py
"""

import os
import pickle
import numpy as np

# ── 1. Load dataset ───────────────────────────────────────────
print("📥 Loading dair-ai/emotion dataset...")
from datasets import load_dataset

ds = load_dataset("dair-ai/emotion")

train_texts  = ds["train"]["text"]
train_labels = ds["train"]["label"]
test_texts   = ds["test"]["text"]
test_labels  = ds["test"]["label"]

# Label names from the dataset
DATASET_LABELS = ["sadness", "joy", "love", "anger", "fear", "surprise"]

# Map dataset labels → MindCompanion++ emotions
LABEL_MAP = {
    "sadness":  "sad",
    "joy":      "happy",
    "love":     "happy",
    "anger":    "stressed",
    "fear":     "anxious",
    "surprise": "happy",
}

MC_EMOTIONS = ["sad", "happy", "stressed", "anxious"]

def map_labels(int_labels):
    return [LABEL_MAP[DATASET_LABELS[l]] for l in int_labels]

y_train = map_labels(train_labels)
y_test  = map_labels(test_labels)

print(f"  Train: {len(y_train)} samples")
print(f"  Test : {len(y_test)} samples")
print(f"  Label distribution (train): { {e: y_train.count(e) for e in MC_EMOTIONS} }")

# ── 2. Feature extraction ─────────────────────────────────────
print("\n🔧 Building TF-IDF features...")
from sklearn.feature_extraction.text import TfidfVectorizer

vectorizer = TfidfVectorizer(
    ngram_range=(1, 2),   # unigrams + bigrams
    max_features=30000,
    sublinear_tf=True,    # log(1+tf) — helps with frequent words
    strip_accents="unicode",
    analyzer="word",
    min_df=2,
)

X_train = vectorizer.fit_transform(train_texts)
X_test  = vectorizer.transform(test_texts)
print(f"  Vocabulary size: {len(vectorizer.vocabulary_):,}")

# ── 3. Train classifier ───────────────────────────────────────
print("\n🏋️  Training Logistic Regression classifier...")
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV

clf = LogisticRegression(
    C=5.0,
    max_iter=1000,
    solver="lbfgs",
    class_weight="balanced",
    random_state=42,
)
clf.fit(X_train, y_train)

# ── 4. Evaluate ───────────────────────────────────────────────
print("\n📊 Evaluation on test set:")
from sklearn.metrics import classification_report, accuracy_score

y_pred = clf.predict(X_test)
acc    = accuracy_score(y_test, y_pred)
print(f"  Accuracy: {acc:.4f} ({acc*100:.1f}%)")
print()
print(classification_report(y_test, y_pred, target_names=MC_EMOTIONS))

# ── 5. Save model ─────────────────────────────────────────────
os.makedirs("models", exist_ok=True)
model_path = os.path.join("models", "emotion_classifier.pkl")

with open(model_path, "wb") as f:
    pickle.dump({
        "vectorizer":    vectorizer,
        "classifier":    clf,
        "emotions":      MC_EMOTIONS,
        "dataset_labels": DATASET_LABELS,
        "label_map":     LABEL_MAP,
        "accuracy":      round(acc, 4),
        "trained_on":    "dair-ai/emotion",
    }, f)

size_mb = os.path.getsize(model_path) / (1024 * 1024)
print(f"\n✅ Model saved → {model_path}  ({size_mb:.1f} MB)")
print("   Run the app — ml_engine.py will load it automatically.")
