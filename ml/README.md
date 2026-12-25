# About the message classifier

Cordon's analyser uses one local scikit-learn model on text the learner pastes in. The model has two validated classes: `legitimate` and `phishing`. The product does not claim a third class, because the dataset has no third label.

![Confusion matrix for the held-out test set](artifacts/confusion_matrix_v1.png)

## What was trained

`scripts/dataset.py` loads `Phishing_Email.csv`, drops missing or very short rows, and removes exact and whitespace/case-normalized duplicates. It then splits the data 80/20 with `random_state=42` and stratification. `scripts/train.py` fits `TfidfVectorizer` (1 to 2 grams, `min_df=2`, `max_df=0.95`, `max_features=50000`, `sublinear_tf=True`) inside a Pipeline with `LogisticRegression(C=1.0, max_iter=1000, random_state=42)`. The vectorizer sees training text only. `DummyClassifier(strategy="most_frequent")` provides the baseline, also fitted on training data.

The fitted Pipeline and its metadata are saved as `artifacts/phishing_model_v1.joblib`. At runtime, `backend/app/ml_service.py` loads that artifact once during FastAPI startup. A missing artifact produces HTTP 503 with code `MODEL_UNAVAILABLE`.

## Measured results

The held-out test set has 3500 rows: 2195 legitimate and 1305 phishing.

| Model | Accuracy | Precision (phishing) | Recall (phishing) | F1 (phishing) |
| --- | ---: | ---: | ---: | ---: |
| Majority-class baseline | 0.6271 | 0.0000 | 0.0000 | 0.0000 |
| TF-IDF + Logistic Regression | 0.9860 | 0.9883 | 0.9739 | 0.9811 |

The confusion matrix has 2180 true negatives, 15 false positives, 34 false negatives, and 1271 true positives. The majority baseline gets 62.71% accuracy by predicting `legitimate` for every message, so it catches no phishing at all.

Recall on the phishing class measures how many phishing messages the model catches. A missed phishing message is the expensive error in training, so recall matters more than raw accuracy. False positives matter too, because flagging normal mail trains unnecessary suspicion. Reporting the baseline beside the model makes both visible.

## Explanation and limits

The backend shows two separate blocks. The model block reports a phishing-class score from `predict_proba` and labels it uncalibrated. It is not a calibrated probability and not a security verdict. `backend/app/heuristics.py` runs nine deterministic checks for urgency, credential requests, payment pressure, link wording, authority claims, secrecy, generic greetings, threats, and sender mismatch. Those checks are not model features, and a single phrase does not prove malicious intent.

The 34 false negatives and 15 false positives are real failure modes. The corpus is historical email text, mostly from the 2000s, so SMS, chat messages, and modern brand impersonation sit outside the training distribution. Short messages with little vocabulary and legitimate mail that quotes promotional text are the weak spots. A `likely_legitimate` result never proves a message is safe.

## Model artifact in deployment

The fitted pipeline at `artifacts/phishing_model_v1.joblib` is committed to the repository. `MODEL_ARTIFACT` points to `../ml/artifacts/phishing_model_v1.joblib` relative to `backend/`, and the Render backend loads that file at startup. A new commit to the artifact takes effect on the next Render deploy. A missing or corrupt artifact makes the analysis endpoint return HTTP 503 with code `MODEL_UNAVAILABLE`.

Dataset facts and license are in [Dataset provenance](DATASET.md). Evaluation numbers and test results are in [Test report](../docs/TEST_REPORT.md). To repeat the training run, see [Reproduce the ML training run](../docs/REPRODUCE.md).
