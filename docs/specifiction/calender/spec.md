# DayMark Backend — Calendar & Daily Tracking SPEC

**Backend:** FastAPI  
**Database:** PostgreSQL  
**Architecture:** Router → Schemas → Service → Repository

## 1. Purpose

Provide date-based task and productivity history for Calendar. Calendar owns date-based retrieval orchestration and calendar-specific aggregation, not task mutations or productivity calculations.

## 2. Required Files

```text
calendar/
├── router.py
├── schemas.py
├── service.py
└── repository.py
```

Follow existing backend module structure and naming conventions.

## 3. Functional Requirements

- Provide monthly, weekly, and daily Calendar data.
- Retrieve tasks associated with a selected date.
- Provide historical task information and authoritative day states.
- Support current-date and selected-date queries.
- Reflect task changes in Calendar responses.
- Support manual day-completion and undo operations.
- Handle empty history, unavailable data, and validation errors correctly.

## 4. API Responsibilities

Provide authenticated APIs:

- `GET /api/v1/calendar/month?year={year}&month={month}`
- `GET /api/v1/calendar/week?date={date}`
- `GET /api/v1/calendar/day?date={date}`
- `PUT /api/v1/calendar/days/{date}/manual-completion`
- `DELETE /api/v1/calendar/days/{date}/manual-completion`

Month and week responses contain daily summaries. Day response contains one daily summary and associated tasks.

Use a consistent daily-summary contract:

- `date`
- `status`
- `completion_percentage`
- `total_tasks`
- `completed_tasks`
- `manual_completion`
- `completion_source` (`manual`, `automatic`, or `none`)

Inspect existing API conventions and validate contracts before implementation.

## 5. Ownership Boundaries

- Calendar owns date-based queries, aggregation, and manual-completion orchestration.
- Task Management owns task records, CRUD, and task lifecycle.
- Productivity owns task-derived completion calculations, day-state rules, and missed-day eligibility.
- Authentication provides authenticated identity.
- Calendar must reuse Task and Productivity contracts rather than duplicate business logic.

## 6. Day-State Rules

Apply this precedence:

1. No Scheduled Tasks.
2. Completed (Manual).
3. Completed (Automatic): task completion ≥80%.
4. Missed: past local date with completion below 80%.
5. Pending: current/future date with 0% completion.
6. Partial: current/future date with completion above 0% and below 80%.

Productivity remains authoritative for task-derived calculations. No Scheduled Tasks takes precedence over manual completion.

## 7. Manual Day Completion — CAL-FR-09

Manual completion is included in the MVP.

- Allowed for past and current local dates.
- Not allowed for future dates.
- Rejected when no eligible scheduled tasks exist.
- Allowed even when all scheduled tasks for a past date are 100% completed.
- Manual completion overrides task-derived day status.
- Must not modify task records or task completion percentages.
- Repeated requests must not create duplicate records.
- Undo removes the manual completion record.
- After undo, return the applicable task-derived state.
- Backend validates eligibility using `profiles.timezone`.
- User identity must come from the authenticated session, never client-supplied owner IDs.

## 8. Persistence and Security

Use a separate `manual_day_completions` table containing:

- `id`
- `user_id`
- `local_date`
- `completed_at`
- `created_at`
- `updated_at`

Enforce unique `(user_id, local_date)` and authenticated-user ownership.

Use PostgreSQL constraints, appropriate indexes, parameterized queries, and versioned migrations. Follow existing database access patterns.

## 9. Date and Timezone Rules

- Exchange calendar dates using `YYYY-MM-DD`.
- Use `profiles.timezone` for local date interpretation.
- Week starts Monday and ends Sunday.
- Calculate month and week boundaries using local calendar dates.
- Do not use server timezone to determine past, current, or future dates.
- Convert task timestamps into the user's timezone for daily calculations.

## 10. Dependencies

- Authentication: identity and authorization.
- Task Management: task data and completion history.
- Productivity: authoritative day states and historical calculations.

## 11. Explicit Exclusions

- Task CRUD and completion logic.
- Productivity and streak calculations.
- Independent missed-day qualification.
- Recurring occurrence generation.
- Reminder and notification scheduling.
- Calendar UI and navigation implementation.

**Implementation Rule:** Inspect existing contracts, specifications, dependencies, and database patterns first. Report files actually read. Do not introduce duplicate business logic, unapproved tables, endpoints, or dependencies.
