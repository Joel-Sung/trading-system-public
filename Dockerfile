FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt pyproject.toml ./
# The editable Git entries refer to the public checkout and an unrelated private
# package. Install this checkout below instead of fetching either repository.
RUN sed '/^-e git+https:\/\/github.com\/Joel-Sung\/trading-system-\(private\|public\)\.git@/d' requirements.txt > /tmp/requirements.txt \
    && pip install --no-cache-dir -r /tmp/requirements.txt \
    && rm /tmp/requirements.txt

COPY src/ src/
COPY scripts/run_trading_system.py scripts/run_trading_system.py
RUN pip install --no-cache-dir --no-deps . \
    && useradd --uid 10001 --create-home app \
    && mkdir -p /app/logs /app/data/trading \
    && chown -R app:app /app/logs /app/data

USER app
ENTRYPOINT ["python", "scripts/run_trading_system.py"]
