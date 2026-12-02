# DayMark Backend — Authentication SPEC

**Backend:** FastAPI  
**Database:** PostgreSQL  
**Authentication:** JWT Access Token + Refresh Token  
**Architecture:** Router → Schemas → Service → Repository

## 1. Scope

Authentication owns:

- Registration and login.
- JWT authentication and refresh-token lifecycle.
- Session management and logout.
- Forgot password and password reset.
- Email verification and resend verification.
- Current authenticated user (`/me`).
- Profile initialization after registration.

Profile owns profile data and management.

## 2. Registration and Login

- Registration requires email and password only.
- Normalize emails by trimming and lowercasing.
- Minimum password length: 8 characters; never trim passwords.
- Hash passwords using Argon2id (recommended; original decision pending).
- Reject duplicate emails with `409`.
- Create user and initialize profile within a PostgreSQL transaction.
- Unverified accounts must be blocked from login (`403`), subject to the approved verification policy.
- Invalid credentials return generic `401` responses.

## 3. Token Authentication

- Use signed JWT access tokens.
- Required claims: `sub`, `exp`, `iat`, and `type=access`.
- Protected APIs use `Authorization: Bearer <access_token>`.
- Extract user identity only from validated JWT claims.
- Store only hashed refresh tokens in PostgreSQL.
- Implement refresh-token rotation and reuse detection.
- Revoke the token family when a rotated token is reused.
- Access-token lifetime and refresh-token lifetime require approval.

## 4. Session and Logout

- Support current-session logout and global logout.
- Current-session logout revokes the relevant refresh token.
- Global logout revokes all active refresh tokens for the user.
- Password reset revokes active refresh tokens.
- Flutter clears locally stored tokens after logout.
- Stateless access tokens remain valid until expiry unless additional revocation checking is implemented.

## 5. Password Reset and Email

- Forgot-password always returns neutral `200 OK`, regardless of account existence.
- Generate cryptographically secure reset tokens using `secrets`.
- Store only SHA-256 token hashes.
- Token expires after 30 minutes and is single-use.
- Invalidate previous unused reset tokens.
- Validate and consume tokens transactionally.
- Use PostgreSQL row locking to prevent concurrent reuse.
- Update password hash and revoke refresh tokens after successful reset.
- **Email provider: Resend.**
- Send a reset link, not a six-digit OTP.
- Never expose raw tokens or provider secrets in logs.

## 6. Email Verification

- Generate single-use verification tokens and store their hashes.
- Validate expiration and unused state.
- Mark the account verified after successful validation.
- Email verification delivery provider remains pending approval.

## 7. API Endpoints

| Method | Endpoint                           |
| ------ | ---------------------------------- |
| POST   | `/api/v1/auth/register`            |
| POST   | `/api/v1/auth/login`               |
| POST   | `/api/v1/auth/refresh`             |
| POST   | `/api/v1/auth/logout`              |
| POST   | `/api/v1/auth/forgot-password`     |
| POST   | `/api/v1/auth/reset-password`      |
| POST   | `/api/v1/auth/verify-email`        |
| POST   | `/api/v1/auth/resend-verification` |
| GET    | `/api/v1/auth/me`                  |

## 8. Database

Use PostgreSQL with versioned SQL migrations.

Required tables:

- `users`
- `profiles` (minimal initialization)
- `refresh_tokens`
- `auth_action_tokens` (or separate reset and verification token tables)

Use foreign keys, unique constraints, indexes, transactions, and parameterized SQL.

## 9. Security and Testing

- Enforce authentication and user isolation.
- Apply rate limiting to authentication and token endpoints.
- Never log passwords, tokens, secrets, or database credentials.
- Return safe, standardized errors.
- Test registration, login, token expiry, refresh rotation, reuse detection, logout, password reset, email verification, and unauthorized access using pytest and FastAPI TestClient.

## 10. Pending Decisions

Do not silently assume unresolved decisions:

- JWT signing algorithm.
- Access-token lifetime.
- Refresh-token lifetime.
- Refresh rotation policy.
- Password hashing algorithm.
- Email verification delivery.
- Unverified-account login policy.
- Logout scope and API error format.
- Rate-limiting thresholds.

Password-reset email delivery through Resend and the 30-minute reset-token behavior are approved directions.

**Implementation must follow the existing project architecture, relevant skills, and approved decisions.**
