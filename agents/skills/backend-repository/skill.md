---
name: backend-repository
description: Use when implementing, modifying, reviewing, or testing DayMark backend repository and PostgreSQL data-access code.
---

# Repository Layer Skill

Read the approved feature specification, architecture, global instructions, and relevant skills first.
Keep repositories responsible for database queries and persistence—not HTTP handling or business rules.
Use the existing database pool and approved transaction patterns; do not create duplicate pools.
Use parameterized SQL for every query.
Handle constraints and database errors safely without leaking SQL details or sensitive data.
Use transactions for operations requiring atomicity.
Follow approved schema, migration, naming, and data-integrity conventions.
Test queries, persistence, constraints, failures, and transaction behavior against an isolated test database.
Never run tests against development or production data.
Modify only approved files and report verification honestly.
