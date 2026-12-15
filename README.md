# Trading System

A Python-based trading and backtesting system. Private strategies and models
are maintained separately.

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

Use `S3Client` for S3 CSV storage or `ClientType.LOCAL` for local files:

```python
from storage.client.storage_client import ClientType, StorageClient

storage = StorageClient.create(ClientType.S3, s3_bucket="my-bucket")
storage.save(data, "portfolio/data.csv")
rows = storage.load("portfolio/data.csv", mapper)
```

S3 uses boto3's credential chain. For development, run `aws sso login` (add
`--profile <name>` and set `AWS_PROFILE=<name>` for a named profile). Configure
a region and the required S3 and KMS permissions; `s3:ListBucket` enables
missing-object detection. Missing or empty objects load as an empty list.
Do not commit credentials.

## Trading container

The image runs the public `Example` strategy once and exits. Private strategies
require separate integration. Credentials, data, and logs are excluded from the
build context.

**Runs can place orders and write to S3.** `--test` limits tickers to AAPL; it
is not a dry run. The Tiger client uses `TIGER_DEMO_ACCOUNT`. Use isolated demo
credentials and a separate development bucket.

### Build and run locally

From the project root, choose your shell. `-e ENV=prod` overrides `ENV=dev`
in `.env`. The AWS mount supplies credentials to the container; the Docker
`awslogs` driver separately needs daemon-side AWS credentials and a region.

**Windows PowerShell**

```powershell
docker build -t trading-system-public:local .

docker run --rm `
  --env-file .env -e ENV=prod `
  --mount "type=bind,source=$env:USERPROFILE\.aws,target=/home/app/.aws,readonly" `
  --log-driver=awslogs `
  --log-opt awslogs-group=/ecs/eventbridge-python-job-dev `
  trading-system-public:local --strategy Example --test
```

**Windows Command Prompt (cmd)**

```cmd
docker build -t trading-system-public:local .

docker run --rm ^
  --env-file .env -e ENV=prod ^
  --mount "type=bind,source=%USERPROFILE%\.aws,target=/home/app/.aws,readonly" ^
  --log-driver=awslogs ^
  --log-opt awslogs-region=ap-southeast-1 ^
  --log-opt awslogs-group=trading-system-log-group ^
  --log-opt awslogs-stream=trading-system-log-stream ^
  trading-system-public:local --strategy Example --test
```

### Read CloudWatch logs

Use the matching log group, stream, region, and profile:

```bash
aws logs get-log-events \
  --log-group-name /ecs/eventbridge-python-job-dev \
  --log-stream-name local-test-run \
  --region ap-southeast-1 \
  --profile my-dev-profile
```

### Runtime configuration

`ENV=prod` logs to stdout for collection. `ENV=dev` or an unset `ENV` logs to
`/app/logs`; use a volume to retain files. Other values are rejected. Supply:

| Variable | Purpose |
| --- | --- |
| `TIGER_PRIVATE_KEY_PK1` | Base64-encoded PKCS#1 RSA private key, without PEM markers |
| `TIGER_ID` | Tiger ID |
| `TIGER_DEMO_ACCOUNT` | Tiger demo account used by the current client |
| `AWS_S3_BUCKET` | Bucket for portfolio data and backups |
| `AWS_EMAIL` | SES-verified address used as both sender and recipient |
| `AWS_DEFAULT_REGION` | AWS region for S3 and SES |
| `ENV` | `dev` for file logging (default), or `prod` for stdout logging |

### Run with a local log volume

Prepare an untracked `docker.env` with the required settings and short-lived AWS
credentials (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, and, when needed,
`AWS_SESSION_TOKEN`). Docker treats quotes in env files literally. Mounted log
directories must be writable by UID 10001.

**macOS / Linux**

```bash
docker run --rm --env-file docker.env \
  -v trading-system-logs:/app/logs \
  trading-system-public:local --strategy Example --test
```

**Windows Command Prompt (cmd)**

```cmd
docker run --rm --env-file .env ^
  -v trading-system-logs:/app/logs ^
  trading-system-public:local --strategy Example --test
```

Put the private key's base64 body on one line without PEM markers. Protect env
files and do not commit them.

### Run with an AWS SSO profile

Log in on the host and mount the AWS configuration and SSO cache. Replace the
profile name and remove conflicting static credentials from the env file.
Use trusted images: the mount exposes the host's AWS configuration and cache.
The `awslogs` driver needs its own daemon-side credentials.

**Windows PowerShell**

```powershell
aws sso login --profile trading-system-profile

docker run --rm --env-file .env `
  --mount "type=bind,source=$env:USERPROFILE\.aws,target=/home/app/.aws,readonly" `
  -e AWS_PROFILE=trading-system-profile `
  -v trading-system-logs:/app/logs `
  trading-system-public:local --strategy Example --test
```

**Windows Command Prompt (cmd)**

```cmd
aws sso login --profile trading-system-profile

docker run --rm --env-file .env ^
  --mount "type=bind,source=%USERPROFILE%\.aws,target=/home/app/.aws,readonly" ^
  -e AWS_PROFILE=trading-system-profile ^
  -v trading-system-logs:/app/logs ^
  --log-driver=awslogs ^
  --log-opt awslogs-region=ap-southeast-1 ^
  --log-opt awslogs-group=trading-system-log-group ^
  trading-system-public:local --strategy Example --test
```

On macOS or Linux, use
`--mount "type=bind,source=$HOME/.aws,target=/home/app/.aws,readonly"` instead.
If the session expires, log in again and start a new container.

### Check container authentication

After SSO login, check credentials in PowerShell without running the engine:

```powershell
docker run --rm --entrypoint python `
  --mount "type=bind,source=$env:USERPROFILE\.aws,target=/home/app/.aws,readonly" `
  -e AWS_PROFILE=trading-system-profile -e AWS_DEFAULT_REGION=ap-southeast-1 `
  trading-system-public:local -c 'import boto3; print(bool(boto3.Session().get_credentials().get_frozen_credentials()))'
```

`True` confirms credentials are available, not that S3 or SES permissions
work. For Fargate, use a task role instead of an SSO mount. Omit `--strategy`
only for an interactive run with `docker run -it`; scheduled runs must specify it.

### ECR and scheduled Fargate runs

Build and push to an existing ECR repository (Bash, x86-64 example):

```bash
REGION=ap-southeast-1
ACCOUNT_ID=123456789012
REPOSITORY=trading-system
IMAGE="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$REPOSITORY"
aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com"
docker buildx build --platform linux/amd64 --tag "$IMAGE:1.0.0" --push .
```

For scheduled runs, configure a Fargate task with `awsvpc`, the matching CPU
architecture, and container command `["--strategy", "Example"]`. Set
`ENV=prod`, bucket, email, and region; inject Tiger credentials as ECS secrets.
Give the execution role ECR, CloudWatch, and secret access, and the task role
the required S3, SES, and KMS permissions. Configure `awslogs` and network
access to required services. Use EventBridge Scheduler with `ecs:RunTask` and
`iam:PassRole`; set the schedule time zone and container `TZ` as needed.
Retries and overlapping runs can duplicate orders or conflict on portfolio
writes: configure controls and monitor failures before rerunning.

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

### Check AWS identity

Check the selected AWS profile:

```bash
aws sts get-caller-identity --profile trading-system-profile
```
