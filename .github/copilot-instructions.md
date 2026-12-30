# Copilot instructions

## Scope and safety

- Work only in this public project unless the user explicitly asks to change another project. Do not use or inspect `trading_system_private` as a source of implementation details.
- Treat `.env`, credentials, account data, `data/`, and `logs/` as sensitive. Do not read, print, copy, or commit secrets; use `.env.example` for configuration shape.
- `scripts/run_trading_system.py --test` is not a full dry run: it places no broker orders, but still writes to S3 and sends email. Never launch the live entry point or other real external operations as a verification step. Prefer unit tests with stub clients.
- Keep changes surgical. Do not change functional code for a documentation-only request.

## Project map and design

- This is a Python 3.11+ package using a `src/` layout. Imports use the top-level package names (for example, `from strategy.base_strategy import BaseStrategy`); pytest's import path is configured in `pyproject.toml`.
- `scripts/run_trading_system.py` checks the environment, parses arguments, selects a strategy from `STRATEGIES`, then creates and runs `TradingEngine`.
- `trading/trading_engine_factory.py` wires the logger, clients and services into `TradingEngine`.
- The trading cycle is coordinated by `trading/trading_engine.py`: retrieve broker data, prepare data through `BaseStrategy`, load and align the portfolio, create system orders, place them through `BrokerService`, then back up and save portfolio state and send a report. Preserve these boundaries.
- `strategy/` composes the entry, sizing, stop, pyramiding, and risk models in `models/`. `indicator/` prepares market-data indicators; `portfolio/` owns campaign/leg state; `trading/handlers/` aligns that state and creates orders.
- `broker/`, `storage/`, and `mail/` separate service-level use cases from client adapters. Keep external API details in clients and use the existing stub clients/services in tests.
- Portfolio CSV compatibility matters: `Campaign.to_dict`, related domain `to_dict` methods, and `storage/mappers.py` participate in persistence. Check mappings and existing tests when changing persisted fields.

## Change and verification conventions

- Read the relevant base class, concrete example, caller, and tests before changing behavior. Extend existing abstractions rather than bypassing them.
- Follow nearby naming, formatting, type hints, domain types, and error handling. Use `MyValueError` where neighboring domain code uses it; do not silently replace invalid or failed operations with success-shaped defaults.
- Raise `MyValueError` instead of Python's built-in `ValueError`.
- Reference market-data columns using the `Indicator` enum rather than string literals.
- Add or update focused pytest coverage for behavior changes. Tests live under `tests/`; run the smallest relevant test selection, or `python -m pytest` for the suite when appropriate. The project config declares `pytest` as a development extra.
- Do not use live broker, AWS, or email services for tests. Explicitly report when a check cannot be run rather than implying it passed.
- Do not edit README.md unless otherwise instructed.
