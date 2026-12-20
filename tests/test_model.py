import pandas as pd

from scamshield.model import dedupe, split


def test_dedupe_removes_exact_and_normalised_duplicates():
    df = pd.DataFrame({"text": ["Win Rs 500 now", "win rs 500  now", "Hello", "Mixed"], "y": [1, 1, 0, 0]})
    df = pd.concat([df, pd.DataFrame({"text": ["Mixed"], "y": [1]})], ignore_index=True)
    out = dedupe(df)
    assert out["norm"].is_unique
    assert "mixed" not in out["norm"].tolist()  # conflicting labels are dropped


def test_split_is_stratified_and_disjoint():
    df = pd.DataFrame({"text": [f"m{i}" for i in range(100)], "y": [i % 5 == 0 for i in range(100)]})
    df["y"] = df["y"].astype(int)
    df["norm"] = df["text"]
    tr, te = split(df)
    assert set(tr.index).isdisjoint(te.index)
    assert abs(te["y"].mean() - df["y"].mean()) < 0.05
