from pathlib import Path
import pandas as pd

# ==========================
# Paths
# ==========================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

TRAIN_PATH = PROJECT_ROOT / "data" / "raw" / "train.csv"
TEST_PATH = PROJECT_ROOT / "data" / "raw" / "test.csv"

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

TRAIN_CLEAN_OUTPUT = PROCESSED_DIR / "train_clean.csv"
TEST_CLEAN_OUTPUT = PROCESSED_DIR / "test_clean.csv"

TRAIN_FRAUD_OUTPUT = PROCESSED_DIR / "train_fraud.csv"
TEST_FRAUD_OUTPUT = PROCESSED_DIR / "test_fraud.csv"

TEXT_COLUMN = "crimeaditionalinfo"
LABEL_COLUMN = "sub_category"
CATEGORY_COLUMN = "category"

# Minimum word count for a complaint to be considered informative
MIN_WORDS = 8


# ==========================
# Class selection (Stage 2 config)
# ==========================
# This is the ONE place modelling decisions about label scope
# live. Change these values and rerun -- the cleaning stage
# above never needs to change.
#
# Scoping now happens in TWO steps:
#
#   Step A -- CATEGORY SCOPE (removes non-scam anomalies)
#   Only rows whose top-level `category` is unambiguously
#   scam/fraud are kept, PLUS any specific sub-categories from
#   otherwise-excluded categories that are genuinely fraud (e.g.
#   identity-based crimes filed under "Online and Social Media
#   Related Crime"). Everything else -- cyberattacks, hacking,
#   gambling, trafficking, terrorism, ransomware, content-law
#   categories -- is dropped, regardless of sample count.
#
#   Step B -- SUB-CATEGORY SELECTION (within scope)
#   Same as before: "all" / "min_count" / "manual", but now
#   operating only on the already scam-scoped data.

# Categories kept in FULL -- unambiguously scam/fraud in nature.
SCAM_CATEGORIES = [
    "Online Financial Fraud",
    "Cryptocurrency Crime",
]

# Categories dropped in full -- not scams (cyberattacks, hacking,
# content-law crimes, gambling, trafficking, terrorism, etc.),
# regardless of how many samples they have:
#   Cyber Attack/ Dependent Crimes
#   Hacking  Damage to computercomputer system etc
#   Online Gambling  Betting
#   Online Cyber Trafficking
#   Cyber Terrorism
#   Ransomware
#   Report Unlawful Content

# Gray-zone category: mostly non-scam (bullying, stalking, sexting)
# but contains a few genuinely fraud sub-categories (identity-based
# scams). Only these specific sub-categories are pulled in from it;
# the rest of the category is dropped.
GRAY_ZONE_CATEGORY = "Online and Social Media Related Crime"
GRAY_ZONE_SUBCATEGORIES_TO_KEEP = [
    "Cheating by Impersonation",
    "Profile Hacking Identity Theft",
    "FakeImpersonating Profile",
]

SELECTION_MODE = "min_count"

MIN_TRAIN_COUNT = 500  # only used when SELECTION_MODE == "min_count"

BALANCE_DATASET = True
TARGET_DATASET_SIZE = 10000

MANUAL_CLASSES = [
    # only used when SELECTION_MODE == "manual"
    "UPI Related Frauds",
    "DebitCredit Card FraudSim Swap Fraud",
    "Internet Banking Related Fraud",
    "Fraud CallVishing",
    "EWallet Related Fraud",
]


# ==========================================================
# STAGE 1 -- CLEANING
# Produces train_clean.csv / test_clean.csv
# (full label space, no class filtering)
# ==========================================================

# ==========================
# Load data
# ==========================

train_df = pd.read_csv(TRAIN_PATH)
test_df = pd.read_csv(TEST_PATH)

print("=" * 60)
print("STAGE 1: CLEANING")
print("=" * 60)
print(f"Train rows : {len(train_df)}")
print(f"Test rows  : {len(test_df)}")


# ==========================
# Remove missing values
# ==========================
# IMPORTANT: this must run BEFORE label normalization.
# clean_label() calls str(label), which turns a real NaN
# into the literal string "nan" -- if normalization ran
# first, dropna() would no longer catch those rows.

train_before = len(train_df)
test_before = len(test_df)

train_df = train_df.dropna(subset=[TEXT_COLUMN, LABEL_COLUMN])
test_df = test_df.dropna(subset=[TEXT_COLUMN, LABEL_COLUMN])

print("\nRemoved missing values")
print(f"Train removed : {train_before - len(train_df)}")
print(f"Test removed  : {test_before - len(test_df)}")


# ==========================
# Normalize labels
# ==========================
# Fixes double-spaced / inconsistently-cased labels
# (e.g. "Cyber Bullying  Stalking  Sexting") so they don't
# get treated as distinct classes downstream, and so the
# conflict/dedup logic below compares consistent strings.

def clean_label(label):
    return " ".join(str(label).split()).strip()


train_df[LABEL_COLUMN] = train_df[LABEL_COLUMN].apply(clean_label)
test_df[LABEL_COLUMN] = test_df[LABEL_COLUMN].apply(clean_label)

train_labels = set(train_df[LABEL_COLUMN].unique())
test_labels = set(test_df[LABEL_COLUMN].unique())

print("\nLabel sets after normalization")
print(f"Train unique labels : {len(train_labels)}")
print(f"Test unique labels  : {len(test_labels)}")
print(f"In test, not train  : {test_labels - train_labels}")
print(f"In train, not test  : {train_labels - test_labels}")


# ==========================
# Basic text cleaning
# ==========================

def clean_text(text):
    text = str(text)
    text = " ".join(text.split())
    return text.strip()


train_df[TEXT_COLUMN] = train_df[TEXT_COLUMN].apply(clean_text)
test_df[TEXT_COLUMN] = test_df[TEXT_COLUMN].apply(clean_text)


# ==========================
# Remove low-information complaints
# ==========================
# Very short complaints ("Fraud happened.", "Account hacked.")
# carry little signal for a text classifier.

train_before = len(train_df)
test_before = len(test_df)

train_df = train_df[
    train_df[TEXT_COLUMN].str.split().str.len() >= MIN_WORDS
]

test_df = test_df[
    test_df[TEXT_COLUMN].str.split().str.len() >= MIN_WORDS
]

print(f"\nRemoved complaints shorter than {MIN_WORDS} words")
print(f"Train removed : {train_before - len(train_df)}")
print(f"Test removed  : {test_before - len(test_df)}")


# ==========================
# Remove conflicting labels
# ==========================
# Same complaint text assigned to different labels across
# the combined data -> drop, since neither label can be
# trusted for that text.

combined = pd.concat(
    [train_df.assign(split="train"),
     test_df.assign(split="test")],
    ignore_index=True
)

conflicts = (
    combined.groupby(TEXT_COLUMN)[LABEL_COLUMN]
    .nunique()
)

bad_texts = conflicts[conflicts > 1].index

print("\nConflicting complaint texts :", len(bad_texts))

combined = combined[
    ~combined[TEXT_COLUMN].isin(bad_texts)
]


# ==========================
# Split back
# ==========================

train_df = combined[
    combined["split"] == "train"
].drop(columns="split")

test_df = combined[
    combined["split"] == "test"
].drop(columns="split")


# ==========================
# Remove duplicate complaints
# ==========================

train_before = len(train_df)
test_before = len(test_df)

train_df = train_df.drop_duplicates(subset=[TEXT_COLUMN])
test_df = test_df.drop_duplicates(subset=[TEXT_COLUMN])

print("\nRemoved duplicate complaints")
print(f"Train removed : {train_before - len(train_df)}")
print(f"Test removed  : {test_before - len(test_df)}")


# ==========================
# Remove train-test leakage
# ==========================

train_texts = set(train_df[TEXT_COLUMN])

test_before = len(test_df)

test_df = test_df[~test_df[TEXT_COLUMN].isin(train_texts)]

print("\nRemoved train-test overlap")
print(f"Removed from test : {test_before - len(test_df)}")


# ==========================
# Save cleaned datasets
# ==========================

train_df.to_csv(TRAIN_CLEAN_OUTPUT, index=False)
test_df.to_csv(TEST_CLEAN_OUTPUT, index=False)

print("\n" + "-" * 60)
print("STAGE 1 COMPLETE")
print("-" * 60)
print(f"Train rows : {len(train_df)}")
print(f"Test rows  : {len(test_df)}")
print(f"Train classes : {train_df[LABEL_COLUMN].nunique()}")
print(f"Test classes  : {test_df[LABEL_COLUMN].nunique()}")
print(f"\nSaved: {TRAIN_CLEAN_OUTPUT}")
print(f"Saved: {TEST_CLEAN_OUTPUT}")


# ==========================================================
# STAGE 2 -- TRAINING DATA PREPARATION
# Produces train_fraud.csv / test_fraud.csv
# (class selection lives here, controlled by SELECTION_MODE)
# ==========================================================

print("\n" + "=" * 60)
print("STAGE 2: CLASS SELECTION")
print("=" * 60)

# Work from the Stage 1 output (in-memory here, but this
# mirrors reading train_clean.csv / test_clean.csv from disk,
# so Stage 2 could be split out later without any changes).


# ==========================
# Step A -- category scope (drop non-scam anomalies)
# ==========================
# Keep only rows whose top-level category is unambiguously
# scam/fraud, plus specifically whitelisted sub-categories
# pulled out of the gray-zone category. This runs BEFORE any
# sub-category selection so non-scam classes can never sneak
# back in just because they clear a sample-count threshold.

def apply_category_scope(df):
    in_scam_category = df[CATEGORY_COLUMN].isin(SCAM_CATEGORIES)
    in_gray_zone_whitelist = (
        (df[CATEGORY_COLUMN] == GRAY_ZONE_CATEGORY)
        & (df[LABEL_COLUMN].isin(GRAY_ZONE_SUBCATEGORIES_TO_KEEP))
    )
    return df[in_scam_category | in_gray_zone_whitelist]


train_before = len(train_df)
test_before = len(test_df)

train_scoped_df = apply_category_scope(train_df)
test_scoped_df = apply_category_scope(test_df)

dropped_train_categories = sorted(
    set(train_df[CATEGORY_COLUMN].unique()) - set(train_scoped_df[CATEGORY_COLUMN].unique())
)

print("Step A: category scope")
print(f"Scam categories kept in full : {SCAM_CATEGORIES}")
print(f"Gray-zone category           : {GRAY_ZONE_CATEGORY}")
print(f"  -> sub-categories kept     : {GRAY_ZONE_SUBCATEGORIES_TO_KEEP}")
print(f"Categories dropped entirely  : {dropped_train_categories}")
print(f"Train removed : {train_before - len(train_scoped_df)}")
print(f"Test removed  : {test_before - len(test_scoped_df)}")


# ==========================
# Step B -- sub-category selection (within scope)
# ==========================

if SELECTION_MODE == "all":
    selected_classes = sorted(train_scoped_df[LABEL_COLUMN].unique())

elif SELECTION_MODE == "min_count":
    counts = train_scoped_df[LABEL_COLUMN].value_counts()
    selected_classes = counts[counts >= MIN_TRAIN_COUNT].index.tolist()

elif SELECTION_MODE == "manual":
    selected_classes = MANUAL_CLASSES

else:
    raise ValueError(f"Unknown SELECTION_MODE: {SELECTION_MODE}")

print(f"\nStep B: sub-category selection")
print(f"Selection mode : {SELECTION_MODE}")
print(f"Classes selected : {len(selected_classes)}")
for c in selected_classes:
    print(f"  - {c}")


# ==========================
# Apply filter
# ==========================

train_before = len(train_scoped_df)
test_before = len(test_scoped_df)

train_fraud_df = train_scoped_df[train_scoped_df[LABEL_COLUMN].isin(selected_classes)]
test_fraud_df = test_scoped_df[test_scoped_df[LABEL_COLUMN].isin(selected_classes)]

print("\nApplied sub-category filter")
print(f"Train removed : {train_before - len(train_fraud_df)}")
print(f"Test removed  : {test_before - len(test_fraud_df)}")


# ==========================
# Sanity check: label sets match after filtering
# ==========================

final_train_labels = set(train_fraud_df[LABEL_COLUMN].unique())
final_test_labels = set(test_fraud_df[LABEL_COLUMN].unique())

missing_from_train = final_test_labels - final_train_labels
missing_from_test = final_train_labels - final_test_labels

if missing_from_train:
    print(f"\nWARNING: labels in test but not train: {missing_from_train}")
if missing_from_test:
    print(f"\nWARNING: labels in train but not test: {missing_from_test}")



# ==========================
# Reduce & Soft-Balance Training Dataset
# ==========================

SOFT_BALANCE = {
    "UPI Related Frauds": 2000,
    "DebitCredit Card FraudSim Swap Fraud": 1500,
    "Internet Banking Related Fraud": 1400,
    "Fraud CallVishing": 1200,
    "EWallet Related Fraud": 1000,
    "FakeImpersonating Profile": 900,
    "Profile Hacking Identity Theft": 850,
    "Cheating by Impersonation": 850,
    "DematDepository Fraud": 694,
}

balanced_train = []

print("\nReducing and balancing training dataset...\n")

for fraud_class, target_size in SOFT_BALANCE.items():

    class_df = train_fraud_df[
        train_fraud_df[LABEL_COLUMN] == fraud_class
    ]

    sample_size = min(target_size, len(class_df))

    balanced_train.append(
        class_df.sample(
            n=sample_size,
            random_state=42,
        )
    )

train_fraud_df = (
    pd.concat(balanced_train)
    .sample(frac=1, random_state=42)
    .reset_index(drop=True)
)

print("Balanced class distribution:\n")
print(train_fraud_df[LABEL_COLUMN].value_counts())

print(f"\nBalanced train size : {len(train_fraud_df)}")


# ==========================
# Save training-ready datasets
# ==========================

train_fraud_df.to_csv(TRAIN_FRAUD_OUTPUT, index=False)
test_fraud_df.to_csv(TEST_FRAUD_OUTPUT, index=False)


# ==========================
# Final summary
# ==========================

print("\n" + "-" * 60)
print("STAGE 2 COMPLETE")
print("-" * 60)
print(f"Train rows : {len(train_fraud_df)}")
print(f"Test rows  : {len(test_fraud_df)}")

print("\nClass distribution (train):")
print(train_fraud_df[LABEL_COLUMN].value_counts())

print("\nClass distribution (test):")
print(test_fraud_df[LABEL_COLUMN].value_counts())

print(f"\nSaved: {TRAIN_FRAUD_OUTPUT}")
print(f"Saved: {TEST_FRAUD_OUTPUT}")

print("\nAll preprocessing completed successfully!")