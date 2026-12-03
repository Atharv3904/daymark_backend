# EVALS.md — Dashboard Backend (Feature 4.2)

**Feature:** Dashboard  
**Platform:** FastAPI + PostgreSQL  
**Status:** Planned

## 1. Purpose

Verify that the Dashboard API returns accurate, secure, and consistent productivity data using existing authoritative business rules.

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
| DASH-E08 | All tasks completed       | Correct completion percentage             |
| DASH-E09 | Partially completed tasks | Accurate counts and percentage            |
| DASH-E10 | Pending tasks             | Correct pending count                     |
| DASH-E11 | Overdue tasks             | Correct overdue count                     |
| DASH-E12 | Excluded tasks            | Excluded according to authoritative rules |

## 4. Productivity & Scheduling

| ID       | Scenario          | Expected Result                                  |
| -------- | ----------------- | ------------------------------------------------ |
| DASH-E13 | Recurring tasks   | Correct occurrence representation                |
| DASH-E14 | Rescheduled tasks | Correct date and metrics                         |
| DASH-E15 | Date boundaries   | Correct local-day calculations                   |
| DASH-E16 | Weekly boundaries | Correct week aggregation                         |
| DASH-E17 | Weekly breakdown  | Accurate daily values                            |
| DASH-E18 | Streak            | Matches authoritative Productivity/Streak system |
| DASH-E19 | Upcoming tasks    | Correct filtering and ordering                   |

## 5. Security & Data Isolation

| ID       | Scenario                | Expected Result                   |
| -------- | ----------------------- | --------------------------------- |
| DASH-E20 | User requests Dashboard | Only their own data returned      |
| DASH-E21 | Multiple users          | No cross-user data leakage        |
| DASH-E22 | Invalid session         | Access denied                     |
| DASH-E23 | User ID manipulation    | Cannot access another user's data |

## 6. Integration & Consistency

| ID       | Scenario                | Expected Result                            |
| -------- | ----------------------- | ------------------------------------------ |
| DASH-E24 | Task created            | Dashboard reflects new task                |
| DASH-E25 | Task completed/reopened | Metrics update accurately                  |
| DASH-E26 | Task deleted/archived   | Metrics update according to approved rules |
| DASH-E27 | Task rescheduled        | Dashboard reflects new schedule            |
| DASH-E28 | Recurring task changes  | Dashboard follows authoritative rules      |
| DASH-E29 | Selected date changed   | Correct date-specific data returned        |

## 7. Error & Performance

| ID       | Scenario                | Expected Result                           |
| -------- | ----------------------- | ----------------------------------------- |
| DASH-E30 | Database failure        | Standardized error; no fabricated metrics |
| DASH-E31 | Service failure         | Appropriate error handling                |
| DASH-E32 | Dashboard query         | No unnecessary/N+1 queries                |
| DASH-E33 | Upcoming tasks          | Result remains bounded                    |
| DASH-E34 | Missing historical data | Handled according to authoritative rules  |

## 8. Architecture Validation

Verify:

- Router, Schemas, Service, and Repository responsibilities are followed.
- Existing backend architecture and conventions are reused.
- Authoritative Task, Productivity, Scheduling, and Streak logic is reused.
- No duplicate productivity or streak calculations exist.
- No independent task-management endpoints are introduced.
- No unauthorized database schema changes occur.
- Authentication and data isolation are enforced.
- Parameterized SQL is used.
- No unnecessary caching or abstractions are introduced.

## 9. Pass Criteria

- [ ] All applicable tests pass.
- [ ] Daily and weekly metrics are accurate.
- [ ] Streak and upcoming tasks match authoritative systems.
- [ ] Recurring and rescheduled tasks are handled correctly.
- [ ] Date/timezone handling is correct.
- [ ] Security and user-isolation tests pass.
- [ ] API errors follow project conventions.
- [ ] No duplicate business logic exists.
- [ ] Database query performance is acceptable.
- [ ] Static analysis passes.
- [ ] Actual test commands and results are documented.

**Final Status:** PASS / FAIL / BLOCKED

**Evidence:** Record test names, commands, results, and unresolved issues.

**Evaluation Principle:** Validate Dashboard outputs against authoritative domain behavior, not independently implemented calculations.
