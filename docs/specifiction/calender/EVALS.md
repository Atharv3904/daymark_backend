# DayMark Backend — Calendar & Daily Tracking EVALS

## 1. Architecture

- [ ] Exactly four mandatory feature files exist.
- [ ] Router → Schemas → Service → Repository flow is followed.
- [ ] Existing backend conventions and relevant skills are followed.
- [ ] Task and Productivity contracts are reused.
- [ ] No duplicate business logic is introduced.

## 2. Calendar Data

- [ ] Monthly calendar data is returned correctly.
- [ ] Weekly calendar data is returned correctly.
- [ ] Selected-day details are returned correctly.
- [ ] Date-based task retrieval is accurate.
- [ ] Historical task information is available.
- [ ] Empty dates return valid responses.

## 3. Day States

- [ ] Completed state comes from Productivity.
- [ ] Partial state comes from Productivity.
- [ ] Pending state comes from Productivity.
- [ ] Missed state comes from Productivity.
- [ ] No-scheduled-task state comes from authoritative rules.
- [ ] No independent day-state calculations exist in Calendar.

## 4. Task Integration

- [ ] Task changes appear in corresponding calendar results.
- [ ] Completion and reopening changes are reflected.
- [ ] Date changes update relevant calendar results.
- [ ] Deleted tasks are handled according to approved history rules.
- [ ] Calendar does not implement task mutations.

## 5. Manual and Automatic Tracking

- [ ] Manual completion is supported only when approved.
- [ ] Manual completion follows authoritative Productivity rules.
- [ ] Automatic missed-day behavior uses approved deadlines.
- [ ] No duplicate or conflicting day-state records are created.

## 6. Security and Reliability

- [ ] All protected endpoints require authentication.
- [ ] User-specific data isolation is enforced.
- [ ] Invalid date parameters are rejected.
- [ ] Timezone and date boundaries follow approved rules.
- [ ] Database operations use parameterized SQL.
- [ ] Errors and empty results are handled correctly.

## 7. Integration Testing

- [ ] Monthly, weekly, and daily API tests pass.
- [ ] Task Management integration tests pass.
- [ ] Productivity integration tests pass.
- [ ] Historical changes are reflected correctly.
- [ ] Authorization and user-isolation tests pass.
- [ ] Actual test results are reported.

## 8. Release Gate

- [ ] All approved requirements pass.
- [ ] No duplicate Task or Productivity ownership exists.
- [ ] No unapproved schema or API changes exist.
- [ ] Unresolved rules are not implemented through assumptions.
- [ ] No unrelated features are modified.
