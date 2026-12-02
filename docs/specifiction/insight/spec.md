# DayMark Backend — Productivity & Insights SPEC

**Backend:** FastAPI  
**Database:** PostgreSQL  
**Architecture:** Router → Schemas → Service → Repository

## 1. Purpose

Productivity owns authoritative calculations for productivity metrics, streaks, historical performance, and productivity scores. Dashboard and Calendar must consume these shared results without implementing duplicate calculations.

## 2. Required Files

```text
productivity/
├── router.py
├── schemas.py
├── service.py
└── repository.py
```

## 3. Functional Requirements

- Calculate current and longest productivity streaks.
- Calculate total productive days.
- Provide daily completion percentages.
- Provide weekly and monthly productivity scores.
- Provide historical productivity data for calendar heatmaps.
- Support historical periods and date-based queries.
- Recalculate affected historical metrics after relevant task changes.
- Handle empty history and errors correctly.

## 4. API Responsibilities

Provide authenticated APIs for:

- Productivity overview and metrics.
- Daily productivity data.
- Weekly and monthly summaries.
- Current and longest streaks.
- Historical productivity and heatmap data.

Follow existing API conventions. Do not assume endpoint paths, response formats, or query parameters without inspecting the project.

## 5. Calculation Ownership

Productivity is the single authoritative owner of:

- Productive-day qualification.
- Daily and period calculations.
- Streak calculations.
- Productivity scores.
- Historical recalculation.

Dashboard and Calendar must consume these results rather than calculate their own formulas.

## 6. Data and Security

- Use authenticated-user identity and enforce data isolation.
- Retrieve task history through approved Task Management contracts.
- Use parameterized SQL and appropriate database constraints/indexes.
- Persist calculated metrics only when justified by approved architecture.
- Keep persisted results consistent with authoritative task history.
- Follow existing migration and error-handling conventions.

## 7. Dependencies

- Authentication: identity and authorization.
- Task Management: authoritative task data and status history.
- Calendar: date-based integration.
- Dashboard: productivity summary integration.

## 8. Approval-Required Decisions

Do not invent:

- Productive-day criteria.
- Empty-day treatment.
- Cancelled and overdue task treatment.
- Reopened-task historical treatment.
- Timezone and day boundaries.
- Daylight-saving behavior.
- Weekly/monthly score formulas.
- Historical recalculation triggers and strategy.
- Calculation persistence strategy.

Document missing decisions and request approval before implementing calculations.
