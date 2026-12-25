# Dataset provenance

## Source

| Field | Value |
| --- | --- |
| Name | Phishing Email Dataset, also listed as Phishing Email Detection |
| Original creator | Cyber Cop (`subhajournal`) on Kaggle |
| Original URL | `https://www.kaggle.com/datasets/subhajournal/phishingemails` |
| Mirror used by `fetch_dataset.py` | `https://huggingface.co/datasets/zefang-liu/phishing-email-dataset` |
| File | `Phishing_Email.csv` |
| Access date | 2026-12-24 |
| License | GNU Lesser General Public License 3.0 (LGPL-3.0) |
| License URL | `https://www.gnu.org/licenses/lgpl-3.0.html` |
| File size | 52034604 bytes |
| SHA-256 | `18ef4fff1acb8986f0ab01e83ede6025420c829656af5a377560fce17e153b97` |

The Hugging Face dataset card states that the mirror is a direct copy of the Kaggle dataset and carries LGPL-3.0. The raw CSV stays out of git. `python ml/scripts/fetch_dataset.py` downloads it and verifies the digest.

## Labels

The CSV columns are an unnamed row index, `Email Text`, and `Email Type`. `dataset.py` drops the index column and maps `Email Type` as follows:

| CSV value | Numeric label | Class name |
| --- | ---: | --- |
| `Safe Email` | 0 | `legitimate` |
| `Phishing Email` | 1 | `phishing` |

No labels were re-annotated or invented. There is no `suspicious` label, so the model has no third class.

## Inspection and cleaning counts

| Step | Rows |
| --- | ---: |
| Raw rows | 18650 |
| Missing `Email Text` dropped | 16 |
| Unknown labels dropped | 0 |
| Rows shorter than 20 characters dropped | 549 |
| Exact and normalized duplicates dropped | 585 |
| Clean rows | 17500 |
| Clean `legitimate` rows | 10973 |
| Clean `phishing` rows | 6527 |
| Train rows, 80%, stratified | 14000 |
| Test rows, 20%, stratified | 3500 |

`dataset.py` deduplicates on lowercased, whitespace-collapsed text before `train_test_split`. That order keeps a message from appearing in both train and test. Deduplication normalizes text for comparison only; the model receives the original text. `seed` is 42.

## Privacy and handling

The corpus is a public research dataset of previously published emails. Cordon does not train on user-submitted messages. At runtime, the analyser does not store submitted message bodies, and the database has no column for them. The UI warns learners not to paste real passwords, one-time codes, or private messages.

Full cleaning logic is in `ml/scripts/dataset.py`. Reproduction commands are in [Reproduce the ML training run](../docs/REPRODUCE.md). Results and limits are in [Model notes](README.md).
