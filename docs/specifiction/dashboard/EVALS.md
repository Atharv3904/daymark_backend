# EVALS.md — Dashboard Backend (Feature 4.2)

**Feature:** Dashboard  
**Platform:** FastAPI + PostgreSQL  
**Status:** Planned

## 1. Purpose

Verify that Dashboard API returns accurate, secure, and consistent productivity data using existing authoritative business rules.

Tests must validate behavior defined in `SPEC.md` without duplicating business logic.

## 2. API Tests

| ID       | Test                    | Expected Result                          |
| -------- | ----------------------- | ---------------------------------------- |
| DASH-E01 | Authenticated request   | Dashboard response returned successfully |
| DASH-E02 | Unauthenticated request | Correct authentication error             |
| DASH-E03 | Default date            | User's current local date used           |
| DASH-E04 | Custom date             | Requested date used                      |
| DASH-E05 | Invalid date            | Validation error returned                |
| DASH-E06 | Invalid timezone        | Correct validation/error behavior        |

## 3. Daily Metrics

| ID       | Scenario                  | Expected Result                           |
| -------- | ------------------------- | ----------------------------------------- |
| DASH-E07 | No eligible tasks         | Valid zero-task response                  |
| DASH-E08 | All tasks completed       | 100% completion                           |
| DASH-E09 | Partially completed tasks | Accurate counts and percentage            |
| DASH-E10 | Pending tasks             | Correct pending count                     |
| DASH-E11 | Overdue tasks             | Correct overdue count                     |
| DASH-E12 | Excluded tasks            | Excluded according to authoritative rules |

## 4. Productivity & Scheduling

| ID       | Scenario          | Expected Result                     |
| -------- | ----------------- | ----------------------------------- |
| DASH-E13 | Recurring tasks   | Correct occurrence representation   |
| DASH-E14 | Rescheduled tasks | Correct date and metrics            |
| DASH-E15 | Date boundaries   | Correct local-day calculations      |
| DASH-E16 | Weekly boundaries | Correct week aggregation            |
| DASH-E17 | Weekly breakdown  | Accurate daily values               |
| DASH-E18 | Streak            | Matches authoritative streak system |
| DASH-E19 | Upcoming tasks    | Correct filtering and ordering      |

## 5. Security & Data Isolation

| ID       | Scenario                | Expected Result                   |
| -------- | ----------------------- | --------------------------------- |
| DASH-E20 | User requests Dashboard | Only their own data returned      |
| DASH-E21 | Multiple users          | No cross-user data leakage        |
| DASH-E22 | Invalid session         | Access denied                     |
| DASH-E23 | User ID manipulation    | Cannot access another user's data |

## 6. Integration & Consistency

| ID       | Scenario               | Expected Result                       |
| -------- | ---------------------- | ------------------------------------- |
| DASH-E24 | Task created           | Dashboard reflects new task           |
| DASH-E25 | Task completed         | Metrics update accurately             |
| DASH-E26 | Task deleted           | Metrics update accurately             |
| DASH-E27 | Task rescheduled       | Dashboard reflects new schedule       |
| DASH-E28 | Recurring task changes | Dashboard follows authoritative rules |

## 7. Error & Performance

| ID       | Scenario         | Expected Result                           |
| -------- | ---------------- | ----------------------------------------- |
| DASH-E29 | Database failure | Standardized error; no fabricated metrics |
| DASH-E30 | Service failure  | Appropriate error handling                |
| DASH-E31 | Dashboard query  | No unnecessary/N+1 queries                |
| DASH-E32 | Upcoming tasks   | Result remains bounded                    |

## 8. Architecture Validation

Verify:

- Router, Schema, Service, and Repository responsibilities are followed.
- Existing backend skills are used.
- Authoritative business logic is reused.
- No duplicate productivity or streak calculations exist.
- No unauthorized schema changes occur.
- Navigation requirements reference `bottom_navbar.md`.
- Authentication and data isolation are enforced.

## 9. Pass Criteria

- All applicable tests pass.
- Daily and weekly metrics are accurate.
- Streak and upcoming tasks match authoritative systems.
- Date/timezone handling is correct.
- Security tests pass.
- API errors follow project conventions.
- No duplicate business logic exists.
- Static analysis passes.

**Evaluation Principle:** Validate Dashboard outputs against authoritative domain behavior, not against independently implemented calculations.
