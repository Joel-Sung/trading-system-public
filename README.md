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

`StorageClient` is the abstract parent of `LocalClient` and `S3Client`.
`StorageClient.create(ClientType.S3, s3_bucket=...)` returns an `S3Client`, which
stores CSV data in S3 using the object key as `file_name`:

```python
from storage.client.storage_client import ClientType, StorageClient

storage = StorageClient.create(ClientType.S3, s3_bucket="my-bucket")
storage.save(data, "portfolio/data.csv")
rows = storage.load("portfolio/data.csv", mapper)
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

Use `ClientType.LOCAL` (a `LocalClient`) to store files locally instead.

## Trading container

The image packages the public `Example` strategy and runs
`scripts/run_trading_system.py` once, then exits. The two editable Git entries
in `requirements.txt` are excluded from the image build: the public package is
installed from this checkout, and the separately maintained private package is
not used by this entry point. Private strategies require their own integration.
The build context excludes `.env`, credentials, data, logs, and virtual
environments.

**A run can place orders and write to S3.** `--test` only limits the ticker
universe to AAPL; it is not a dry run. The current Tiger client uses
`TIGER_DEMO_ACCOUNT`, including when `--test` is omitted. Use isolated demo
credentials and a separate S3 bucket for development.

### Build and run locally

From the project root, with Docker running:

```bash
docker build -t trading-system:local .

docker run --rm --env-file .env --mount "type=bind,source=$env:USERPROFILE\.aws,target=/home/app/.aws,readonly" trading-system:local 
docker run --rm --env-file .env trading-system:local -strategy Example
docker run --rm --env-file .env trading-system:local -test
```

For an actual run, supply these environment variables at runtime:

| Variable | Purpose |
| --- | --- |
| `TIGER_PRIVATE_KEY_PK1` | Base64-encoded PKCS#1 RSA private key, without PEM markers |
| `TIGER_ID` | Tiger ID |
| `TIGER_DEMO_ACCOUNT` | Tiger demo account used by the current client |
| `AWS_S3_BUCKET` | Bucket for portfolio data and backups |
| `AWS_EMAIL` | SES-verified address used as both sender and recipient |
| `AWS_DEFAULT_REGION` | AWS region for S3 and SES |

For example, prepare an untracked `docker.env` file with those `KEY=value`
entries and short-lived AWS credentials (`AWS_ACCESS_KEY_ID`,
`AWS_SECRET_ACCESS_KEY`, and `AWS_SESSION_TOKEN` when applicable), then run:

```bash
docker run --rm --env-file docker.env \
  -v trading-system-logs:/app/logs \
  trading-system:local --strategy Example --test
```

```cmd
docker run --rm --env-file .env ^
  -v trading-system-logs:/app/logs ^
  trading-system:local --strategy Example --test
```

Docker's env-file format is not the same as a shell or `.env` file: quote
characters are literal. Put the key's base64 body on one line, without PEM
headers or footers. Protect the file and do not commit it. Alternatively, supply
credentials through Docker environment variables; a local AWS SSO login is not
automatically available inside the container.

#### Using an AWS SSO profile locally

The host's AWS config and SSO login cache are not included in the image.
Setting `AWS_PROFILE` alone therefore results in `ProfileNotFound`. Log in on
the host, then mount its AWS configuration directory read-only into the
container user's home. In Windows PowerShell, from the project root:

```powershell
aws sso login --profile trading-system-profile

docker run --rm --env-file .env `
  --mount "type=bind,source=$env:USERPROFILE\.aws,target=/home/app/.aws,readonly" `
  -e AWS_PROFILE=trading-system-profile `
  -v trading-system-logs:/app/logs `
  trading-system:local --strategy Example --test
```

```cmd
aws sso login --profile trading-system-profile

docker run --rm --env-file .env ^
  --mount "type=bind,source=$env:USERPROFILE\.aws,target=/home/app/.aws,readonly" ^
  -e AWS_PROFILE=trading-system-profile ^
  -v trading-system-logs:/app/logs ^
  trading-system:local --strategy Example --test
```

On macOS or Linux, use
`--mount "type=bind,source=$HOME/.aws,target=/home/app/.aws,readonly"` instead.
Replace the profile name with your own. The env file must still contain the
Tiger, bucket, email, and region settings listed above; remove any conflicting
static AWS credentials or custom AWS config/cache paths from it when using SSO.
The mount gives the container read access to your AWS config and cached SSO
tokens, so use it only with trusted images. Ensure Docker Desktop can access the
host directory. If the SSO session expires or refresh fails on the read-only
mount, log in again on the host and start a new container. No image rebuild is
needed for these runtime options.

To check authentication without running the trading engine, use this PowerShell
command after logging in (set the region to your AWS region):

```powershell
docker run --rm --entrypoint python `
  --mount "type=bind,source=$env:USERPROFILE\.aws,target=/home/app/.aws,readonly" `
  -e AWS_PROFILE=trading-system-profile -e AWS_DEFAULT_REGION=ap-southeast-1 `
  trading-system:local -c 'import boto3; print(bool(boto3.Session().get_credentials().get_frozen_credentials()))'
```

It prints `True` when SSO credentials are obtained; it does not test S3 or SES
permissions.

For Fargate, use the task role described below rather than mounting a local SSO
cache or setting a local `AWS_PROFILE`.

The container runs as UID 10001. Its working directory is `/app`; local log
files are written under `/app/logs`, so mounted directories must be writable by
that UID. The named volume above retains them after the container exits.
Without a mount, container files are ephemeral. Omit `--strategy` only for an
interactive run with `docker run -it`; scheduled runs must specify it.

### ECR and scheduled Fargate runs

Build for the task's CPU architecture and push to an existing private ECR
repository. For example, from a Bash-compatible shell using x86-64:

```bash
REGION=ap-southeast-1
ACCOUNT_ID=123456789012
REPOSITORY=trading-system
IMAGE="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$REPOSITORY"
aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com"
docker buildx build --platform linux/amd64 --tag "$IMAGE:1.0.0" --push .
```

Create a Linux Fargate task definition with `awsvpc` networking, a supported
CPU/memory combination, `X86_64` runtime architecture, the ECR image (prefer an
immutable image digest), and a container command of `["--strategy", "Example"]`.
Use `ARM64` and build `linux/arm64` instead if that is the selected task
architecture. Do not create a long-running ECS service for this one-shot job.
Set the bucket, email, and region as container environment variables. Inject the
three Tiger values as ECS `secrets` from Secrets Manager or Systems Manager
Parameter Store; do not put their values in the image or task definition.

Configure these separate roles and prerequisites:

* The **task execution role** needs ECR image-pull and CloudWatch Logs
  permissions (the `AmazonECSTaskExecutionRolePolicy` managed policy covers
  these), plus permission to read injected secrets and decrypt them if needed.
* The **task role** supplies boto3 credentials: allow `s3:GetObject` and
  `s3:PutObject` on the portfolio and backup keys, `s3:ListBucket` on the bucket,
  `ses:SendEmail` for the verified SES identity, and any required KMS access.
  SES sandbox restrictions also apply. Do not inject static AWS credentials.
* Configure the `awslogs` log driver and an existing CloudWatch log group for
  stdout/stderr. Detailed application and broker logs still go to files in
  `/app/logs`, not CloudWatch; use a writable EFS mount there or another
  separately configured log collection mechanism if those files must persist.
* Select subnets and security groups with outbound access to Tiger, ECR, S3,
  SES, CloudWatch Logs, and the configured secrets service, using NAT or
  appropriate VPC endpoints. Fargate's default ephemeral storage and log files
  disappear when the task stops.

Create an EventBridge Scheduler schedule with an ECS `RunTask` target, the task
definition, cluster, Fargate launch type, and network configuration. Its execution
role must trust `scheduler.amazonaws.com` and have `ecs:RunTask` and
`iam:PassRole` for the task and execution roles. Configure the schedule's time
zone explicitly. The container defaults to UTC; set `TZ` (for example
`Asia/Singapore`) if the engine's local `datetime.now()` should use a different
time zone. Schedule only when appropriate for the market.

Scheduler retries and overlapping runs can cause duplicate orders or concurrent
portfolio writes; the application does not provide a scheduling lock. Configure
retry limits, alerting, and operational controls to prevent overlapping runs
and investigate failures before rerunning. Monitor Scheduler delivery failures,
ECS task stop reasons and exit codes, and the configured logs.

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
