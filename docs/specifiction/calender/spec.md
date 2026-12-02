# DayMark Backend — Calendar & Daily Tracking SPEC

**Backend:** FastAPI  
**Database:** PostgreSQL  
**Architecture:** Router → Schemas → Service → Repository

## 1. Purpose

Provide date-based task and productivity history for Calendar. Calendar owns date-based retrieval orchestration and calendar-specific presentation data, not task mutations or productivity calculations.

## 2. Required Files

```text
calendar/
├── router.py
├── schemas.py
├── service.py
└── repository.py
```

## 3. Functional Requirements

- Provide monthly, weekly, and daily date-based data.
- Retrieve tasks associated with a selected date.
- Provide historical task information.
- Provide authoritative day-state information.
- Support current-date and selected-date queries.
- Reflect task changes in calendar responses.
- Support manual day-completion operations only if approved by Productivity rules.
- Handle empty history and unavailable data correctly.

## 4. API Responsibilities

Provide authenticated APIs/contracts for:

- Calendar month data.
- Calendar week data.
- Selected-day details.
- Date-based task and history retrieval.
- Authoritative day-state retrieval.
- Manual day completion only where approved.

Inspect existing API conventions before defining endpoint paths, request parameters, and response schemas.

## 5. Ownership Boundaries

- Calendar owns date-based queries and calendar-specific aggregation.
- Task Management owns task records, CRUD, and task lifecycle.
- Productivity owns day states, completion qualification, missed-day rules, and productivity calculations.
- Authentication provides authenticated identity.
- Calendar must consume Task and Productivity contracts rather than duplicate their business logic.

## 6. Data and Security

- Enforce authenticated-user ownership on every request.
- Never trust client-supplied owner IDs.
- Use PostgreSQL and parameterized SQL.
- Use existing database access patterns and approved migrations.
- Avoid duplicating task or productivity tables.
- Use appropriate indexes and constraints where justified.
- Follow authoritative timezone and date-boundary rules.

## 7. Dependencies

- Authentication: user identity and authorization.
- Task Management: task data and completion history.
- Productivity: authoritative day states and historical calculations.

## 8. Approval-Required Decisions

Do not invent:

- Day-state precedence or transitions.
- Manual completion eligibility and reversibility.
- Missed-day deadlines.
- Timezone and date-boundary rules.
- Historical retention behavior.
- Whether calendar responses are computed on demand or persisted.
- Calendar-specific API response contracts.

These rules must follow the authoritative Task and Productivity specifications. Request approval when decisions remain unresolved.

## 9. Explicit Exclusions

- Task CRUD and completion logic.
- Productivity and streak calculations.
- Missed-day qualification.
- Recurring occurrence generation.
- Reminder and notification scheduling.
- Calendar UI and navigation implementation.

**Implementation rule:** Inspect existing contracts and dependencies first. Do not create duplicate business logic or introduce unapproved endpoints, tables, or dependencies.
