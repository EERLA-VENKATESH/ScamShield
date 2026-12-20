"""Data loading, duplicate removal, training, evaluation helpers."""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_curve
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

from scamshield.text import normalize

ROOT = Path(__file__).resolve().parent.parent
RAW_SMS = ROOT / "data" / "raw" / "sms.tsv"
MODEL_PATH = ROOT / "models" / "scamshield.joblib"


def load_sms(path=RAW_SMS) -> pd.DataFrame:
    df = pd.read_csv(path, sep="\t", header=None, names=["label", "text"], dtype=str, quoting=3, keep_default_na=False)
    df["y"] = (df["label"].str.strip().str.lower() == "spam").astype(int)
    return df[["text", "y"]]


def dedupe(df: pd.DataFrame) -> pd.DataFrame:
    """Remove duplicates after normalisation. Drop messages whose label conflicts across copies.

    Without this, the same message can sit in both train and test and inflate scores.
    """
    df = df.assign(norm=df["text"].map(normalize))
    conflicting = df.groupby("norm")["y"].nunique()
    bad = conflicting[conflicting > 1].index
    df = df[~df["norm"].isin(bad)].drop_duplicates("norm")
    return df.reset_index(drop=True)


def split(df: pd.DataFrame, seed: int = 42):
    return train_test_split(df, test_size=0.2, stratify=df["y"], random_state=seed)


def build_model():
    return make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True, max_features=60000),
        LogisticRegression(class_weight="balanced", max_iter=2000),
    )


def train_and_save(path=RAW_SMS, out=MODEL_PATH):
    df = dedupe(load_sms(path))
    train, test = split(df)
    model = build_model()
    model.fit(train["norm"], train["y"])
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, out)
    return model


def load_or_train():
    if MODEL_PATH.exists():
        return joblib.load(MODEL_PATH)
    return train_and_save()


def recall_fpr_at(y, scores, target_recall=0.95):
    """False-positive rate at the highest threshold that still keeps recall >= target."""
    y = np.asarray(y)
    prec, rec, thr = precision_recall_curve(y, scores)
    ok = thr[rec[:-1] >= target_recall]
    if len(ok) == 0:
        return 1.0, 0.0
    t = ok.max()
    pred = np.asarray(scores) >= t
    fp = np.sum(pred & (y == 0))
    neg = np.sum(y == 0)
    tp = np.sum(pred & (y == 1))
    return float(fp / max(neg, 1)), float(tp / max(np.sum(y == 1), 1))


def pr_auc(y, scores):
    return float(average_precision_score(y, scores))
