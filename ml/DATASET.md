# Dataset provenance

## Phishing email dataset (analyser)

| Field | Value |
| --- | --- |
| Name | Phishing Email Dataset / Phishing Email Detection |
| Original creator | Cyber Cop (`subhajournal`) on Kaggle |
| Original URL | `https://www.kaggle.com/datasets/subhajournal/phishingemails` |
| Mirror used by `fetch_dataset.py` | `https://huggingface.co/datasets/zefang-liu/phishing-email-dataset` |
| File | `Phishing_Email.csv` |
| License | LGPL-3.0 |
| SHA-256 | `18ef4fff1acb8986f0ab01e83ede6025420c829656af5a377560fce17e153b97` |

Cleaning (seed 42, dedupe before split): 18,650 raw -> 16 missing dropped -> 549 short dropped -> 585 duplicates dropped -> 17,500 clean (10,973 legitimate, 6,527 phishing). Split: 14,000 train / 3,500 test.

## Detection-lab datasets

`python ml/scripts/fetch_detection_datasets.py` downloads these into `ml/data/` and verifies SHA-256. Raw files stay out of git.

### Malicious URL (`malicious_url`)
- Source: `ealvaradob/phishing-dataset` (`urls.json`), Apache-2.0. 835,697 raw records.
- Cleaned: 819,530; deterministic stratified sample 120,000 (60,000 per class, seed 42).
- Split: 96,000 train / 12,000 validation / 12,000 test.
- SHA-256: `32cfba42892c915b041a3f0ca6ffd0f484b2590c4c2ca91b13d3ea1330b2c9bd`.

### Network flows (`network_flow`)
- Source: NSL-KDD (UNB CIC), mirror `defcom17/NSL_KDD` (`KDDTrain+.txt`, `KDDTest+.txt`).
- 148,517 labelled rows total. 38 numeric features used; `protocol_type`, `service`, `flag`, `difficulty` excluded.
- Labels grouped: `normal -> benign`, attacks -> `DoS`, `PortScan`, `RemoteAccess`, `PrivilegeEscalation`.
- Pooled and re-split 80/10/10 stratified (118,813 / 14,852 / 14,852). Not comparable to papers that keep KDDTest+ fully held out.
- SHA-256: KDDTrain+ `1b86d2f957b33082081bba410fe129b475efebcc13c9014c3f447c8271aadf95`, KDDTest+ `fa46b0935342616aa83b7c2578db355b6a7aaabbc492248172c7a1e8b7ab8f84`.

### Static PE malware (`malware_static`)
- Source: Kaggle `aashishzzz/malware-detection-dataset-with-new-malware-info` (mirror jason1966 on Hugging Face), CC0-1.0.
- 1,156 rows (583 benign, 573 malware), 25 numeric PE features. `File` excluded.
- Split: 809 train / 173 validation / 174 test.
- SHA-256: `a0923ac3953115d70937c094304469ef15f169958fb092e6265abe10379a5a8b`.

## Bundled datasets for in-app retraining

`scripts/build_bundled_datasets.py` writes compressed real subsets to `ml/bundled_datasets/` with `manifest.json`. The backend registers them as `bundled-dataset-*` rows so admins can retrain bundled models without uploading data.

| Task | File | Rows | Gzip bytes |
| --- | --- | ---: | ---: |
| `phishing_text` | `phishing_text.csv.gz` | 6,000 | 1,977,373 |
| `malicious_url` | `malicious_url.csv.gz` | 120,000 | 2,986,234 |
| `network_flow` | `network_flow.csv.gz` | 148,517 | 1,977,716 |
| `malware_static` | `malware_static.csv.gz` | 1,156 | 52,651 |

Gzip SHA-256 values are in `ml/bundled_datasets/manifest.json`.
