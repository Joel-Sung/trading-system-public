# Trading System

A Python-based trading and backtesting system. Private strategies and models
are maintained separately.

## Copilot instructions and skills

When this repository is open as the VS Code workspace and you start a fresh
GitHub Copilot Chat session using a harness that supports workspace skills, the
shared guidance in `.github/copilot-instructions.md` is applied as repository
instructions.

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
pip install -e .
```

### 2. Activate venv and run scripts locally

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows**

```bash
python -m venv .venv
.venv\Scripts\activate
cd scripts
py run_trading_system.py --test --strategy Example
```

### 3. Build and run locally using Docker

From the project root, choose your shell. `-e ENV=prod` overrides `ENV=dev`
in `.env`. The AWS mount supplies credentials to the container; the Docker
`awslogs` driver separately needs daemon-side AWS credentials and a region.

**Windows CMD**

```powershell
docker build -t trading-system-public:local .

docker run --rm --env-file .env ^
  -v trading-system-logs:/app/logs ^
  trading-system-public:local --strategy Example --test

docker run --rm --env-file .env trading-system-public:local --strategy Example --test
```

4. Login to AWS SSO profile

**Windows Command Prompt (cmd)**

```cmd
aws sso login --profile trading-system-profile
```

### Check AWS identity

Check the selected AWS profile:

```bash
aws sts get-caller-identity --profile trading-system-profile
```

## 4. Run Backtest

```bash
python scripts/backtest.py
```

## 5. Run Tests

Run from the project root. Install pytest first if needed: `pip install -e ".[dev]"`.

```bash
pytest                                  # all tests
pytest tests/unit/clients -v            # one folder, verbose
pytest -k closed_campaign               # by name
```

If `pytest` or `python -m pytest` reports `No module named pytest`, the virtual environment is not active. Activate it (`.venv\Scripts\activate`), or call it directly with `.venv\Scripts\python.exe -m pytest`.

