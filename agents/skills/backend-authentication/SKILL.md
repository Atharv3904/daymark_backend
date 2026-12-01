---
name: backend-authentication
description: Use when developing, modifying, reviewing, debugging, or testing DayMark backend authentication, including registration, login, JWT, refresh tokens, logout, email verification, and password reset.
---

# DayMark Backend Authentication Skill

Follow `docs/specifiction/authethication/spec.md` as the source of truth for contracts, token rules, and pending decisions; report conflicts instead of assuming.

## Workflow & Architecture

1. Follow **Inspect → Audit → Plan → Approval → Implement → Test → Report**.
2. Respect **Router → Schema → Service → Repository → Database**; keep responsibilities separated without duplicate logic or unnecessary abstractions.
3. Do not modify unrelated files or implement unapproved behavior.

## Security & Data Rules

- **Passwords:** Enforce backend validation (minimum 8 characters, never trimmed/altered); hash with approved algorithm; never store plaintext passwords.
- **Tokens & Auth:** Follow approved JWT validation, access/refresh lifecycle, rotation, reuse detection, revocation, and rate-limiting policies.
- **Identity & Authorization:** Derive user identity strictly from validated credentials—never trust client-supplied user IDs.
- **Database:** Use parameterized `psycopg` SQL and explicit transactions for multi-step writes.
- **Privacy:** Never log or expose passwords, hashes, JWT secrets, or raw tokens.

## Verification

Test success, failure, `<8`-character password validation, token lifecycle (expiry, rotation, reuse, revocation), security, and user isolation.
