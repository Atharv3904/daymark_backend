# DayMark Backend — Calendar & Daily Tracking EVALS

## 1. Architecture

- [ ] Exactly four mandatory feature files exist: `router.py`, `schemas.py`, `service.py`, and `repository.py`.
- [ ] Router → Schemas → Service → Repository flow is followed.
- [ ] Existing backend conventions and relevant skills are followed.
- [ ] Task and Productivity contracts are reused.
- [ ] No duplicate business logic or unnecessary abstractions are introduced.
- [ ] Actual files and specifications read are reported before implementation.

## 2. Calendar Data

- [ ] Monthly calendar data is returned correctly.
- [ ] Weekly calendar data is returned correctly with Monday–Sunday boundaries.
- [ ] Selected-day details include the approved task and productivity information.
- [ ] Date-based task retrieval uses the user's configured timezone.
- [ ] Historical task information follows approved retention rules.
- [ ] Dates without eligible tasks return valid No Scheduled Tasks responses.
- [ ] API responses follow the approved Calendar schemas and contracts.

## 3. Day States

- [ ] Completed, Partial, Pending, and Missed states use authoritative Productivity results.
- [ ] No Scheduled Tasks follows authoritative eligibility rules.
- [ ] State precedence follows the approved Calendar SPEC.
- [ ] Manual completion overrides task-derived states, except No Scheduled Tasks.
- [ ] `completion_source` distinguishes `manual` and `task_derived`.
- [ ] Calendar does not independently calculate productivity percentages, eligibility, or missed-day deadlines.

## 4. Task Integration

- [ ] Task changes appear in corresponding Calendar results.
- [ ] Completion and reopening changes are reflected.
- [ ] Task date changes update relevant calendar results.
- [ ] Deleted tasks follow approved history rules.
- [ ] Calendar does not implement Task mutations.

## 5. Manual and Automatic Tracking

- [ ] Manual completion is allowed only for eligible past and current local dates.
- [ ] Future dates and dates without eligible tasks are rejected.
- [ ] Manual completion does not modify task records, percentages, or task history.
- [ ] Repeated marking does not create duplicate records.
- [ ] Undo removes the manual completion record.
- [ ] Automatic missed-day behavior follows approved Productivity deadlines and timezone rules.
- [ ] No conflicting manual-completion records are created.

## 6. Security and Reliability

- [ ] All protected endpoints require authentication.
- [ ] User-specific data isolation is enforced.
- [ ] User identity comes from the authenticated session.
- [ ] Invalid dates and parameters are rejected.
- [ ] Timezone and date boundaries follow approved rules.
- [ ] Database operations follow established safe query practices.
- [ ] Empty results and errors are handled correctly.
- [ ] Database changes follow existing migration conventions.

## 7. Integration Testing

- [ ] Monthly, weekly, and daily API tests pass.
- [ ] Task Management integration tests pass.
- [ ] Productivity integration tests pass.
- [ ] Manual completion, duplicate prevention, and undo tests pass.
- [ ] Historical changes are reflected correctly.
- [ ] Authorization and user-isolation tests pass.
- [ ] Actual test commands and results are reported.

## 8. Release Gate

- [ ] All approved requirements pass.
- [ ] No duplicate Task or Productivity ownership exists.
- [ ] No unapproved API, schema, or database changes exist.
- [ ] Unresolved rules are not implemented through assumptions.
- [ ] No unrelated features are modified.
- [ ] Implementation complies with approved frontend and backend specifications.
