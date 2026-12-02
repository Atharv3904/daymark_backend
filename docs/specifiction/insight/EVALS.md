# DayMark Backend — Productivity & Insights EVALS

## 1. Architecture

- [ ] Four mandatory backend feature files exist.
- [ ] Router → Schemas → Service → Repository flow is followed.
- [ ] Existing skills and backend conventions are followed.
- [ ] No duplicate productivity calculation logic exists.

## 2. Productivity Metrics

- [ ] Current streak is correct.
- [ ] Longest streak is correct.
- [ ] Total productive days is correct.
- [ ] Daily completion percentage is correct.
- [ ] Weekly productivity score follows approved rules.
- [ ] Monthly productivity score follows approved rules.
- [ ] Historical heatmap data is accurate.

## 3. Business Rules

- [ ] Productive-day criteria follow approved rules.
- [ ] Empty days are handled correctly.
- [ ] Cancelled tasks follow approved rules.
- [ ] Overdue tasks follow approved rules.
- [ ] Reopened tasks update historical calculations correctly.
- [ ] Timezone and day boundaries are correct.
- [ ] Daylight-saving transitions are handled.

## 4. Historical Recalculation

- [ ] Task creation triggers required recalculation.
- [ ] Task deletion triggers required recalculation.
- [ ] Date changes trigger required recalculation.
- [ ] Completion and reopening trigger required recalculation.
- [ ] Relevant status changes trigger required recalculation.
- [ ] Historical results remain consistent with task history.

## 5. API and Security

- [ ] APIs require authentication.
- [ ] User-specific data isolation is enforced.
- [ ] Invalid requests return standard errors.
- [ ] Empty history returns valid responses.
- [ ] Dashboard and Calendar can consume shared results.
- [ ] No duplicate formulas exist in other features.

## 6. Testing

- [ ] Unit tests cover calculation rules.
- [ ] API tests cover metrics and historical queries.
- [ ] Integration tests verify Task Management consistency.
- [ ] Streak and historical recalculation tests pass.
- [ ] Timezone and daylight-saving tests pass.
- [ ] Authorization and user-isolation tests pass.

## 7. Release Gate

- [ ] All approved requirements pass.
- [ ] Unresolved rules are not implemented through assumptions.
- [ ] Static analysis and tests pass.
- [ ] Actual test results are reported.
- [ ] No unrelated features are modified.
