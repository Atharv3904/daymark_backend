---
name: backend-api-development
description: Use when developing, modifying, reviewing, debugging, or testing DayMark backend APIs, routes, request/response schemas, and HTTP behavior.
---

# DayMark Backend API Development Skill

Follow `docs/architecture/backend_architecture.md` and the feature's `spec.md` for API contracts. Report conflicts or unresolved decisions instead of assuming.

## Layer & API Rules

- **Flow:** **Router → Schema → Service → Repository → Database**.
  - **Router:** HTTP routes, methods, status codes, FastAPI `Depends` injection, and responses only—no SQL or business logic.
  - **Schema:** Pydantic request/response validation and serialization only.
  - **Service:** Business rules and workflow coordination.
  - **Repository:** Parameterized `psycopg` queries only.
- **HTTP Semantics:** Use standard REST methods and status codes (`200`, `201`, `204`, `400`, `401`, `403`, `404`, `409`, `422`, `429`, `500`) and consistent error responses without leaking internals.
- **Validation & Identity:** Validate all inputs via schemas; derive caller identity from server-side auth dependencies—never trust client-supplied `user_id`.
- **Reuse & Scope:** Reuse `app/core/` utilities and DI; avoid duplicate logic, unnecessary abstractions, and unrelated edits.

## Verification

Test `TestClient` success paths, Pydantic validation failures (`422`), auth/ownership guards (`401`/`403`), and error responses.
