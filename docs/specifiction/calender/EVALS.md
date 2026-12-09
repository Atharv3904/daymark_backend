# DayMark Backend — Calendar & Daily Tracking EVALS

## 1. Architecture

- [x] Exactly four mandatory feature files exist: `router.py`, `schemas.py`, `service.py`, and `repository.py`.
- [x] Router → Schemas → Service → Repository flow is followed.
- [x] Existing backend conventions and relevant skills are followed.
- [x] Task and Productivity contracts are reused.
- [x] No duplicate business logic or unnecessary abstractions are introduced.
- [x] Actual files and specifications read are reported before implementation.

## 2. Calendar Data

- [x] Monthly calendar data is returned correctly.
- [x] Weekly calendar data is returned correctly with Monday–Sunday boundaries.
- [x] Selected-day details include the approved task and productivity information.
- [x] Date-based task retrieval uses the user's configured timezone.
- [x] Historical task information follows approved retention rules.
- [x] Dates without eligible tasks return valid No Scheduled Tasks responses.
- [x] API responses follow the approved Calendar schemas and contracts.

## 3. Day States

- [x] Completed, Partial, Pending, and Missed states use authoritative Productivity results.
- [x] No Scheduled Tasks follows authoritative eligibility rules.
- [x] State precedence follows the approved Calendar SPEC.
- [x] Manual completion overrides task-derived states, except No Scheduled Tasks.
- [x] `completion_source` distinguishes `manual`, `automatic`, and `none`.
- [x] Calendar does not independently calculate productivity percentages, eligibility, or missed-day deadlines.

## 4. Task Integration

- [x] Task changes appear in corresponding Calendar results.
- [x] Completion and reopening changes are reflected.
- [x] Task date changes update relevant calendar results.
- [x] Deleted tasks follow approved history rules.
- [x] Calendar does not implement Task mutations.

## 5. Manual and Automatic Tracking

- [x] Manual completion is allowed only for eligible past and current local dates.
- [x] Future dates and dates without eligible tasks are rejected.
- [x] Manual completion does not modify task records, percentages, or task history.
- [x] Repeated marking does not create duplicate records.
- [x] Undo removes the manual completion record.
- [x] Automatic missed-day behavior follows approved Productivity deadlines and timezone rules.
- [x] No conflicting manual-completion records are created.

## 6. Security and Reliability

- [x] All protected endpoints require authentication.
- [x] User-specific data isolation is enforced.
- [x] User identity comes from the authenticated session.
- [x] Invalid dates and parameters are rejected.
- [x] Timezone and date boundaries follow approved rules.
- [x] Database operations follow established safe query practices.
- [x] Empty results and errors are handled correctly.
- [x] Database changes follow existing migration conventions.

## 7. Integration Testing

- [x] Monthly, weekly, and daily API tests pass.
- [x] Task Management integration tests pass.
- [x] Productivity integration tests pass.
- [x] Manual completion, duplicate prevention, and undo tests pass.
- [x] Historical changes are reflected correctly.
- [x] Authorization and user-isolation tests pass.
- [x] Actual test commands and results are reported.

## 8. Release Gate

- [x] All approved requirements pass.
- [x] No duplicate Task or Productivity ownership exists.
- [x] No unapproved API, schema, or database changes exist.
- [x] Unresolved rules are not implemented through assumptions.
- [x] No unrelated features are modified.
- [x] Implementation complies with approved frontend and backend specifications.
