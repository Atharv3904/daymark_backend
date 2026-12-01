# DayMark Backend Requirements

## 1. Purpose and Scope

### 1.1 Purpose
The DayMark backend serves as the authoritative server-side system for the DayMark personal productivity and task-management application. It exposes RESTful HTTP APIs to the Flutter client (`daymark_tracking/`) and persists application data in PostgreSQL.

### 1.2 Backend Responsibilities
- Enforce authentication, authorization, and user-level data ownership.
- Validate all incoming data at API and domain boundaries before persistence.
- Execute server-side business rules, lifecycle transitions, and authoritative productivity calculations.
- Manage persistent storage, referential integrity, and transactional consistency in PostgreSQL.
- Coordinate external integrations (transactional email delivery and push notifications).

### 1.3 In-Scope Functionality
Derived strictly from `all_requirement.md` and approved feature specifications:
- Authentication (Registration, Login, JWT Access & Refresh Tokens, Logout, Forgot/Reset Password, Email Verification).
- User Profile & Settings/Preferences.
- Tasks & Subtasks.
- Categories (built-in and custom).
- Recurrence rules & occurrences.
- Calendar & Daily Tracking data.
- Reminders & Notifications integration.
- Productivity & Insights analytics.
- Focus (Pomodoro) Sessions.

### 1.4 Out-of-Scope / Excluded
- Collaboration, teams, shared workspaces, or social features (`all_requirement.md` §1).
- Task file attachments (explicitly deferred in `tasks/spec.md`, `TASK-FR-15`).
- Direct client-to-database connections.
- Unapproved extra profile fields (such as phone, bio, gender, birthday, or address per `profile/spec.md` §6).

### 1.5 Relationship to Frontend Requirements
- Frontend requirements (`daymark_tracking/docs/requirements/all_requirement.md` and `daymark_tracking/docs/specifications/*/spec.md`) define user-facing workflows and client expectations.
- This document defines **what** the backend must provide to satisfy those expectations safely and authoritatively. Detailed endpoint schemas and SQL definitions belong in individual backend feature specifications.

---

## 2. System Boundaries

| Boundary | Backend Owns | Flutter Client Owns |
|---|---|---|
| **Authentication & Identity** | Credential verification, password hashing, token issuance/validation/rotation/revocation, email verification, reset token lifecycle. | UI forms, local UX validation, encrypted token storage (`FlutterSecureStorage`), attaching credentials to requests. |
| **Authorization & Ownership** | Deriving authenticated `user_id` from validated credentials; enforcing per-user ownership on every query/mutation. | Route guards for UX navigation only (never relied on for security). |
| **Validation** | Authoritative schema, format, enum, date/time, and business-rule validation. | Immediate UX feedback (frontend validation never replaces backend validation). |
| **Data & Calculations** | Persistent storage, transactions, task lifecycle enforcement, authoritative productivity/streak/analytics calculations. | Rendering backend responses, loading/empty/error states. |
| **Notifications** | Persisting reminder configs & user preferences; triggering server-side push notifications (FCM) where approved. | OS permission handling and local device notification scheduling. |

### External Services & Trust Boundaries
- **Email Delivery Service:** Untrusted external transport; backend generates and validates all verification/reset tokens and never sends plaintext passwords.
- **Firebase Cloud Messaging (FCM):** External push delivery channel; backend sends only approved notification payloads without leaking sensitive task or user secrets.

---

## 3. Functional Requirements

### 3.1 Authentication

#### Registration
- **AUTH-001 (P0):** Register a new user with `email` and `password` only (no name field).
  - *Validation:* Trim email whitespace; reject empty/malformed email; preserve password exactly (spaces significant, minimum 8 characters).
  - *Expected Behavior:* Reject duplicate email without leaking internal DB details; hash password before storage; initialize user profile (`AUTH-018`); handle email-verification state per policy.
  - *Acceptance Criteria:* Valid unique registration persists user + hashed password and returns documented response; duplicate email returns conflict error; weak/short password returns validation error.
  - *Traceability:* `authethications/spec.md` `AUTH-FR-01`, `AUTH-FR-02`, `AUTH-FR-03`, `AUTH-FR-09`.

#### Login
- **AUTH-002 (P0):** Authenticate an existing user with `email` and `password`.
  - *Validation:* Trim email; preserve password; reject empty/malformed inputs.
  - *Expected Behavior:* Verify password against stored hash; reject invalid credentials uniformly (do not reveal whether email or password was wrong); enforce email-verification policy if required (`DEC-007`); issue access and refresh tokens on success.
  - *Acceptance Criteria:* Valid verified credentials return tokens; wrong password or unknown email returns `401`; unverified email (if blocked) returns `403`.
  - *Traceability:* `authethications/spec.md` `AUTH-FR-01`, §5 Login.

#### JWT Authentication
- **AUTH-003 (P0):** Generate and validate signed JWT access tokens for authenticated API access.
  - *Expected Behavior:* Sign tokens server-side with an approved algorithm (`DEC-001`) and secret stored outside source code; include standard identity/lifecycle claims (`sub` user ID, `exp`, `iat`, `iss`/`aud` where configured).
  - *Security:* Every protected endpoint must verify signature, expiration, issuer/audience (if configured), and required claims; never trust unverified JWT payloads; transmit only over HTTPS in non-local environments.
  - *Acceptance Criteria:* Missing, malformed, tampered, or expired JWTs are rejected with `401` and never grant access to protected resources.
  - *Traceability:* `authethications/spec.md` §6, §9; `all_requirement.md` §8.

#### Access Tokens
- **AUTH-004 (P0):** Enforce short-lived access token semantics.
  - *Expected Behavior:* Access tokens grant stateless authorization for protected endpoints until `exp` (`DEC-002`); expired access tokens fail with `401` so the client can attempt refresh or re-authenticate.
  - *Acceptance Criteria:* Valid unexpired access token authenticates caller `user_id`; expired token is rejected with `401`.
  - *Traceability:* `authethications/spec.md` `AUTH-FR-08`, §7.

#### Refresh Tokens
- **AUTH-005 (P0):** Issue, validate, rotate, and revoke refresh tokens for session continuity.
  - *Expected Behavior:* Issue refresh token alongside access token on login (and verified signup); store a cryptographic hash of the refresh token in PostgreSQL (never plaintext) with expiration (`DEC-003`) and revocation status; support token renewal endpoint.
  - *Security:* Enforce refresh token rotation and reuse detection (`DEC-004`): if a revoked or already-rotated refresh token is presented, reject with `401` and revoke the token family/session.
  - *Acceptance Criteria:* Valid refresh token returns a fresh token pair; expired, revoked, or reused refresh token is rejected and clears/invalidates the session.
  - *Traceability:* `authethications/spec.md` `AUTH-FR-08`, §5 Login, §7.

#### Logout
- **AUTH-006 (P0):** Terminate user sessions on logout.
  - *Expected Behavior:* Support revoking the current session's refresh token (local sign-out) and, where approved (`DEC-008`), revoking all active refresh tokens for the user (global sign-out).
  - *Acceptance Criteria:* Revoked refresh token cannot be used to obtain new access tokens; subsequent refresh attempts return `401`.
  - *Traceability:* `authethications/spec.md` `AUTH-FR-08`, §7.

#### Forgot Password
- **AUTH-007 (P0):** Handle password reset requests without account enumeration.
  - *Validation:* Trim and validate email format.
  - *Expected Behavior:* Always return a neutral success response regardless of whether the email exists; if the account exists, generate a cryptographically random, time-limited, single-use reset token, store its hash in PostgreSQL, and trigger email delivery (`DEC-006`).
  - *Acceptance Criteria:* Existing and non-existing emails produce identical response shape and status; excessive requests trigger rate limiting (`429`).
  - *Traceability:* `authethications/spec.md` §5 Forgot Password, §9.

#### Reset Password
- **AUTH-008 (P0):** Complete password reset using a valid reset token.
  - *Validation:* Validate token presence and new password rules (minimum 8 chars, exact preservation).
  - *Expected Behavior:* Verify token hash, expiry, and unused status; update password hash atomically; mark reset token as used/invalidated; revoke active refresh tokens (`DEC-009`).
  - *Acceptance Criteria:* Valid token updates password and cannot be reused; expired, invalid, or used token is rejected safely.
  - *Traceability:* `authethications/spec.md` `AUTH-FR-07`, §5 Password Reset.

#### Email Verification
- **AUTH-009 (P0):** Verify user email ownership via single-use verification tokens.
  - *Expected Behavior:* Generate time-limited, single-use verification token (stored hashed), deliver via email, validate on callback, mark account verified, and support re-sending verification safely with rate limiting.
  - *Acceptance Criteria:* Valid token marks user verified and cannot be reused; invalid/expired token is rejected without verifying the account.
  - *Traceability:* `authethications/spec.md` `AUTH-FR-01`, `AUTH-FR-07`, §5.

#### Authentication Security
- **AUTH-010 (P0):** Enforce credential and endpoint security controls across all auth flows.
  - *Expected Behavior:* Hash passwords with an adaptive algorithm (`DEC-005`); never store or log plaintext passwords, tokens, or secrets; apply rate limiting (`DEC-010`) to register, login, forgot-password, reset-password, and verify-email endpoints.
  - *Acceptance Criteria:* Logs and API responses never contain passwords or raw tokens; brute-force attempts are throttled with `429`.
  - *Traceability:* `authethications/spec.md` §9; `all_requirement.md` §8.

---

### 3.2 User Profile

- **PROFILE-001 (P0):** Initialize a profile record linked to the newly registered `user_id` in an idempotent/duplicate-safe manner (`authethications/spec.md` `AUTH-FR-09`, `profile/spec.md` `PROF-FR-01`, `PROF-FR-02`).
- **PROFILE-002 (P1):** Retrieve the authenticated user's profile (`PROF-FR-03`, owner-only).
- **PROFILE-003 (P1):** Update approved profile fields and time-zone/settings fields (`PROF-FR-05`, `PROF-FR-06`, `PROF-FR-07`, `PROF-FR-09`). *Exact field list is **Pending Decision** (`DEC-016`) — do not invent phone, bio, gender, birthday, or address.*

---

### 3.3 Tasks

- **TASK-001 (P1):** Create a task owned by the authenticated user with required `title`, optional `description`, `start_date`, `due_date`, optional `start_time`, optional `end_time`, `priority` (`Low`, `Medium`, `High`, `Urgent`), `category`, `status` (`Pending`, `In Progress`, `Completed`, `Cancelled`), and persistence timestamps (`tasks/spec.md` `TASK-FR-01`–`05`, §3).
- **TASK-002 (P1):** Retrieve a single task by ID and list tasks with filtering, sorting, grouping, date-range queries, and pagination, strictly scoped to `user_id` (`TASK-FR-09`, `TASK-FR-13`, `TASK-FR-14`).
- **TASK-003 (P1):** Update task fields and status transitions while enforcing validation, lifecycle rules, `completed_at` maintenance, and stale/concurrent update protection (`TASK-FR-08`, `TASK-FR-10`, `TASK-FR-12`, §5).
- **TASK-004 (P1):** Delete and/or archive tasks per approved deletion policy (`TASK-FR-11`, `DEC-012`), excluding deleted/archived tasks from active queries.
- **TASK-005 (P2):** Create, update, complete, and delete optional subtasks linked to a parent task while verifying parent-task ownership (`TASK-FR-06`, `all_requirement.md` §5).

---

### 3.4 Categories

- **CATEGORY-001 (P1):** Provide built-in default categories (`Work`, `Study`, `Personal`, `Health`, `Fitness`, `Shopping`, `Finance`, `Other`) protected from unauthorized user modification/deletion (`tasks/spec.md` §8.1, §8.3).
- **CATEGORY-002 (P1):** Create, list, update, and delete user-owned custom categories (`TASK-FR-16`, §8.2).
- **CATEGORY-003 (P1):** Enforce category ownership, duplicate-name rules, and deletion policy for categories referenced by tasks (`tasks/spec.md` §8.3, `DEC-013`).

---

### 3.5 Recurrence

- **RECURRENCE-001 (P3):** Create, retrieve, update, and deactivate recurrence rules (daily, weekly, monthly, custom, selected weekdays) modeled separately from generated task occurrences (`all_requirement.md` §4.7).
- **RECURRENCE-002 (P3):** Generate task occurrences without duplicates, preserve historical completion records, and handle end conditions, missed occurrences, and future edits per approved rules (`DEC-015`).

---

### 3.6 Calendar and Productivity

- **PRODUCTIVITY-001 (P2):** Serve date-range task and daily productivity summaries for monthly, weekly, and daily calendar views (`calender/spec.md` `CAL-FR-01`–`06`).
- **PRODUCTIVITY-002 (P2):** Compute and return authoritative day states (`Completed`, `Partial`, `Pending`, `Missed`, `No Scheduled Tasks`) using approved productivity and timezone rules (`CAL-FR-08`, `CAL-FR-10`, `DEC-014`).
- **PRODUCTIVITY-003 (P2):** Support manual day-completion marking where approved without mutating individual task statuses (`CAL-FR-09`, §8).

---

### 3.7 Reminders and Notifications

- **REMINDER-001 (P2):** Create, update, retrieve, and cancel task-associated reminder configurations with ownership validation (`tasks/spec.md` §3, `all_requirement.md` §4.8).
- **REMINDER-002 (P3):** Trigger push notifications via FCM for approved server-driven reminder events, handling delivery failures safely without crashing task/profile operations (`all_requirement.md` §2, §4.8).

---

### 3.8 Analytics and Insights

- **ANALYTICS-001 (P2):** Calculate and serve authoritative daily completion percentage, weekly/monthly productivity scores, current streak, longest streak, and total productive days (`insight/spec.md` `INS-FR-01`–`06`).
- **ANALYTICS-002 (P2):** Serve historical calendar heatmap data and category/priority completion distributions for requested date ranges (`INS-FR-07`, `INS-FR-09`, `all_requirement.md` §4.9).
- **ANALYTICS-003 (P2):** Recalculate affected productivity metrics when historical task data changes (`INS-FR-08`, §6.8).

---

### 3.9 Focus Sessions

- **FOCUS-001 (P3):** Create, update (complete/interrupt), and persist Pomodoro/focus session records with configurable durations (default concept: 25m focus, 5m short break, 15m long break) and optional task association (`all_requirement.md` §4.10).
- **FOCUS-002 (P3):** Retrieve focus-session history and focus-time statistics scoped to the authenticated user (`all_requirement.md` §4.10).

---

### 3.10 Settings and User Preferences

- **SETTINGS-001 (P1):** Retrieve and update user-level notification and reminder preferences (including global notifications toggle and daily planning reminder settings) (`profile/spec.md` `PROF-FR-11`–`14`).
- **SETTINGS-002 (P1):** Persist default and user-updated preferences scoped to the authenticated `user_id` (`all_requirement.md` §5).

---

## 4. Requirement Identification and Traceability

| Backend ID | Feature | Priority | Frontend Spec / Requirement Source |
|---|---|---|---|
| `AUTH-001`–`AUTH-010` | Authentication | P0 | `authethications/spec.md` (`AUTH-FR-01`–`09`, §4–§9) |
| `PROFILE-001` | Profile Init | P0 | `authethications/spec.md` `AUTH-FR-09`; `profile/spec.md` `PROF-FR-01`–`02` |
| `PROFILE-002`–`003` | User Profile | P1 | `profile/spec.md` `PROF-FR-03`–`10` |
| `TASK-001`–`004` | Tasks | P1 | `tasks/spec.md` `TASK-FR-01`–`14` |
| `TASK-005` | Subtasks | P2 | `tasks/spec.md` `TASK-FR-06`; `all_requirement.md` §4.3 |
| `CATEGORY-001`–`003` | Categories | P1 | `tasks/spec.md` `TASK-FR-04`, `TASK-FR-16`, §8 |
| `RECURRENCE-001`–`002` | Recurrence | P3 | `all_requirement.md` §4.7; `tasks/spec.md` `TASK-FR-06` |
| `PRODUCTIVITY-001`–`003` | Calendar & Day States | P2 | `calender/spec.md` `CAL-FR-01`–`12` |
| `REMINDER-001`–`002` | Reminders & Push | P2 / P3 | `all_requirement.md` §4.8; `tasks/spec.md` §3 |
| `ANALYTICS-001`–`003` | Analytics & Insights | P2 | `insight/spec.md` `INS-FR-01`–`10`; `dashboard/spec.md` `DASH-FR-02`–`05` |
| `FOCUS-001`–`002` | Focus Sessions | P3 | `all_requirement.md` §4.10 |
| `SETTINGS-001`–`002` | Settings & Preferences | P1 | `profile/spec.md` `PROF-FR-11`–`15` |

---

## 5. Non-Functional Requirements

- **Security:** Enforce JWT signature/claim validation on protected endpoints; hash passwords with an adaptive algorithm; rotate/revoke refresh tokens; enforce user ownership on every query; parameterize all SQL; manage secrets via environment variables; rate-limit public auth routes.
- **Performance:** Use connection pooling; index frequent lookup columns (`user_id`, `due_date`, `status`, token hashes); paginate list endpoints; avoid N+1 queries and redundant recalculations. *(No arbitrary numeric latency SLAs without approval.)*
- **Reliability:** Handle external email/FCM failures gracefully; use idempotent recovery for non-atomic multi-step workflows (e.g., registration + profile initialization).
- **Data Integrity:** Enforce foreign keys, `NOT NULL`, `UNIQUE`, and `CHECK` constraints in PostgreSQL; wrap multi-table mutations in database transactions.
- **Privacy:** Strictly isolate user data; delete/anonymize data per approved retention policy; never log passwords, tokens, OTPs, or sensitive user payloads.
- **Maintainability & Scalability:** Keep feature modules decoupled, contracts consistent, and queries modular so features can scale incrementally without premature complexity.
- **Validation & Error Handling:** Validate all inputs server-side; return deterministic HTTP status codes and safe error responses without leaking stack traces, SQL errors, or internal schema details.

---

## 6. Data and Business Rules

### Confirmed Rules
- **User Isolation:** Every user-owned entity belongs to a single authenticated `user_id`; cross-user access is forbidden.
- **Child Ownership:** Subtasks, task reminders, and focus-session task links must verify ownership of the parent task.
- **Credential Input Rules:** Email is trimmed; passwords are never trimmed or normalized and must be at least 8 characters (`authethications/spec.md` §4).
- **No Account Enumeration:** Forgot-password responses must not reveal whether an email is registered.
- **Single Source of Truth for Metrics:** Productivity, streak, and day-state calculations must have one authoritative backend implementation shared by Dashboard, Calendar, and Insights.

### Rules Pending Decision
- **Task Status Transitions & Timestamps:** Allowed state machine between `Pending`, `In Progress`, `Completed`, `Cancelled`, editability of completed/cancelled tasks, and `completed_at` clearing on reopen (`DEC-012`).
- **Task Date/Time Rules:** Whether `start_date`/`due_date` are optional or required, and valid `start_time`/`end_time` combinations (`DEC-012`).
- **Deletion Policy:** Hard delete vs soft-delete/archive for tasks; category deletion behavior when tasks reference it (`DEC-012`, `DEC-013`).
- **Productivity & Timezone Rules:** Productive-day criteria, empty/cancelled/reopened day treatment, manual completion reversibility, and timezone/DST day-boundary handling (`DEC-014`).
- **Recurrence & Focus Rules:** Occurrence generation timing, future-edit propagation, and focus-session interruption/completion persistence (`DEC-015`).

---

## 7. API Requirements

- **REST & JSON:** Expose RESTful HTTP endpoints accepting and returning `application/json`.
- **Versioning & Naming:** Prefix feature endpoints consistently (`/api/v1/...`, `DEC-017`) using plural noun resources (`/tasks`, `/categories`) and explicit auth actions (`/auth/login`, `/auth/register`, etc.).
- **Authentication:** Protect all non-public endpoints with bearer token validation (`Authorization: Bearer <token>`).
- **Validation & Status Codes:** Return `422` for Pydantic validation errors and consistent `200`/`201`/`204`/`400`/`401`/`403`/`404`/`409`/`429`/`500` status codes compatible with Flutter's `DioClient.mapDioException()`.
- **Error Envelope:** Consistent error structure (`DEC-011`).
- **Pagination, Filtering & Sorting:** Support query-based filtering, sorting, and pagination (`DEC-018`) on collection endpoints (tasks, focus sessions, history).
- **Documentation:** Expose OpenAPI schema automatically via FastAPI for contract verification.

---

## 8. External Integrations

1. **Email Delivery Service (Confirmed Need — Provider `DEC-019`):**
   - *Purpose:* Deliver verification and password-reset tokens/links.
   - *Data Exchanged:* Recipient email, verification/reset link or OTP code (never passwords).
   - *Failure Behavior:* Log diagnostic failure safely without exposing tokens; allow safe retry without corrupting account state.
2. **Firebase Cloud Messaging / FCM (Confirmed Need for P3 Push — `DEC-020`):**
   - *Purpose:* Deliver push reminders when enabled by user preferences.
   - *Data Exchanged:* Device push token + safe notification metadata.
   - *Failure Behavior:* Handle invalid/stale device tokens gracefully without failing task/reminder persistence.

---

## 9. Priorities

- **P0 (Essential Foundation):** `AUTH-001`–`AUTH-010`, `PROFILE-001` (Account + Profile init, JWT/refresh security).
- **P1 (Core Functionality):** `TASK-001`–`004`, `CATEGORY-001`–`003`, `PROFILE-002`–`003`, `SETTINGS-001`–`002`.
- **P2 (Important Functionality):** `TASK-005` (Subtasks), `PRODUCTIVITY-001`–`003`, `ANALYTICS-001`–`003`, `REMINDER-001`.
- **P3 (Advanced Functionality):** `RECURRENCE-001`–`002`, `FOCUS-001`–`002`, `REMINDER-002` (FCM Push).

---

## 10. Dependencies and Relationships

```text
Authentication (AUTH-001..010)
  ├──▶ User Profile (PROFILE-001..003) & Settings (SETTINGS-001..002)
  └──▶ Categories (CATEGORY-001..003)
         └──▶ Tasks (TASK-001..004)
                ├──▶ Subtasks (TASK-005)
                ├──▶ Recurrence (RECURRENCE-001..002)
                ├──▶ Reminders (REMINDER-001..002)
                ├──▶ Focus Sessions (FOCUS-001..002)
                └──▶ Calendar & Productivity (PRODUCTIVITY-001..003) ──▶ Analytics & Insights (ANALYTICS-001..003)
```

---

## 11. Pending Decisions

| ID | Topic | Context & Options | Impact | Approval Needed |
|---|---|---|---|---|
| `DEC-001` | JWT Signing Algorithm | Symmetric (`HS256`) vs asymmetric (`RS256`/`EdDSA`). | Token verification & key rotation. | Approve algorithm. |
| `DEC-002` | Access Token Lifetime | Short-lived (e.g., 15–30 minutes). | Security vs refresh frequency. | Approve duration. |
| `DEC-003` | Refresh Token Lifetime | Longer-lived (e.g., 7–30 days). | Session persistence window. | Approve duration. |
| `DEC-004` | Refresh Rotation & Reuse Detection | Rotate on every refresh + revoke family on reuse vs static until expiry. | High security against stolen tokens. | Approve rotation policy. |
| `DEC-005` | Password Hashing Algorithm | `argon2-cffi` (recommended) vs `bcrypt`. | Auth security & dependencies. | Approve hashing library. |
| `DEC-006` | Verification & Reset Mechanism | Deep links (`daymark://` / `https://`) vs 6-digit email OTP codes. | Flutter callback routes vs in-app code entry. | Approve flow. |
| `DEC-007` | Unverified Login Policy | Block login (`403`) until email verified vs allow limited access. | `authethications/spec.md` §3 blocks Home until verified. | Confirm strict block. |
| `DEC-008` | Logout Scope | Current session only vs optional `global: true` revoke-all. | Matches Flutter `SignOutUseCase(global: ...)`. | Approve both modes. |
| `DEC-009` | Post-Reset Session Policy | Revoke all active refresh tokens on password reset vs keep current. | Prevents attacker session persistence. | Approve revocation on reset. |
| `DEC-010` | Auth Rate-Limiting Policy | Per-IP / per-email thresholds on login, register, forgot-password, verify. | Brute-force & email-spam protection. | Approve limits & store. |
| `DEC-011` | API Error Response Envelope | `{"detail": "..."}` vs `{"success": false, "message": "...", "error_code": "...", "details": ...}`. | Consistency across FastAPI & Flutter `DioClient`. | Approve format. |
| `DEC-012` | Task Lifecycle & Deletion Policy | Status transition matrix, completed-task editability, hard delete vs archive. | Task endpoints & DB schema. | Approve rules. |
| `DEC-013` | Category Duplicate & Deletion Policy | Case-insensitive uniqueness, matching built-ins, cascade/nullify/block on delete. | Category integrity. | Approve rules. |
| `DEC-014` | Productivity & Timezone Rules | Productive-day formula, empty/cancelled/reopened day rules, user timezone vs UTC. | Calendar & Insights accuracy. | Approve formula & TZ. |
| `DEC-015` | Recurrence & Focus Edge Cases | Occurrence generation window, future edits, interrupted focus sessions. | Recurrence & Focus schemas. | Approve rules. |
| `DEC-016` | Profile Fields | Confirm exact editable profile fields beyond `email`/`user_id`. | Profile schema & migrations. | Approve field list. |
| `DEC-017` | API Version Prefix | `/api/v1` (matches Flutter placeholders). | All router paths. | Confirm `/api/v1`. |
| `DEC-018` | Pagination Format | Cursor-based vs limit/offset (`limit`, `offset`, `total`). | List endpoints & Flutter DTOs. | Approve format. |
| `DEC-019` | Email Provider | Console/log in local dev + SMTP/Resend/SES in prod. | Auth verification & reset testing. | Approve dev & prod provider. |
| `DEC-020` | Notification Delivery Strategy | Local-only reminders initially vs backend FCM push triggers. | Reminders & Firebase Admin setup. | Approve scope. |

---

## 12. Acceptance and Verification

Every implemented backend requirement must be verified through automated `pytest` suites before delivery:
- **Authentication Security Tests:** Password hashing verification, invalid/expired/tampered JWT rejection (`401`), refresh token rotation & reuse revocation, single-use reset/verification tokens, and neutral forgot-password responses.
- **Authorization & User Isolation Tests:** Attempting to read, update, or delete another user's profile, task, subtask, category, reminder, or focus session must fail (`403`/`404`).
- **Validation Tests:** Invalid emails, <8-char passwords, whitespace-only titles, invalid enums, and malformed payloads must return `422`.
- **Business-Rule & Data Integrity Tests:** Status transitions, foreign-key constraints, transaction rollbacks on partial failure, and authoritative productivity recalculations.
- **Failure Scenario Tests:** Simulated email/external service failures and DB pool timeouts return safe error responses without leaking internal details.
