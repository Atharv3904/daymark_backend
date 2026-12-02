# DayMark Backend — Task Management SPEC

**Backend:** FastAPI  
**Database:** PostgreSQL  
**Architecture:** Router → Schemas → Service → Repository

## 1. Purpose

Task Management owns task records, categories, validation, lifecycle, status transitions, and task queries. Dashboard, Calendar, and Insights must consume its authoritative data without duplicating business logic.

## 2. Required Files

```text
tasks/
├── router.py
├── schemas.py
├── service.py
└── repository.py
```

## 3. Functional Requirements

- Create, retrieve, update, and delete/archive tasks.
- Support title, description, start/due dates, optional times, priority, category, status, subtasks, recurrence, and completion timestamp.
- Support filtering, sorting, grouping, and date-based queries.
- Support built-in categories: Work, Study, Personal, Health, Fitness, Shopping, Finance, Other.
- Support custom category creation, editing, and deletion.
- Support task-level reminder configuration.
- Enforce authenticated-user ownership.

## 4. API Responsibilities

Provide authenticated endpoints following existing backend conventions for:

- Task CRUD and task details.
- Status changes, completion, and reopening.
- Task filtering and date-based retrieval.
- Category listing and custom category management.

Do not assume endpoint paths or response formats before inspecting existing conventions.

## 5. Data and Security

- Use PostgreSQL and parameterized SQL.
- Never trust client-supplied owner IDs.
- Enforce ownership and referential integrity.
- Use approved migrations and database constraints.
- Preserve unchanged fields during updates.
- Coordinate reminder changes with shared Notification Service.
- Do not expose internal database models unnecessarily.

## 6. Boundaries

Authentication owns identity. Profile owns user-level preferences. Notification Service owns scheduling and delivery. Tasks owns task records and task-specific reminder configuration.

Attachments are deferred.

## 7. Approval-Required Decisions

Do not invent:

- Date/time validation and timezone rules.
- Initial status and transition matrix.
- Completion/reopening behaviour.
- Delete versus archive and restoration policy.
- Category requirements, duplicate rules, and deletion behaviour.
- Subtask lifecycle and limits.
- Recurrence generation rules.
- Reminder lifecycle behaviour.

**Rule:** If a required decision or dependency is missing, document it and request approval before implementation.
