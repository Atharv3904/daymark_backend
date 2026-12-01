# DayMark Backend — Authentication Implementation Plan

> **Status:** Planning Only — No code, database, or dependency changes have been made.  
> **Blocked Items:** Phases requiring unresolved decisions (`DEC-*`) are explicitly marked **BLOCKED**.

---

## 1. Objective and Scope

### Objective

Provide an incremental, dependency-ordered plan to implement the DayMark backend Authentication feature (`AUTH-001`–`AUTH-010`, `PROFILE-001`) using FastAPI and PostgreSQL, followed by integration with the existing Flutter client (`daymark_tracking/`).

### In Scope

- Backend core configuration, database dependency helpers, centralized error handling, and `requirements.txt` / `.env.example`.
- PostgreSQL authentication & minimal profile-init schema + migrations.
- Password hashing, JWT access tokens, refresh-token rotation/revocation, and `get_current_user` auth dependency.
- Endpoints: Register, Login, Refresh, Logout, Forgot Password, Reset Password, Verify Email, Resend Verification, and `/me`.
- Rate limiting, security controls, `pytest` test suite, and Flutter REST integration (Phase 13).

### Out of Scope

- Tasks, Categories, Recurrence, Calendar, Insights, Focus, and full Profile editing.
- OAuth, MFA, or team features.

---

## 2. Source Documents

- `agents/agents.md`
- `docs/architecture/backend_architecture.md`
- `docs/requirements/backend_requirements.md`
- `docs/specifiction/authethication/spec.md`
- `agents/skills/backend-authentication/SKILL.md`
- `agents/skills/backend-authentication-security/SKILL.md`
- `agents/skills/backend-api-development/SKILL.md`
- `agents/skills/backend-database/SKILL.md`
- `agents/skills/backend-testing/SKILL.md`
- Inspected code: `app/main.py`, `database.py`, `docker-compose.yml`, `.env`, `.gitignore`, and Flutter `daymark_tracking/lib/features/authethication/` + `lib/core/network/`.

---

## 3. Current Implementation Audit

### Existing Reusable Infrastructure

- `app/main.py`: FastAPI app with `lifespan` opening/closing `pool`, `GET /hii`, and `GET /db-check`.
- `database.py`: `psycopg_pool.ConnectionPool` (`min_size=1`, `max_size=5`, `open=False`) reading `DATABASE_URL` via `python-dotenv`.
- `docker-compose.yml`: `postgres:16` (`daymark-postgres`) on `127.0.0.1:5433:5432` (`daymark_db`, `daymark_user`).
- `.venv`: Python `3.15.2`, `fastapi 0.165.0`, `pydantic 2.14.4`, `uvicorn 0.54.0`, `psycopg 3.3.9`, `psycopg-pool 3.3.3`, `python-dotenv 1.2.4`.

### Missing Components

- `requirements.txt` and `.env.example`.
- `app/core/` (`config.py`, `database.py`, `security.py`, `exceptions.py`).
- `app/modules/authentication/` (`router.py`, `schemas.py`, `service.py`, `repository.py`).
- PostgreSQL tables (`users`, `profiles`, `refresh_tokens`, `auth_action_tokens`) and migrations.
- Required new packages (not yet installed):
  - Password hashing (`argon2-cffi` or `bcrypt` — **BLOCKED on `DEC-005`**).
  - JWT library (`PyJWT` — **BLOCKED on `DEC-001`**).
  - Email validation (`email-validator` for Pydantic `EmailStr`).
  - Testing (`pytest`, `httpx`).

---

## 4. Prerequisites and Pending Decisions (**BLOCKED**)

Implementation of the affected phases cannot finalize technical choices until these `DEC-*` items from `spec.md` §19 & `backend_architecture.md` §15 are approved:

| Blocker                         | Decisions                                                                              | Phases Blocked  |
| ------------------------------- | -------------------------------------------------------------------------------------- | --------------- |
| `DEC-001`, `DEC-002`            | JWT signing algorithm (`HS256` vs `RS256`) & access token lifetime                     | Phases 3, 5, 7  |
| `DEC-003`, `DEC-004`            | Refresh token lifetime, rotation & reuse-detection policy                              | Phases 2, 6, 8  |
| `DEC-005`                       | Password hashing library (`argon2-cffi` vs `bcrypt`)                                   | Phases 1, 3, 4  |
| `DEC-006`, `DEC-019`            | Verification/reset delivery (deep link vs 6-digit OTP) & email provider                | Phases 9, 10    |
| `DEC-007`, `DEC-008`, `DEC-009` | Unverified login block (`403`), logout scope (`global`), post-reset session revocation | Phases 5, 8, 10 |
| `DEC-010`                       | Auth rate-limiting thresholds & store                                                  | Phase 11        |
| `DEC-011`, `DEC-017`            | Error response envelope & `/api/v1` prefix confirmation                                | Phases 1, 4–10  |
| Migration Tool                  | Plain versioned `.sql` scripts vs `alembic`                                            | Phase 2         |

---

## 5. & 6. Implementation Phases in Dependency Order

### Phase 1: Backend Foundation & Configuration

- **Objective:** Establish `requirements.txt`, `.env.example`, `app/core/config.py`, `app/core/database.py` (wrapping `database.py` pool), `app/core/exceptions.py`, CORS, and `pytest` harness.
- **Tasks:** Pin existing + approved packages; create `Settings` loader; add `get_db_connection()` dependency; add centralized exception handlers (**BLOCKED on `DEC-011`** for exact error envelope); preserve `GET /db-check`.
- **Files:** `requirements.txt`, `.env.example`, `app/core/config.py`, `app/core/database.py`, `app/core/exceptions.py`, `app/main.py`, `tests/conftest.py`.
- **Acceptance:** App starts cleanly, `pytest` runs, `/db-check` passes when Postgres is running.
- **Checkpoint 1:** Review foundation & error format before DB schema.

### Phase 2: Database & Authentication Schema (**BLOCKED on Migration Tool & `DEC-004`**)

- **Objective:** Create `users`, minimal `profiles` (for `PROFILE-001`), `refresh_tokens`, and `auth_action_tokens` tables with indexes and foreign keys.
- **Tasks:** Write versioned migration; apply to PostgreSQL (`daymark_db` on port `5433`); verify constraints (`UNIQUE(email)`, `UNIQUE(token_hash)`, FK cascades).
- **Files:** `migrations/001_create_auth_tables.sql` (or Alembic revision).
- **Acceptance:** Tables and constraints exist in PostgreSQL; duplicate email/token inserts fail at DB level.

### Phase 3: Password Hashing & Security Utilities (**BLOCKED on `DEC-001`, `DEC-002`, `DEC-005`**)

- **Objective:** Implement password hashing/verification, JWT create/decode/validate, and cryptographic opaque token generation + SHA-256 hashing.
- **Tasks:** Add `hash_password`, `verify_password`, `create_access_token`, `decode_access_token`, `generate_opaque_token`, `hash_token`.
- **Files:** `app/core/security.py`, `tests/test_security.py`.
- **Acceptance:** Passwords hash non-deterministically and verify cleanly; tampered/expired/wrong-type JWTs raise auth errors.

### Phase 4: Registration (`POST /api/v1/auth/register`)

- **Objective:** Implement user registration + atomic minimal profile initialization (`AUTH-001`, `PROFILE-001`).
- **Tasks:**
  - `schemas.py`: `RegisterRequest` (trim/lowercase email, enforce **min 8-char password** without trimming), `AuthSessionResponse`.
  - `repository.py`: `create_user_and_profile()` inside `with connection.transaction():`.
  - `service.py`: check duplicate, hash password, create user + profile, issue verification token.
  - `router.py`: mount `POST /register` (`201 Created`).
- **Acceptance:** Valid signup creates `users` + `profiles` rows; `<8` char password returns `422`; duplicate email returns `409`.

### Phase 5: Login & Access Tokens (`POST /api/v1/auth/login`) (**BLOCKED on `DEC-007`**)

- **Objective:** Authenticate credentials, enforce verification policy, and issue JWT access + refresh tokens (`AUTH-002`–`004`).
- **Tasks:** `LoginRequest` schema; `get_user_by_email()` repository method; constant-time password verify; check `email_verified`; create refresh token record; return token pair.
- **Acceptance:** Valid verified user gets `200` + tokens; wrong password or unknown email returns identical `401`; unverified user returns `403` (if blocked).

### Phase 6: Refresh-Token Lifecycle (`POST /api/v1/auth/refresh`) (**BLOCKED on `DEC-003`, `DEC-004`**)

- **Objective:** Rotate refresh tokens atomically and detect reuse (`AUTH-005`).
- **Tasks:** `RefreshRequest` schema; transactional `SELECT ... FOR UPDATE` lookup by `token_hash`; revoke old + insert replacement in same `family_id`; if `revoked_at IS NOT NULL`, revoke entire `family_id` and return `401`.
- **Acceptance:** Valid refresh returns new pair; reusing an old refresh token revokes the family and returns `401`.
- **Checkpoint 2:** Review Register + Login + Refresh API & security tests.

### Phase 7: Authentication Dependency & `/me` (`GET /api/v1/auth/me`)

- **Objective:** Protect routes via `get_current_user` (`Depends`) extracting `user_id` strictly from validated JWT `sub`.
- **Tasks:** `OAuth2PasswordBearer` / `HTTPBearer` extraction, JWT validation (`type == "access"`), DB user lookup, `GET /api/v1/auth/me` endpoint.
- **Acceptance:** Valid JWT returns `200` user summary; missing/expired/tampered/refresh token returns `401`.

### Phase 8: Logout & Session Revocation (`POST /api/v1/auth/logout`) (**BLOCKED on `DEC-008`**)

- **Objective:** Revoke current refresh token (`global: false`) or all user refresh tokens (`global: true`) (`AUTH-006`).
- **Tasks:** `LogoutRequest` schema; repository methods `revoke_refresh_token()` and `revoke_all_user_tokens()`.
- **Acceptance:** Revoked refresh tokens fail on `/refresh` (`401`).

### Phase 9: Email Verification (`POST /verify-email`, `POST /resend-verification`) (**BLOCKED on `DEC-006`, `DEC-019`**)

- **Objective:** Validate single-use verification tokens, mark `email_verified = true`, and allow rate-limited resend (`AUTH-009`).
- **Tasks:** Transactional token check + `users.email_verified = true` + `used_at = NOW()`; neutral resend behavior.
- **Acceptance:** Valid token verifies user once; reuse or expired token fails (`400`/`401`).

### Phase 10: Forgot & Reset Password (`POST /forgot-password`, `POST /reset-password`) (**BLOCKED on `DEC-006`, `DEC-009`, `DEC-019`**)

- **Objective:** Neutral reset request + single-use token verification + **min 8-char** backend password reset + session revocation (`AUTH-007`, `AUTH-008`).
- **Tasks:** Neutral `200` on forgot-password; transactional password hash update + token `used_at` + revoke all user refresh tokens on reset.
- **Acceptance:** Existing/non-existing emails return identical `200` on forgot; `<8` char password rejected (`422`); old refresh tokens invalidated after reset.

### Phase 11: Security Controls & Rate Limiting (**BLOCKED on `DEC-010`**)

- **Objective:** Apply rate limiting to public auth routes and verify no secret/PII logging (`AUTH-010`).
- **Acceptance:** Excessive requests return `429`; logs contain zero passwords or raw tokens.

### Phase 12: Comprehensive Backend Testing

- **Objective:** Run full `pytest` suite covering unit, API (`TestClient`), DB constraints/transactions, `<8` char passwords, token lifecycle, and security isolation against an isolated test DB.
- **Checkpoint 3:** Full backend verification sign-off before touching Flutter.

### Phase 13: Flutter Integration & End-to-End Verification (Separate Scope)

- **Objective:** Connect `daymark_tracking/` to live FastAPI endpoints.
- **Tasks:** Update `AuthRemoteDataSourceImpl` confirmed paths, enable `AuthInterceptor(attachToken: true)` + 401 refresh hook, wire `AuthRepositoryImpl.checkSession()` to `/me`, update Flutter tests, run `flutter analyze` & `flutter test`, and verify end-to-end against local FastAPI + Postgres.

---

## 7. Files to Create or Modify

- **Backend Create:** `requirements.txt`, `.env.example`, `migrations/001_create_auth_tables.sql`, `app/core/{config.py,database.py,security.py,exceptions.py}`, `app/modules/authentication/{router.py,schemas.py,service.py,repository.py}`, `tests/{conftest.py,test_security.py,test_auth_api.py,test_auth_repository.py}`.
- **Backend Modify:** `app/main.py` (mount `/api/v1/auth` router, exception handlers, CORS), `.gitignore` (ensure `.venv_backup/` ignored if retained).
- **Flutter Modify (Phase 13 only):** `auth_remote_datasource_impl.dart`, `auth_repository_impl.dart`, `auth_interceptor.dart`, `get_injection.dart` (only after backend is verified).

---

## 8. Database Changes and Migrations

Tables in PostgreSQL 16 (`daymark_db`): `users`, `profiles` (minimal init), `refresh_tokens` (with `family_id`, `token_hash`, `revoked_at`), and `auth_action_tokens` (`email_verification` | `password_reset`). All queries use parameterized `psycopg` SQL and explicit transactions.

---

## 9. API Endpoints / Contracts

All under `/api/v1/auth` (`DEC-017`): `POST /register`, `POST /login`, `POST /refresh`, `POST /logout`, `POST /forgot-password`, `POST /reset-password`, `POST /verify-email`, `POST /resend-verification`, `GET /me` (exact schemas defined in `docs/specifiction/authethication/spec.md` §14).

---

## 10. Security Considerations per Phase

- Phases 1–3: Secrets only in `.env`, adaptive password hashing, signed JWTs with `type` claim, SHA-256 token hashing.
- Phases 4–6: Constant-time password checks, no email enumeration, `SELECT ... FOR UPDATE` refresh rotation + family revocation on reuse.
- Phases 7–11: Server-derived `user_id` only, single-use action tokens, post-reset session revocation, rate limiting (`429`), zero secret logging.

---

## 11. Testing Strategy per Phase

- Phase 3: Unit tests for hashing and JWT/opaque token utilities.
- Phases 4–10: `TestClient` API tests + DB constraint/transaction tests per endpoint (including `<8`-char password cases).
- Phase 11–12: Rate-limit (`429`) and full regression suite on isolated test DB.
- Phase 13: `flutter analyze`, `flutter test`, and live local integration smoke tests.

---

## 12. Flutter Integration Considerations

- Keep Clean Architecture unchanged; only `AuthRemoteDataSourceImpl`, `AuthRepositoryImpl`, `AuthInterceptor`, and `get_injection.dart` need wiring in Phase 13.
- Android emulator uses `http://10.0.2.2:8000` (`ApiConfig`); FastAPI must bind `0.0.0.0:8000` for emulator access.

---

## 13. Verification & Acceptance Criteria

Every requirement in `spec.md` §17 and `backend_requirements.md` §12 must pass automated `pytest` verification before Phase 13 begins.

---

## 14. Risks and Dependencies

- **Docker availability:** `docker` ; PostgreSQL container (`daymark-postgres` on port `5433`) must be running for DB migration & integration tests.
- **Python 3.15 compatibility:** `.venv` runs Python `3.15.2`; verify chosen hashing (`argon2-cffi`/`bcrypt`) and JWT (`PyJWT`) wheels install cleanly on 3.15.2 before coding.
- **Pending decisions (`DEC-*`):** Unresolved decisions block Phases 2–11 until approved.

---

## 15. Execution Sequence & Checkpoints

1. **Resolve `DEC-*` Pending Decisions** → **Approval Checkpoint**
2. **Phases 1–3 (Foundation, Schema, Security)** → **Checkpoint 1**
3. **Phases 4–6 (Register, Login, Refresh)** → **Checkpoint 2**
4. **Phases 7–12 (Auth Dependency, Logout, Verify, Reset, Rate Limit, Full Tests)** → **Checkpoint 3**
5. **Phase 13 (Flutter Integration & E2E Verification)** → **Final Sign-off**
