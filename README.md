# Trading System

A Python-based systematic trading and backtesting system for researching and evaluating trading strategies.

The system is inspired by the position sizing, risk management, and trading principles discussed in *Trade Your Way to Financial Freedom* by Van K. Tharp.

The trading strategies and models are maintained separately and are not included in this public repository.

## Setup

### 1. Create and activate a virtual environment

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows**

```bash
python -m venv .venv
.venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
pip install -e .
```

### S3 storage

`StorageClient` can store CSV data in S3 using the object key as `file_name`:

```python
from storage.client.storage_client import FileType, StorageClient

storage = StorageClient(s3_bucket="my-bucket")
storage.save(data, "portfolio/data.csv", file_type=FileType.S3)
rows = storage.load("portfolio/data.csv", mapper, file_type=FileType.S3)
```

`S3Client` uses boto3's default credential chain, with no hard-coded profile.
For dev, run `aws sso login` (add `--profile <name>` and set `AWS_PROFILE=<name>`
if you use a named SSO profile) and make sure a region is configured. The
credentials' IAM principal needs `s3:PutObject` and `s3:GetObject` on
the bucket's relevant object keys, plus any required KMS permissions for
KMS-encrypted objects. `s3:ListBucket` on the bucket is also needed for S3 to
report a missing key as not found rather than access denied. Do not commit
credentials. Missing S3 objects and empty CSV objects load as an empty list;
permission and other AWS errors propagate.

Existing storage service calls continue to use local CSV unless explicitly
updated to request `FileType.S3` for both saving and loading.

## Run Backtest

```bash
python scripts/backtest.py
```

## Run Tests

Run from the project root. Install pytest first if needed: `pip install -e ".[dev]"`.

```bash
pytest                                  # all tests
pytest tests/unit/clients -v            # one folder, verbose
pytest -k closed_campaign               # by name
```

If `pytest` or `python -m pytest` reports `No module named pytest`, the virtual environment is not active. Activate it (`.venv\Scripts\activate`), or call it directly with `.venv\Scripts\python.exe -m pytest`.
