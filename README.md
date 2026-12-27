# Trading System

A Python-based trading and backtesting system. Private strategies and models
are maintained separately.

## Copilot instructions and skills

When this repository is open as the VS Code workspace and you start a fresh
GitHub Copilot Chat session using a harness that supports workspace skills, the
shared guidance in `.github/copilot-instructions.md` is applied as repository
instructions.

## Setup

## 1. Install dependencies

```bash
pip install -r requirements.txt
pip install -e .
```

## 2. Activate venv and run scripts locally

```bash
python -m venv .venv
.venv\Scripts\activate
cd scripts
py run_trading_system.py --strategy Example --test 
```

## 3. Login to AWS SSO profile

```bash
aws sso login --profile {profile}
aws sts get-caller-identity --profile {profile}
```

## 4. Build and run locally using Docker

```bash
docker build -t trading-system-public:local .

docker run --rm --env-file .env `
--mount "type=bind,source=$env:USERPROFILE\.aws,target=/home/app/.aws,readonly" `
trading-system-public:local --strategy Example 
```

## 5. Tag and push images to AWS ECR

```bash
docker tag trading-system-public:local {account id}.dkr.ecr.ap-southeast-1.amazonaws.com/{ecr repo}:public-1.0
```

### Pushing to AWS ECR using ECR credential helper : docker-credential-ecr-login
```bash
docker-credential-ecr-login version

$env:AWS_PROFILE = "{profile}"
docker push {account id}.dkr.ecr.ap-southeast-1.amazonaws.com/{ecr repo}:public-1.0
```

### Pushing to AWS ECR using ECR login
```bash
aws ecr get-login-password --region ap-southeast-1 --profile {profile}

aws ecr get-login-password --region ap-southeast-1 --profile {profile} | `
docker login --username AWS --password-stdin {account id}.dkr.ecr.ap-southeast-1.amazonaws.com
```

## 6. Run Backtest

```bash
python scripts/backtest.py
```

## 7. Run Tests

```bash
pytest                                  # all tests
pytest tests/unit/clients -v            # one folder, verbose
pytest -k closed_campaign               # by name
```
