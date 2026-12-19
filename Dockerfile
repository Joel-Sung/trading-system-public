FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Singapore

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime \
    && echo "$TZ" > /etc/timezone \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt pyproject.toml ./
RUN sed '/^-e /d' requirements.txt > /tmp/requirements.txt \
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
