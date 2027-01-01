# Cordon ML evaluation report (v1)

Generated: 2026-12-24T14:39:02.933378+00:00

## Dataset

- Source file: `Phishing_Email.csv`, sha256 `18ef4fff1acb8986f0ab01e83ede6025420c829656af5a377560fce17e153b97`
- Raw rows: 18650, missing text: 16, duplicates removed: 585
- Clean rows: 17500
- Class distribution: {'legitimate': 10973, 'phishing': 6527}

## Method

The split is stratified 80/20 train/test with seed 42. Exact and whitespace/case-normalized duplicates were removed before the split. TfidfVectorizer (1-2 grams, min_df=2, max_features=50000, sublinear_tf) sits inside a scikit-learn Pipeline with LogisticRegression (C=1.0, max_iter=1000) and sees training text only.

## Held-out test results

| Model | Accuracy | Precision (phishing) | Recall (phishing) | F1 (phishing) |
| --- | ---: | ---: | ---: | ---: |
| Majority-class baseline | 0.6271 | 0.0000 | 0.0000 | 0.0000 |
| TF-IDF + Logistic Regression | 0.9860 | 0.9883 | 0.9739 | 0.9811 |

### Per-class support

| Class | Precision | Recall | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| legitimate | 0.9846 | 0.9932 | 0.9889 | 2195 |
| phishing | 0.9883 | 0.9739 | 0.9811 | 1305 |

### Confusion matrix (rows are true labels, columns are predicted labels)

| | legitimate | phishing |
| --- | ---: | ---: |
| legitimate | 2180 | 15 |
| phishing | 34 | 1271 |

`confusion_matrix_v1.png` shows the same matrix.

## Reading these numbers

Recall on the phishing class is the share of phishing messages the model catches. A false negative labels phishing as legitimate, and that is the costly error in training. A false positive flags legitimate mail as phishing and trains unnecessary suspicion. Accuracy alone hides both on an imbalanced dataset, so the majority-class baseline sits beside the model.

The output score is uncalibrated. The app shows it as an uncalibrated model score, not as a probability. Deterministic heuristic indicators appear separately. This is a binary classifier trained on historical email text. It has no validated third class, no URL inspection, and no knowledge of the sender's real identity.
