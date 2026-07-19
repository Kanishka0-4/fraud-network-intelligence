"""
DistilBERT Fraud Complaint Classifier
------------------------------------

Dataset:
data/processed/train_fraud.csv
data/processed/test_fraud.csv
"""

from pathlib import Path

import os
import random
import warnings

import numpy as np
import pandas as pd

import torch

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    classification_report,
    confusion_matrix,
)

from datasets import Dataset

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    TrainingArguments,
    Trainer,
)

warnings.filterwarnings("ignore")

# ============================================================
# Configuration
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

TRAIN_PATH = PROJECT_ROOT / "data" / "processed" / "train_fraud.csv"
TEST_PATH = PROJECT_ROOT / "data" / "processed" / "test_fraud.csv"

MODEL_SAVE_PATH = PROJECT_ROOT / "models" / "distilbert_fraud"

TEXT_COLUMN = "crimeaditionalinfo"
LABEL_COLUMN = "sub_category"

MODEL_NAME = "distilbert-base-uncased"

MAX_LENGTH = 128

TRAIN_BATCH_SIZE = 16
EVAL_BATCH_SIZE = 16

LEARNING_RATE = 2e-5
WEIGHT_DECAY = 0.01

EPOCHS = 2

RANDOM_STATE = 42

# ============================================================
# Reproducibility
# ============================================================

random.seed(RANDOM_STATE)
np.random.seed(RANDOM_STATE)
torch.manual_seed(RANDOM_STATE)

# ============================================================
# Device
# ============================================================

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

print("=" * 60)
print("Device :", device)
print("=" * 60)

# ============================================================
# Load Dataset
# ============================================================

print("\nLoading datasets...")

train_df = pd.read_csv(TRAIN_PATH)
test_df = pd.read_csv(TEST_PATH)

print(f"Training samples : {len(train_df)}")
print(f"Testing samples  : {len(test_df)}")

print("\nTraining Classes")
print(train_df[LABEL_COLUMN].value_counts())

print(f"Training samples : {len(train_df)}")
print(f"Testing samples  : {len(test_df)}")

print("\nTraining Classes")

print(train_df[LABEL_COLUMN].value_counts())

# ============================================================
# Label Encoding
# ============================================================

print("\nEncoding labels...")

label_encoder = LabelEncoder()

train_df["label"] = label_encoder.fit_transform(
    train_df[LABEL_COLUMN]
)

test_df["label"] = label_encoder.transform(
    test_df[LABEL_COLUMN]
)

NUM_LABELS = len(label_encoder.classes_)

print(f"Number of classes : {NUM_LABELS}")

print("\nClass Mapping")

for idx, name in enumerate(label_encoder.classes_):
    print(f"{idx:2d} -> {name}")

# ============================================================
# Train Validation Split
# ============================================================

print("\nCreating train-validation split...")

train_texts, val_texts, train_labels, val_labels = train_test_split(
    train_df[TEXT_COLUMN],
    train_df["label"],
    test_size=0.2,
    random_state=RANDOM_STATE,
    stratify=train_df["label"],
)

train_data = pd.DataFrame(
    {
        TEXT_COLUMN: train_texts.values,
        "label": train_labels.values,
    }
)

val_data = pd.DataFrame(
    {
        TEXT_COLUMN: val_texts.values,
        "label": val_labels.values,
    }
)

print(f"\nTrain Size      : {len(train_data)}")
print(f"Validation Size : {len(val_data)}")

# ============================================================
# Tokenizer
# ============================================================

print("\nLoading tokenizer...")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

def tokenize(batch):
    return tokenizer(
        batch[TEXT_COLUMN],
        truncation=True,
        padding="max_length",
        max_length=MAX_LENGTH,
    )

# ============================================================
# Convert to HuggingFace Dataset
# ============================================================

print("\nCreating HuggingFace datasets...")

train_dataset = Dataset.from_pandas(train_data)
val_dataset = Dataset.from_pandas(val_data)
test_dataset = Dataset.from_pandas(
    test_df[[TEXT_COLUMN, "label"]]
)

train_dataset = train_dataset.map(tokenize, batched=True)
val_dataset = val_dataset.map(tokenize, batched=True)
test_dataset = test_dataset.map(tokenize, batched=True)

columns = [
    "input_ids",
    "attention_mask",
    "label",
]

train_dataset.set_format(
    type="torch",
    columns=columns,
)

val_dataset.set_format(
    type="torch",
    columns=columns,
)

test_dataset.set_format(
    type="torch",
    columns=columns,
)

print("\nDatasets ready.")

# ============================================================
# Load Model
# ============================================================

print("\nLoading DistilBERT...")

model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_NAME,
    num_labels=NUM_LABELS,
)

model.to(device)

print("\nModel Loaded Successfully!")
print(model.config)

# ============================================================
# Metrics
# ============================================================

def compute_metrics(eval_pred):
    logits, labels = eval_pred

    predictions = np.argmax(logits, axis=-1)

    precision, recall, f1, _ = precision_recall_fscore_support(
        labels,
        predictions,
        average="weighted",
        zero_division=0,
    )

    accuracy = accuracy_score(labels, predictions)

    return {
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


# ============================================================
# Training Arguments
# ============================================================

training_args = TrainingArguments(
    output_dir=str(PROJECT_ROOT / "models" / "checkpoints"),

    num_train_epochs=EPOCHS,

    learning_rate=LEARNING_RATE,

    per_device_train_batch_size=TRAIN_BATCH_SIZE,
    per_device_eval_batch_size=EVAL_BATCH_SIZE,

    weight_decay=WEIGHT_DECAY,

    eval_strategy="epoch",
    save_strategy="epoch",

    logging_strategy="steps",
    logging_steps=100,

    load_best_model_at_end=True,
    metric_for_best_model="f1",
    greater_is_better=True,

    save_total_limit=2,

    report_to="none",
)


# ============================================================
# Trainer
# ============================================================

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
    eval_dataset=val_dataset,
    processing_class=tokenizer,
    compute_metrics=compute_metrics,
)

# ============================================================
# Train
# ============================================================

print("\n")
print("=" * 60)
print("Starting Training...")
print("=" * 60)

trainer.train()


# ============================================================
# Save Model
# ============================================================

trainer.save_model(MODEL_SAVE_PATH)

tokenizer.save_pretrained(MODEL_SAVE_PATH)

print("\nModel saved to:")
print(MODEL_SAVE_PATH)