# ScamShield results

SMS corpus: 5574 raw messages, 5159 after normalised dedupe. Test set = 1032 messages (stratified 20%, seed 42).

## Leakage check (same model, split with vs without dedupe)

- PR-AUC on test, duplicates left in: **0.989**
- PR-AUC on test, duplicates removed: **0.992**

## Held-out SMS test (deduped)

| Model | PR-AUC | FPR at 95% recall | Recall at fixed FPR |
|---|---|---|---|
| Majority-class (constant score) | 0.124 | n/a | - |
| Keyword rules (count of categories) | 0.187 | 1.000 | - |
| TF-IDF char n-gram + LR (ours) | 0.992 | 0.003 | - |

Threshold for 95% recall on SMS test: 0.515

## India-style shift test (synthetic, deduped)

- Messages: 118 (71 scam, 47 genuine)
- PR-AUC, model: **0.591**; keyword rules: 0.977
- FPR at 95% recall (India set, its own threshold): 0.979
- Using the SMS threshold unchanged: recall 0.324, false-positive rate on genuine bank/OTP messages 0.516, on other genuine messages 0.438

The India set is generated from templates, so it is a distribution-shift check, not a real-world estimate.
