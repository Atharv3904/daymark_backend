---
name: backend-authentication-security
description: Use when implementing, reviewing, debugging, or testing security aspects of DayMark backend authentication and session management.
---

# DayMark Authentication Security Skill

Follow `docs/specifiction/authethication/spec.md` and `backend-authentication`. Flag unresolved security decisions (`DEC-*`) instead of assuming.

## Security Rules

- **Secrets & Privacy:** Never log or expose passwords, password hashes, JWT secrets, raw tokens, or DB credentials in logs or responses. Load secrets only from environment config.
- **Passwords:** Enforce backend minimum length (8 characters, unaltered) and hash with the approved adaptive algorithm; never store plaintext.
- **JWT Verification:** Verify cryptographic signature, `exp`, `type == "access"`, and `sub` on every protected request; never trust unverified payloads.
- **Refresh & Session Security:** Store only hashes of refresh tokens; rotate on refresh, revoke token family on reuse detection, and invalidate sessions on logout/password reset per approved policy.
- **AuthN vs AuthZ:** Authentication proves identity (`user_id` from validated token); authorization enforces user ownership and isolation—never trust client-supplied `user_id`.
- **Action Tokens:** Generate cryptographically random, single-use, expiring reset/verification tokens stored hashed.
- **Abuse & Errors:** Enforce input validation, rate limiting, and neutral error messages (no account enumeration or SQL/stack leakage).
- **Database:** Use parameterized `psycopg` SQL only.

## Verification

Test tampered/expired/wrong-type JWTs, revoked/reused refresh tokens, unauthorized access (`401`/`403`), cross-user isolation, and `<8`-character password rejection.
