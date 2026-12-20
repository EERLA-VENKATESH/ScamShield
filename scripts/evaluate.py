"""Honest evaluation: leakage check, baselines, held-out SMS test, and India-style shift test.

Writes results.md. Run after download_data.py and make_india_testset.py.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scamshield.model import build_model, dedupe, load_sms, pr_auc, recall_fpr_at, split  # noqa: E402
from scamshield.text import find_triggers, normalize  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def rule_score(texts):
    return np.array([len({c for c, _ in find_triggers(t)}) for t in texts], dtype=float)


def threshold_at_recall(y, scores, target=0.95):
    prec, rec, thr = precision_recall_curve(y, scores)
    ok = thr[rec[:-1] >= target]
    return ok.max() if len(ok) else 0.0


def main():
    raw = load_sms()
    # --- Leakage check: same split with and without dedupe ---
    train_r, test_r = split(raw)
    leaky = build_model().fit(train_r["text"].map(normalize), train_r["y"])
    leaky_auc = pr_auc(test_r["y"], leaky.predict_proba(test_r["text"].map(normalize))[:, 1])

    df = dedupe(raw)
    train, test = split(df)
    model = build_model().fit(train["norm"], train["y"])
    p_test = model.predict_proba(test["norm"])[:, 1]
    fpr95, rec_at_fpr = recall_fpr_at(test["y"], p_test)
    t95 = threshold_at_recall(test["y"], p_test)

    # --- Baselines on the same deduped held-out test ---
    majority = np.full(len(test), 0.5)
    rule_test = rule_score(test["text"])
    rules_auc = pr_auc(test["y"], rule_test)
    rules_fpr95, _ = recall_fpr_at(test["y"], rule_test)

    rows = [
        ["Majority-class (constant score)", pr_auc(test["y"], majority), "n/a", "n/a"],
        ["Keyword rules (count of categories)", rules_auc, rules_fpr95, "n/a"],
        ["TF-IDF char n-gram + LR (ours)", pr_auc(test["y"], p_test), fpr95, "-"],
    ]

    # --- India-style shift test (synthetic, deduped) ---
    ind = pd.read_csv(ROOT / "data" / "india_test_messages.csv", dtype={"text": str})
    ind = ind.drop_duplicates("text").reset_index(drop=True)
    p_ind = model.predict_proba(ind["text"].map(normalize))[:, 1]
    ind_fpr95, _ = recall_fpr_at(ind["label"], p_ind)
    rule_ind = rule_score(ind["text"])
    ind_rules_auc = pr_auc(ind["label"], rule_ind)
    # Apply the SMS-derived threshold unchanged, to show how it transfers.
    pred_ind = p_ind >= t95
    scam = ind["label"] == 1
    recall_ind = (pred_ind & scam).sum() / scam.sum()
    bank_mask = ind["group"] == "genuine_bank_or_otp"
    bank_fpr = (pred_ind & bank_mask).sum() / bank_mask.sum()
    other_mask = ind["group"] == "genuine_other"
    other_fpr = (pred_ind & other_mask).sum() / other_mask.sum()

    lines = [
        "# ScamShield results",
        "",
        f"SMS corpus: {len(raw)} raw messages, {len(df)} after normalised dedupe. Test set = {len(test)} messages (stratified 20%, seed 42).",
        "",
        "## Leakage check (same model, split with vs without dedupe)",
        "",
        f"- PR-AUC on test, duplicates left in: **{leaky_auc:.3f}**",
        f"- PR-AUC on test, duplicates removed: **{pr_auc(test['y'], p_test):.3f}**",
        "",
        "## Held-out SMS test (deduped)",
        "",
        "| Model | PR-AUC | FPR at 95% recall | Recall at fixed FPR |",
        "|---|---|---|---|",
    ]
    for name, auc, fpr, _ in rows:
        f = f"{fpr:.3f}" if isinstance(fpr, float) else fpr
        lines.append(f"| {name} | {auc:.3f} | {f} | - |")
    lines += [
        "",
        f"Threshold for 95% recall on SMS test: {t95:.3f}",
        "",
        "## India-style shift test (synthetic, deduped)",
        "",
        f"- Messages: {len(ind)} ({int(scam.sum())} scam, {int((~scam).sum())} genuine)",
        f"- PR-AUC, model: **{pr_auc(ind['label'], p_ind):.3f}**; keyword rules: {ind_rules_auc:.3f}",
        f"- FPR at 95% recall (India set, its own threshold): {ind_fpr95:.3f}",
        f"- Using the SMS threshold unchanged: recall {recall_ind:.3f}, false-positive rate on genuine bank/OTP messages {bank_fpr:.3f}, on other genuine messages {other_fpr:.3f}",
        "",
        "The India set is generated from templates, so it is a distribution-shift check, not a real-world estimate.",
    ]
    (ROOT / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
