# SPEC.md — Dashboard Backend (Feature 4.2)

**Platform:** FastAPI + PostgreSQL  
**Status:** Planned  
**Priority:** Core

## 1. Overview

Provide aggregated Dashboard data through a single authenticated API. Dashboard must reuse existing Task, Scheduling, Productivity, Recurring Task, and Streak business rules. No duplicated business logic.

## 2. API

**Endpoint:** `GET /api/v1/dashboard`

**Query Parameters:**

- `date` (optional): Selected Dashboard date; defaults to user's current local date.
- `timezone` (optional): User timezone; defaults to stored user timezone.

Return:

- Dashboard metadata: selected date, current local date, timezone, week boundaries.
- Daily summary: total, completed, pending, overdue, completion percentage.
- Daily progress: eligible tasks, completed tasks, percentage.
- Weekly summary: eligible, completed, percentage, daily productivity breakdown.
- Current streak: authoritative streak count/status.
- Upcoming tasks: ID, title, scheduled date/time, priority, status.

Follow existing API response and schema conventions.

## 3. Business Rules

Use authoritative existing rules for:

- Task eligibility, completion, pending, and overdue status.
- Daily/weekly productivity and streaks.
- Recurring tasks, rescheduling, and exclusions.
- Upcoming-task filtering and ordering.
- Date boundaries and timezone.

Handle zero-task days safely. Do not independently calculate or redefine these rules. Resolve missing or ambiguous rules in their owning specifications before implementation.

## 4. Architecture

Follow existing backend architecture:

**Router → Schema → Service → Repository → PostgreSQL**

Reuse existing services, repositories, models, authentication, and API conventions. Dashboard is an aggregation feature, not a separate source of truth.

## 5. Navigation Integration

- Refer to the existing `bottom_navbar.md` specification for Dashboard navigation and Bottom Navigation Bar requirements.
- Follow its defined navigation structure, destinations, routing behavior, state preservation, and navigation rules.
- Do not create a separate or conflicting navigation implementation.
- Integrate Dashboard with the existing navigation architecture.

## 6. Database & Security

- Reuse existing database tables and relationships.
- No Dashboard-specific tables or schema changes without approval.
- Require authentication.
- Identify the user through existing authentication.
- Never trust a request-provided user ID.
- Enforce user data isolation.
- Avoid unnecessary queries and N+1 problems.

## 7. Integration & Refresh

Quick Add must use the existing Task Creation API.

Dashboard data must reflect task creation, updates, completion, deletion, rescheduling, synchronization, and selected-date changes. Do not introduce independent task-management endpoints or caching without approval.

## 8. Date & Error Handling

- Follow user timezone and authoritative date rules.
- Separate selected date from actual current date.
- Handle UTC/local boundaries and recurring tasks correctly.
- Follow standardized API errors and HTTP status codes.
- Never expose internal errors or fabricate zero metrics when retrieval fails.

## 9. Requirements

| ID         | Requirement                                                |
| ---------- | ---------------------------------------------------------- |
| DASH-BE-01 | Authenticated Dashboard API                                |
| DASH-BE-02 | Daily summary and progress                                 |
| DASH-BE-03 | Weekly summary and daily breakdown                         |
| DASH-BE-04 | Authoritative streak                                       |
| DASH-BE-05 | Upcoming tasks                                             |
| DASH-BE-06 | Date/timezone support                                      |
| DASH-BE-07 | User data isolation                                        |
| DASH-BE-08 | Existing architecture and business-rule reuse              |
| DASH-BE-09 | Accurate refresh and error handling                        |
| DASH-BE-10 | Bottom navigation integration following `bottom_navbar.md` |
| DASH-BE-11 | Efficient queries and automated tests                      |

## 10. Acceptance Criteria

- All metrics are accurate and follow authoritative rules.
- Recurring, rescheduled, excluded, and timezone-boundary tasks are handled correctly.
- Upcoming tasks follow authoritative filtering and ordering.
- Authentication and data isolation work.
- API responses and errors follow project conventions.
- Navigation follows `bottom_navbar.md`.
- No duplicated business logic or unnecessary schema changes.
- Unit, API, and integration tests pass; static analysis passes.

## 11. Dependencies & Definition of Done

Dependencies: Authentication, Task Management, Scheduling, Recurring Tasks, Productivity Rules, Streak, Date/Time, PostgreSQL, and `bottom_navbar.md`.

Complete when the API, schemas, integrations, metrics, security, navigation, error handling, tests, and architecture compliance are verified.

**Principle:** Dashboard aggregates authoritative data; existing domain modules determine what that data means.
