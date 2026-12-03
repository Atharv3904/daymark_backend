# SPEC.md — Dashboard Backend (Feature 4.2)

**Platform:** FastAPI + PostgreSQL  
**Status:** Planned  
**Priority:** Core

## 1. Overview

Provide aggregated Dashboard data through a single authenticated API.

Dashboard must reuse existing Task Management, Scheduling, Recurring Task, Productivity, and Streak business rules.

Dashboard is an aggregation feature, not an independent source of truth. It must not duplicate existing business logic.

## 2. API

**Endpoint:** `GET /api/v1/dashboard`

**Query Parameters:**

- `date` (optional): Selected Dashboard date; defaults to the user's current local date.
- `timezone` (optional): User timezone; defaults to the stored user timezone.

**Response responsibilities:**

- Dashboard metadata: selected date, current local date, timezone, and applicable week boundaries.
- Daily summary: total, completed, pending, overdue, and completion percentage.
- Daily progress: eligible tasks, completed tasks, and percentage.
- Weekly summary: eligible tasks, completed tasks, percentage, and daily productivity breakdown.
- Current streak: authoritative streak count/status.
- Upcoming tasks: ID, title, scheduled date/time, priority, and status.

Follow existing API response and schema conventions. Do not assume response formats before inspecting the existing project.

## 3. Business Rules

Reuse authoritative existing rules for:

- Task eligibility, completion, pending, and overdue status.
- Daily and weekly productivity calculations.
- Current streak calculations.
- Recurring tasks, rescheduling, and exclusions.
- Upcoming-task filtering and ordering.
- Date boundaries and timezone handling.

Additional requirements:

- Handle zero-task days safely.
- Do not independently calculate or redefine existing business rules.
- Resolve missing or ambiguous rules in their owning specifications before implementation.
- Never fabricate metrics when source data is unavailable.

## 4. Architecture

Follow the existing backend architecture:

**Router → Schemas → Service → Repository → PostgreSQL**

Responsibilities:

- **Router:** Authenticated Dashboard API endpoint.
- **Schemas:** Request validation and response models.
- **Service:** Aggregate data through existing feature contracts.
- **Repository:** Reuse existing database access patterns where applicable.
- **PostgreSQL:** Existing authoritative feature tables and relationships.

Reuse existing services, repositories, models, authentication, and API conventions.

Avoid unnecessary repositories, duplicate calculations, or parallel business logic.

## 5. Database & Security

- Reuse existing database tables and relationships.
- Do not introduce Dashboard-specific tables or schema changes without approval.
- Require authentication.
- Identify the user through existing authentication.
- Never trust a request-provided user ID.
- Enforce user data isolation.
- Use parameterized SQL.
- Avoid unnecessary queries and N+1 problems.
- Follow existing transaction and connection-pool conventions.

## 6. Integration & Refresh

Dashboard data must reflect relevant changes to:

- Task creation.
- Task updates.
- Task completion and reopening.
- Task deletion or archival.
- Task rescheduling and date changes.
- Recurring task changes.
- Relevant productivity history changes.
- Selected Dashboard date changes.

Reuse existing Task Management APIs and services for task operations.

Dashboard must not introduce independent task-creation, task-update, or task-management endpoints.

Do not introduce independent caching without approval.

## 7. Date & Error Handling

- Follow the user's stored timezone and authoritative date rules.
- Separate selected date from actual current date.
- Handle UTC/local boundaries correctly.
- Follow established recurring-task date handling.
- Follow standardized API errors and HTTP status codes.
- Do not expose internal errors.
- Do not return fabricated zero metrics when an underlying retrieval fails.
- Handle missing historical data according to the owning feature's rules.

## 8. Requirements

| ID         | Requirement                                   |
| ---------- | --------------------------------------------- |
| DASH-BE-01 | Authenticated Dashboard API                   |
| DASH-BE-02 | Daily summary and progress                    |
| DASH-BE-03 | Weekly summary and daily breakdown            |
| DASH-BE-04 | Authoritative streak                          |
| DASH-BE-05 | Upcoming tasks                                |
| DASH-BE-06 | Date/timezone support                         |
| DASH-BE-07 | User data isolation                           |
| DASH-BE-08 | Existing architecture and business-rule reuse |
| DASH-BE-09 | Accurate refresh and error handling           |
| DASH-BE-10 | Efficient queries and automated tests         |

## 9. Acceptance Criteria

- [ ] All metrics follow authoritative feature rules.
- [ ] Daily and weekly summaries are accurate.
- [ ] Current streak matches the Productivity/Streak feature.
- [ ] Recurring, rescheduled, and excluded tasks are handled correctly.
- [ ] Upcoming tasks follow authoritative filtering and ordering.
- [ ] Selected date and timezone are handled correctly.
- [ ] Authentication and user data isolation work.
- [ ] API responses and errors follow project conventions.
- [ ] Relevant task changes are reflected in Dashboard data.
- [ ] No duplicated business logic or unnecessary schema changes.
- [ ] No independent task-management endpoints are introduced.
- [ ] Unit, API, and integration tests pass.
- [ ] Static analysis passes.

## 10. Dependencies & Definition of Done

**Dependencies:**

- Authentication
- Task Management
- Scheduling
- Recurring Tasks
- Productivity Rules
- Streak
- Date/Time handling
- PostgreSQL

Complete when the API, schemas, integrations, metrics, security, error handling, tests, and architecture compliance are verified.

**Principle:** Dashboard aggregates authoritative data. Existing domain modules determine what that data means. Dashboard does not own task creation, task management, or productivity calculations.
