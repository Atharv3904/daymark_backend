# DayMark Backend Architecture

## 1. Purpose and Architectural Principles

This document defines the stable architectural rules and conventions for the DayMark backend (`daymark-backend/`).

- **Feature-based modularity:** Organize backend code by business capability (`app/modules/<feature>/`) with clear layer boundaries.
- **Simplicity & maintainability:** Avoid unnecessary abstractions, boilerplate, or Clean Architecture overengineering.
- **Server-side authority:** Authentication, authorization, input validation, and user-ownership enforcement belong on the backend.
- **Explicit integration contracts:** API routes, payloads, and error formats are aligned with the Flutter client (`daymark_tracking/`).

---

## 2. Backend Architecture and Request Flow

All API requests follow a linear, predictable flow:

```text
Flutter Client
  ↓ HTTP + JSON
FastAPI Router (endpoint & dependency injection)
  ↓ validates input
Request Schema (Pydantic)
  ↓ passes validated data
Service (business rules & workflow orchestration)
  ↓ calls data operations
Repository (parameterized SQL queries)
  ↓ executes via connection pool
PostgreSQL
```

Responses flow back through `Repository → Service → Response Schema → JSON HTTP Response`.

---

## 3. Layer Responsibilities and Restrictions

| Layer | Responsibilities | Restrictions |
|---|---|---|
| **Router (`router.py`)** | Define endpoints, HTTP methods, status codes, FastAPI dependencies (`Depends`), and return serialized responses. | No SQL queries, no business logic, no direct database pool access. |
| **Schema (`schemas.py`)** | Define Pydantic request validation, field constraints, and response shapes. | No database operations, no HTTP routing, no business workflows. |
| **Service (`service.py`)** | Implement business rules, feature workflows, transaction boundaries, and cross-module coordination. | No HTTP `Request`/`Response` handling, no raw SQL strings. |
| **Repository (`repository.py`)** | Execute parameterized SQL queries (`%s` placeholders) and map database rows to plain Python structures/models. | No HTTP status codes, no business rules, no string-interpolated SQL. |
| **Database (`database.py` / `core/database.py`)** | Manage the PostgreSQL connection pool and yield connections/transactions. | No feature-specific queries or business logic. |

---

## 4. Feature-Based Module Organization

- Feature modules reside under `app/modules/<feature>/` (e.g., `authentication`, `profile`, `tasks`).
- Each module contains only the files its complexity requires (`router.py`, `schemas.py`, `service.py`, `repository.py`, and optionally `models.py` or `exceptions.py`).
- Keep modules independent. When one feature must trigger another (e.g., profile initialization during registration), coordinate at the service boundary per the approved specification.

---

## 5. Shared Components and Responsibilities (`app/core/`)

Shared cross-cutting infrastructure belongs in `app/core/`:

- **`config.py`:** Centralized environment configuration and validation at startup.
- **`database.py`:** Shared database dependency helpers wrapping the `psycopg_pool` connection pool.
- **`security.py`:** Password hashing/verification, token creation/validation, and `get_current_user` auth dependency.
- **`exceptions.py`:** Application-level exceptions and centralized FastAPI exception handlers.

---

## 6. Database Access Conventions

- **Driver & Pooling:** Use `psycopg` (v3) with `psycopg_pool.ConnectionPool` (configured via `DATABASE_URL`).
- **Parameterized SQL:** Always bind user values via query parameters; never interpolate user input into SQL strings.
- **Transactions:** Wrap multi-step atomic writes in explicit database transactions (`with connection.transaction():`).
- **Schema Integrity:** Enforce validity with `NOT NULL`, `UNIQUE`, foreign keys, indexes on lookup columns, and `created_at` / `updated_at` timestamps.
- **Migrations:** *(Proposed — see Section 15 for approval)* Manage schema changes via versioned migrations rather than ad-hoc manual edits.

---

## 7. API Organization and Versioning

- Mount feature routers under a versioned API prefix (e.g., `/api/v1/<feature>/...`) while keeping health/readiness endpoints at the root.
- Follow standard REST semantics:
  - `GET` → `200 OK`
  - `POST` (resource creation) → `201 Created` (`200 OK` for non-creation actions such as login/logout)
  - `PATCH` / `PUT` → `200 OK`
  - `DELETE` → `204 No Content` or `200 OK`

---

## 8. Request / Response Conventions

- All API endpoints exchange `application/json` payloads.
- Pydantic schemas validate types, required fields, formats, and bounds at the API boundary.
- Responses return explicit, documented fields and must never leak internal database columns, password hashes, or secrets.

---

## 9. Error-Handling Conventions

- **Validation errors:** FastAPI/Pydantic returns `422 Unprocessable Entity` with structured field details (`detail`), which Flutter's `DioClient` already parses.
- **Application errors:** Services raise domain/application exceptions; centralized FastAPI handlers translate them into consistent HTTP status codes (`400`, `401`, `403`, `404`, `409`, `429`, `500`) without exposing stack traces or SQL errors.
- **Exact error envelope:** *(Proposed — see Section 15 for approval)*.

---

## 10. Authentication and Authorization Principles

- **Server-side identity:** Protected endpoints resolve the caller via a server-side `get_current_user` dependency from the verified token — never from a client-supplied `user_id`.
- **Ownership enforcement:** Every query accessing or mutating user-owned data must filter by the authenticated `user_id`.
- **Least privilege:** Separate public endpoints (register, login, forgot/reset password, email verification) from authenticated endpoints.

---

## 11. Security Principles

- Keep secrets (`DATABASE_URL`, signing keys, SMTP credentials) strictly in `.env` (gitignored) and provide `.env.example` with placeholder values.
- Never store plaintext passwords or log passwords, access/refresh tokens, or recovery secrets.
- Configure `CORSMiddleware` with explicit allowed origins in non-local environments.
- Rate-limit sensitive public authentication endpoints to prevent brute-force and enumeration attacks.

---

## 12. Testing Strategy

- Use `pytest` with FastAPI `TestClient` (`httpx`) for automated verification.
- **Service tests:** Verify business rules and error handling with mocked repositories.
- **API tests:** Verify routing, schema validation (`422`), status codes, auth guards (`401`/`403`), and response payloads.
- **Repository tests:** Verify parameterized SQL queries and database constraints against an isolated test database or rolled-back transaction.

---

## 13. Flutter–Backend Integration Boundaries

- Flutter (`daymark_tracking/`) communicates exclusively via HTTP REST (`DioClient`).
- Backend schemas and status codes must match Flutter's documented expectations (`DioClient.mapDioException` and feature contracts).
- Whenever a backend endpoint or payload changes, both the backend specification and Flutter integration contract must be updated together.

---

## 14. Rules for Adding and Developing Features

1. Inspect the existing codebase, `agents/agents.md`, and the feature's `spec.md` + Flutter contract first.
2. Confirm any unresolved API, schema, or security decisions before coding.
3. Define the database migration/table and Pydantic schemas.
4. Implement `repository.py` → `service.py` → `router.py`, then mount the router in `app/main.py`.
5. Add automated tests covering success, validation, authorization/ownership, and error cases.

---

## 15. Pending Architectural Decisions Requiring Approval

The following architectural choices are **proposed** and require explicit approval before implementation:

1. **Token & Session Strategy:** JWT access tokens + hashed refresh tokens stored in PostgreSQL (supporting expiry and revocation) vs an alternative session mechanism.
2. **Password Hashing Algorithm:** `argon2-cffi` (recommended) vs `bcrypt`.
3. **Error Response Envelope:** Structured envelope (`{"success": false, "message": "...", "error_code": "...", "details": ...}`) vs standard FastAPI `{"detail": "..."}` (Flutter's `DioClient` supports both).
4. **Email Verification & Password Reset Flow:** Deep links (`daymark://` or `https://`) vs 6-digit email OTP codes, and local dev email handling (console logging vs local SMTP).
5. **Database Migration Tool:** Versioned plain `.sql` migration scripts vs `alembic`.
6. **API Version Prefix:** Confirm `/api/v1` as the standard prefix for feature routers.
