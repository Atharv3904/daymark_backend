---
name: backend-database
description: Use when developing, modifying, reviewing, debugging, or testing DayMark backend database operations, repositories, SQL queries, transactions, or data models.
---

# DayMark Backend Database Skill

Follow `docs/architecture/backend_architecture.md`, `database.py`, and approved feature specs. Flag unresolved schema/migration decisions (`DEC-*`) instead of assuming.

## Repository & SQL Rules

- **Layer Boundary:** Keep all SQL queries and row mapping inside `repository.py`; never query the pool from routers or schemas.
- **Connection Pooling:** Reuse the established `psycopg_pool.ConnectionPool` (`database.py`); never open ad-hoc unpooled connections or leak `DATABASE_URL` credentials.
- **Parameterized SQL:** Always pass parameters separately (`cursor.execute("... WHERE id = %s", (val,))`); never concatenate or f-string user input into SQL.
- **Transactions:** Wrap multi-step atomic writes in `with connection.transaction():` and ensure clean rollback on failure.
- **Integrity & Ownership:** Enforce `NOT NULL`, `UNIQUE`, foreign keys, indexes, and `WHERE user_id = %s` isolation on user-owned records.
- **Efficiency & Scope:** Avoid N+1 or unnecessary queries, ORMs without approval, and unrelated schema changes.

## Verification

Test CRUD operations, constraint violations (`UNIQUE`/FK), transaction rollbacks, connection/pool errors, and cross-user isolation.
