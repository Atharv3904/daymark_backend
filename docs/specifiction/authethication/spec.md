# DayMark Backend — Authentication Specification

> **Location Note:** Written to existing path `docs/specifiction/authethication/spec.md` without renaming existing folders.  
> **Status:** Draft Specification (Pending Decisions marked `DEC-*` require approval before implementation)

---

## 1. Feature Overview

### Purpose
Provide secure, server-authoritative user authentication, session management, email verification, and password recovery for DayMark via REST APIs backed by PostgreSQL.

### Scope
- User registration (`email` + `password` only) and profile initialization boundary.
- User login and credential verification.
- JWT access-token authentication and refresh-token lifecycle.
- Local and global logout / session revocation.
- Forgot password and reset password flows.
- Email verification and resend-verification flows.
- Current authenticated user session check (`/me`).

### Out of Scope
- OAuth / social logins, multi-factor authentication (MFA), or multi-user teams.
- Profile field management/editing (owned by Profile specification; Authentication triggers initialization only).
- Frontend UI rendering and local device storage implementation.

### Dependencies & Traceability
- **Backend Requirements:** `AUTH-001` through `AUTH-010`, `PROFILE-001`.
- **Frontend Spec:** `daymark_tracking/docs/specifications/authethications/spec.md` (`AUTH-FR-01`–`09`).
- **Frontend Integration:** `AuthRemoteDataSourceImpl`, `AuthRepositoryImpl`, `AuthSessionModel`, `DioClient`, `AuthInterceptor`, `TokenStorage`.

---

## 2. Authentication Flow Overview

```text
[Registration] POST /api/v1/auth/register
   ├── Valid & unique email ─▶ Hash password ─▶ Create user + init profile
   │     ├── If email verification required ─▶ Issue verification token ─▶ 201 (email_verified: false)
   │     └── If auto-verified (policy)     ─▶ Issue access + refresh     ─▶ 201 (email_verified: true)
   └── Duplicate email ─▶ 409 Conflict

[Verify Email] POST /api/v1/auth/verify-email
   └── Valid single-use token ─▶ Mark email_verified = true ─▶ 200 (optional tokens per policy)

[Login] POST /api/v1/auth/login
   ├── Invalid credentials ─▶ 401 Unauthorized
   ├── Unverified account (if blocked) ─▶ 403 Forbidden
   └── Valid verified ─▶ Issue JWT access + opaque/hashed refresh ─▶ 200 OK

[Protected Request] Authorization: Bearer <access_token>
   ├── Valid JWT ─▶ Extract user_id ─▶ Serve resource
   └── Expired/Invalid JWT ─▶ 401 Unauthorized ─▶ Client calls POST /api/v1/auth/refresh

[Refresh] POST /api/v1/auth/refresh
   ├── Valid active refresh token ─▶ Rotate (revoke old, issue new pair) ─▶ 200 OK
   └── Expired / Revoked / Reused ─▶ Revoke family ─▶ 401 Unauthorized

[Logout] POST /api/v1/auth/logout
   └── Revoke current refresh token (or all user tokens if global=true) ─▶ 200 OK

[Forgot / Reset Password]
   ├── POST /api/v1/auth/forgot-password ─▶ Always neutral 200 OK (rate-limited)
   └── POST /api/v1/auth/reset-password  ─▶ Validate single-use token + password ─▶ Update hash + revoke sessions ─▶ 200 OK
```

---

## 3. Registration

- **Required Fields:** `email` (string), `password` (string). No `name` field (`AUTH-FR-02`).
- **Email Normalization:** Trim leading/trailing whitespace and lowercase for canonical uniqueness comparison before validation and persistence.
- **Email Validation:** Reject empty/whitespace-only or syntactically invalid emails (`422`).
- **Password Requirements (Independently Enforced on Backend):**
  - Minimum length: **8 characters**.
  - Never trim, strip, or alter passwords (spaces are significant).
  - Backend must enforce this independently of Flutter validation and reject `< 8` characters with `422`.
  - Passwords must never be stored in plaintext; hash immediately before persistence.
  - Do not add complexity rules (uppercase/symbol mandates) without explicit approval.
- **Duplicate Email Behavior:** Reject with `409 Conflict` without exposing internal DB constraint names.
- **Account & Profile Initialization:** Create user record and initialize minimal profile record (`PROFILE-001`) atomically inside a PostgreSQL transaction (or idempotent recovery strategy if separated).
- **Email Verification Behavior:** Per `DEC-007`, new accounts start with `email_verified = false`, generate a verification token, and trigger verification delivery (`DEC-006`, `DEC-019`).
- **Failure Scenarios:** `422` invalid input/short password, `409` duplicate email, `429` rate limit, `500` unexpected persistence failure (rolled back cleanly).

---

## 4. Login

- **Request Fields:** `email` (string), `password` (string).
- **Validation:** Trim/lowercase email; preserve password; reject empty/malformed inputs (`422`); enforce minimum 8-character password check or reject safely (`401`/`422`).
- **Credential Verification:** Look up user by normalized email and verify password against stored hash using constant-time verification.
- **Invalid Credentials:** Return `401 Unauthorized` with a generic message (`"Invalid email or password"`). Never reveal whether the email exists.
- **Unverified Account Behavior:** If `email_verified == false` and `DEC-007` blocks unverified logins, return `403 Forbidden` with a clear verification-required error without issuing tokens.
- **Token Issuance:** On success, generate JWT access token + refresh token, store hashed refresh token in PostgreSQL, and return session payload.
- **Security:** Rate-limit repeated failed attempts (`DEC-010`).

---

## 5. JWT Authentication

- **Purpose:** Stateless, short-lived bearer authentication for protected DayMark endpoints.
- **Structure:** Standard signed JWT (`header.payload.signature`).
- **Signing Algorithm:** **Pending Decision (`DEC-001`)** — `HS256` (shared secret) vs `RS256`/`EdDSA`.
- **Required Claims:**
  - `sub`: Authenticated `user_id` (UUID/string).
  - `exp`: Expiration timestamp (UTC).
  - `iat`: Issued-at timestamp (UTC).
  - `type`: `"access"` (prevents refresh/other tokens from being used as access tokens).
  - `iss` / `aud`: Configured issuer/audience where enabled.
- **Validation on Protected Endpoints:**
  1. Extract `Authorization: Bearer <token>` header.
  2. Verify cryptographic signature using server secret/key.
  3. Verify `exp` (not expired), `type == "access"`, `sub` present, and `iss`/`aud` if configured.
  4. Never trust unverified/decoded payloads.
- **Identity Extraction:** Extract `user_id` strictly from validated `sub` claim; never trust client-supplied `user_id`.
- **Failure Behavior:** Missing, malformed, invalid-signature, wrong-type, or expired tokens must return `401 Unauthorized`.

---

## 6. Access Tokens

- **Issuance:** Issued on successful verified login (and optionally on verified registration/email verification/refresh).
- **Lifetime:** **Pending Decision (`DEC-002`)** (proposed: 15–30 minutes).
- **Usage:** Sent in `Authorization: Bearer <access_token>` header over HTTPS in non-local environments.
- **Renewal:** When expired (`401`), client exchanges its refresh token at `/api/v1/auth/refresh` for a new access token.
- **Failure Behavior:** Expired or invalid access tokens never grant access to protected routes.

---

## 7. Refresh Tokens

- **Issuance & Purpose:** Issued alongside access tokens to obtain new access tokens without re-entering credentials.
- **Storage Security:** Raw refresh token is returned to the client once; PostgreSQL stores **only a cryptographic hash** (e.g., SHA-256) with `user_id`, `family_id`, `expires_at`, `revoked_at`, and `replaced_by_id`.
- **Expiration:** **Pending Decision (`DEC-003`)** (proposed: 7–30 days).
- **Token Rotation & Reuse Detection (`DEC-004`):**
  - On `/refresh`, validate token hash exists, is not expired, and `revoked_at IS NULL`.
  - Atomically revoke the presented refresh token and issue a new refresh token + access token in the same family.
  - **Reuse detection:** If an already-revoked/rotated refresh token is presented, immediately revoke the entire token family for that session/user and return `401 Unauthorized`.
- **Concurrent Refresh:** Handle inside a database transaction (`SELECT ... FOR UPDATE`) so concurrent requests cannot mint duplicate valid tokens from one refresh token.
- **Invalid/Expired/Revoked Behavior:** Return `401 Unauthorized`; client clears local tokens and transitions to unauthenticated.

---

## 8. Logout

- **Authentication Requirement:** Protected endpoint (or accepts refresh token / authenticated bearer token).
- **Current-Session Logout (`global: false`):** Revokes the current session's refresh token (or matching family) in PostgreSQL.
- **Global Logout (`global: true`, `DEC-008`):** Revokes **all** active refresh tokens for the authenticated `user_id`.
- **Access Token Behavior After Logout:** Because JWTs are stateless, an existing access token remains valid until `exp` unless a token-blocklist/token-version check is approved; client must delete local access + refresh tokens immediately upon logout.
- **Revoked Token Reuse:** Any subsequent `/refresh` attempt using a revoked refresh token returns `401 Unauthorized`.
- **Response:** `200 OK` confirming logout.

---

## 9. Forgot Password

- **Request:** `email` (trimmed, lowercased, format-validated).
- **User Enumeration Protection:** Always return `200 OK` with a neutral confirmation message regardless of whether the email exists in PostgreSQL.
- **Token Generation (when account exists):** Generate cryptographically random token, store only its hash in PostgreSQL with `expires_at` and `used_at = NULL`, and invalidate prior unused reset tokens for that user.
- **Delivery:** Deliver link or OTP via configured email service (`DEC-006`, `DEC-019`).
- **Expiration & Single-Use:** Short-lived (e.g., 15–60 min, configurable) and single-use.
- **Rate Limiting:** Throttle excessive requests per IP/email (`429 Too Many Requests`, `DEC-010`).

---

## 10. Reset Password

- **Request Fields:** `token` (string), `new_password` (string).
- **Validation:**
  - Reject empty `token` (`422`).
  - Enforce **minimum 8-character password** on backend (`422` if `< 8`, never trimmed).
- **Token Validation:** Hash incoming `token`, verify record exists, is unexpired, and `used_at IS NULL`. Invalid/expired/used token returns `400` or `401` (`InvalidResetLinkFailure` on Flutter).
- **Password Update & Invalidation:** Inside a PostgreSQL transaction:
  1. Update `users.password_hash` with new adaptive hash.
  2. Mark reset token `used_at = NOW()`.
  3. Revoke active refresh tokens for the user (`DEC-009`).
- **Response:** `200 OK` (does not auto-login unless explicitly approved).

---

## 11. Email Verification

- **Initiation:** Triggered on registration (and optionally via `/resend-verification`).
- **Token Generation & Delivery:** Random single-use token (stored hashed) with expiration, delivered via `DEC-006` / `DEC-019`.
- **Validation:** Verify token hash exists, is unexpired, and `used_at IS NULL`.
- **Verification State:** Inside a transaction, set `users.email_verified = true`, `verified_at = NOW()`, and mark token used.
- **Verified Account Behavior:** If already verified, return `200 OK` idempotently (or safe message) without re-using invalid tokens.
- **Unverified Account Login Policy (`DEC-007`):** Block protected access and return `403 Forbidden` on login until verified.
- **Resend Verification:** Rate-limited (`429`); neutral response if email does not exist or is already verified.
- **Failure Scenarios:** Invalid, expired, or already-used verification token returns `400`/`401`.

---

## 12. Security Requirements

- **Password Hashing:** Adaptive algorithm (`argon2-cffi` or `bcrypt`, `DEC-005`). Never store or log plaintext passwords.
- **Token Security:** Store only hashes of refresh, reset, and verification tokens in PostgreSQL; use `secrets.token_urlsafe` for opaque tokens.
- **User Isolation & Authorization:** Derive `user_id` strictly from validated JWT `sub`; never accept client `user_id` for access decisions.
- **Brute-Force & Rate Limiting:** Enforce rate limits on `/login`, `/register`, `/forgot-password`, `/reset-password`, `/verify-email`, `/resend-verification` (`DEC-010`).
- **Logging Restrictions:** Never log passwords, JWTs, refresh tokens, reset/verification tokens, or `DATABASE_URL`.
- **Safe Errors:** Never expose stack traces, SQL errors, or whether an email exists during login/forgot-password.

---

## 13. Database Requirements (PostgreSQL)

*(Exact migration tool and column types finalized after `DEC-*` approval.)*

1. **`users`:**
   - `id` (UUID PK), `email` (CITEXT/VARCHAR unique not null), `password_hash` (TEXT not null), `email_verified` (BOOLEAN not null default false), `verified_at` (TIMESTAMPTZ nullable), `created_at`, `updated_at`.
2. **`profiles` (minimal initialization boundary):**
   - `id` (UUID PK), `user_id` (UUID unique FK → `users.id` ON DELETE CASCADE), `created_at`, `updated_at`. *(Additional fields governed by Profile spec.)*
3. **`refresh_tokens`:**
   - `id` (UUID PK), `user_id` (UUID FK → `users.id` ON DELETE CASCADE), `family_id` (UUID not null), `token_hash` (TEXT unique not null), `expires_at` (TIMESTAMPTZ not null), `revoked_at` (TIMESTAMPTZ nullable), `replaced_by_id` (UUID nullable), `created_at`.
   - Indexes on `user_id`, `family_id`, `token_hash`.
4. **`auth_action_tokens` (or separate `password_reset_tokens` / `email_verification_tokens`):**
   - `id` (UUID PK), `user_id` (UUID FK → `users.id` ON DELETE CASCADE), `token_type` (`email_verification` | `password_reset`), `token_hash` (TEXT unique not null), `expires_at` (TIMESTAMPTZ not null), `used_at` (TIMESTAMPTZ nullable), `created_at`.

---

## 14. API Contracts (`DEC-017`: `/api/v1/auth/*`)

*(Exact error envelope pending `DEC-011`; Flutter `DioClient` supports both `detail` and `{success, message, error_code, details}`.)*

### 14.1 Register — `POST /api/v1/auth/register`
- **Auth:** Public.
- **Request:** `{"email": "user@example.com", "password": "string (min 8)"}`
- **Response (`201 Created`):** `{"access_token": string|null, "refresh_token": string|null, "email_verified": false}`
- **Errors:** `409` duplicate email, `422` validation (`<8` char password / invalid email), `429` rate limit.

### 14.2 Login — `POST /api/v1/auth/login`
- **Auth:** Public.
- **Request:** `{"email": "user@example.com", "password": "string (min 8)"}`
- **Response (`200 OK`):** `{"access_token": "...", "refresh_token": "...", "token_type": "bearer", "email_verified": true}`
- **Errors:** `401` invalid credentials, `403` email not verified, `422` validation, `429` rate limit.

### 14.3 Refresh Token — `POST /api/v1/auth/refresh`
- **Auth:** Public (presents refresh token).
- **Request:** `{"refresh_token": "..."}`
- **Response (`200 OK`):** `{"access_token": "...", "refresh_token": "...", "token_type": "bearer", "email_verified": true}`
- **Errors:** `401` invalid/expired/revoked/reused refresh token, `422` validation.

### 14.4 Logout — `POST /api/v1/auth/logout`
- **Auth:** Bearer access token (plus optional `refresh_token` in body for single-session revocation).
- **Request:** `{"global": false, "refresh_token": "..."}` *(optional fields per `SignOutUseCase`)*
- **Response (`200 OK`):** `{"message": "Signed out successfully"}`
- **Errors:** `401` unauthorized.

### 14.5 Forgot Password — `POST /api/v1/auth/forgot-password`
- **Auth:** Public.
- **Request:** `{"email": "user@example.com"}`
- **Response (`200 OK`):** `{"message": "If an account exists for that email, password reset instructions have been sent."}`
- **Errors:** `422` invalid email, `429` rate limit.

### 14.6 Reset Password — `POST /api/v1/auth/reset-password`
- **Auth:** Public (presents reset token).
- **Request:** `{"token": "...", "new_password": "string (min 8)"}`
- **Response (`200 OK`):** `{"message": "Password updated successfully."}`
- **Errors:** `400`/`401` invalid/expired/used token, `422` password `< 8` chars, `429` rate limit.

### 14.7 Verify Email — `POST /api/v1/auth/verify-email`
- **Auth:** Public (presents verification token).
- **Request:** `{"token": "..."}`
- **Response (`200 OK`):** `{"access_token": string|null, "refresh_token": string|null, "email_verified": true}`
- **Errors:** `400`/`401` invalid/expired/used token, `422` validation.

### 14.8 Resend Verification — `POST /api/v1/auth/resend-verification`
- **Auth:** Public.
- **Request:** `{"email": "user@example.com"}`
- **Response (`200 OK`):** `{"message": "If your account requires verification, a new link has been sent."}`
- **Errors:** `422` invalid email, `429` rate limit.

### 14.9 Current User / Session Check — `GET /api/v1/auth/me`
- **Auth:** Required (`Authorization: Bearer <access_token>`).
- **Response (`200 OK`):** `{"user_id": "...", "email": "...", "email_verified": true}`
- **Errors:** `401` missing/expired/invalid token.

---

## 15. Error Handling

| Condition | HTTP Status | Flutter `DioClient` → `AppAuthException` Mapping |
|---|---|---|
| Invalid input / `<8` char password | `422` / `400` | `ValidationException` → `AppWeakPasswordException` / `AppUnknownAuthException` |
| Invalid credentials / expired or revoked token | `401` | `UnauthorizedException` → `AppInvalidCredentialsException` / `InvalidResetLinkFailure` |
| Unverified account login | `403` | `ForbiddenException` → `AppEmailNotVerifiedException` |
| Duplicate email on register | `409` | `ConflictException` → `AppUserAlreadyExistsException` |
| Rate limit exceeded | `429` | `RateLimitException` → `RateLimitFailure` |
| Unexpected server error | `500` | `ServerException` → `ServerFailure` |

Exact error JSON envelope (`{"detail": "..."}` vs `{success, message, error_code, details}`) is **Pending Decision (`DEC-011`)**.

---

## 16. Frontend Integration

- **Request Models:** `RegistrationRequestModel`, `LoginRequestModel`, `ForgotPasswordRequestModel`, `ResetPasswordRequestModel`, `VerifyEmailRequestModel` already match the JSON payloads in Section 14.
- **Session Model:** `AuthSessionModel` reads `access_token`, `refresh_token`, and `email_verified`.
- **Token Attachment & Refresh:** Once Section 14 endpoints and `DEC-001`–`DEC-004` are implemented, Flutter will enable `AuthInterceptor(attachToken: true)` and wire `/refresh` + `/me` in `AuthRepositoryImpl.checkSession()`.
- **Logout Cleanup:** Flutter calls `/logout` (when `global: true`) and clears `TokenStorage` via `SecureTokenStorageImpl.clearTokens()`.
- **Note on Existing Frontend Placeholder:** Flutter's `AuthRemoteDataSourceImpl` uses `/api/v1/auth/logout`, `/register`, `/login`, `/forgot-password`, `/reset-password`, `/verify-email`, which align with Section 14.

---

## 17. Acceptance Criteria

- [ ] Registration creates user + profile, hashes password, rejects `<8` char passwords (`422`), rejects duplicate emails (`409`).
- [ ] Login verifies password hash, rejects invalid credentials (`401`), blocks unverified login (`403` per `DEC-007`), issues access + refresh tokens (`200`).
- [ ] Protected endpoints (`/me`, `/logout`) reject missing, tampered, wrong-type, or expired JWTs (`401`).
- [ ] Refresh endpoint rotates refresh tokens atomically and revokes the token family if a rotated/revoked token is reused (`401`).
- [ ] Logout revokes refresh token(s) and subsequent refresh attempts fail (`401`).
- [ ] Forgot-password returns identical neutral `200` for existing and non-existing emails and enforces rate limits (`429`).
- [ ] Reset-password enforces 8-char minimum, rejects invalid/expired/used tokens, updates password hash, invalidates reset token, and revokes active refresh tokens.
- [ ] Email verification marks `email_verified = true`, enforces single-use token invalidation, and rejects invalid/expired tokens.
- [ ] Logs and responses never expose passwords, password hashes, JWT secrets, or raw refresh/reset/verification tokens.

---

## 18. Testing Requirements

1. **Validation Tests:**
   - Passwords of length 0, 1, 7, and 8+ characters (including spaces-only 8-char password `"        "`) on register and reset-password.
   - Invalid email formats and whitespace-trimmed emails.
2. **Auth Flow & API Integration Tests (`pytest` + `TestClient`):**
   - Register success, duplicate email `409`, profile row created.
   - Login success, wrong password `401`, unknown email `401`, unverified email `403`.
   - `/me` with valid JWT `200`, expired JWT `401`, tampered JWT `401`, refresh-token-as-access-token `401`.
   - `/refresh` rotation `200`, reuse of old refresh token revokes family and returns `401`.
   - `/logout` single-session and global revocation.
   - `/forgot-password` neutral response for both registered and unregistered emails + rate-limit `429`.
   - `/reset-password` success, `<8` char rejection `422`, token reuse rejection, post-reset old refresh token rejection.
   - `/verify-email` success, reuse rejection, expired/invalid token rejection.
3. **Security & Isolation Tests:**
   - Verify password hashes are non-plaintext and tokens stored in DB are hashed.

---

## 19. Pending Decisions

| Decision ID | Topic | Context | Available Options | Impact | Approval Required |
|---|---|---|---|---|---|
| `DEC-001` | JWT Signing Algorithm | Signing & verifying access tokens | `HS256` (simpler single-service) vs `RS256`/`EdDSA` | Key management & `core/security.py` | Yes |
| `DEC-002` | Access Token Lifetime | Stateless bearer expiry | 15 min vs 30 min | Security window vs refresh frequency | Yes |
| `DEC-003` | Refresh Token Lifetime | Persistent session duration | 7 days vs 30 days | Re-login frequency | Yes |
| `DEC-004` | Refresh Rotation & Reuse Detection | Prevent stolen refresh token abuse | Rotate + revoke family on reuse (recommended) vs static | `refresh_tokens` schema & `/refresh` logic | Yes |
| `DEC-005` | Password Hashing Algorithm | Adaptive password hashing | `argon2-cffi` (recommended) vs `bcrypt` | `requirements.txt` & `core/security.py` | Yes |
| `DEC-006` | Verification & Reset Delivery | How user receives token | Deep link (`daymark://` or `https://`) vs 6-digit email OTP | Email payload & Flutter UX | Yes |
| `DEC-007` | Unverified Account Login | Access before email verified | Block login with `403` (matches Flutter spec) vs allow | `/login` & `/register` response | Yes |
| `DEC-008` | Logout Scope | Single device vs all devices | Support both `global: false` and `global: true` (matches Flutter) | `/logout` implementation | Yes |
| `DEC-009` | Post-Reset Session Invalidation | Active sessions after password reset | Revoke all active refresh tokens (recommended) vs keep | `/reset-password` transaction | Yes |
| `DEC-010` | Rate-Limiting Policy | Brute-force & email-spam protection | In-memory dev / Redis prod thresholds | Middleware/dependency setup | Yes |
| `DEC-011` | API Error Envelope | JSON error format | `{"detail": "..."}` vs `{"success": false, "message": "...", "error_code": "...", "details": ...}` | Exception handlers & Flutter parser | Yes |
| `DEC-017` | API Version Prefix | Router mount prefix | `/api/v1` (matches Flutter placeholders) | All routes | Yes |
| `DEC-019` | Email Provider | Sending verification/reset emails | Console logger in dev + SMTP/Resend/SES in prod | `app/core/` email helper | Yes |
