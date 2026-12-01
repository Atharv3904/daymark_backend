---
name: backend-core
description: Use when implementing, modifying, reviewing, or testing DayMark backend shared core infrastructure, including configuration, database connections, exceptions, and security utilities.
---

# DayMark Backend Core Skill

Follow `docs/architecture/backend_architecture.md`, `backend-database`, `backend-authentication-security`, and `backend-testing`. Inspect existing code before modifying; avoid duplication and feature-specific business logic in `app/core/`.

## Core Modules (`app/core/`)
- **`config.py`:** Centralized environment configuration loaded from `.env`; validate required settings at startup and never hardcode or expose secrets.
- **`database.py`:** Manage connection pool lifecycle, connections, and transactions (`with connection.transaction():`). Reuse the existing `psycopg_pool` (`database.py`); never open duplicate pools.
- **`exceptions.py`:** Centralized application exceptions and FastAPI handlers returning consistent, safe responses without leaking stack traces, SQL, or internals.
- **`security.py`:** Approved password hashing, JWT creation/validation, cryptographic token generation/hashing, and auth helpers without logging sensitive data.

## Verification & Scope
Test config loading, DB pool/transaction lifecycle, exception mapping, and security utilities. Modify only approved files and report actual test results honestly.
