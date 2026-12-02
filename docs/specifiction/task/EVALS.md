# DayMark Backend — Task Management EVALS

## 1. Architecture

- [ ] Exactly four mandatory feature files exist.
- [ ] Router → Schemas → Service → Repository flow is followed.
- [ ] Existing backend conventions and relevant skills are followed.
- [ ] No duplicate business logic or unnecessary abstractions.

## 2. Task Operations

- [ ] Create task with required title.
- [ ] Retrieve task details and collections.
- [ ] Update fields without overwriting unchanged values.
- [ ] Delete/archive follows approved policy.
- [ ] Filtering, sorting, grouping, and date queries work.
- [ ] Completion and reopening follow approved transitions.
- [ ] Completion timestamps remain accurate.

## 3. Categories

- [ ] All eight built-in categories are available.
- [ ] Custom category CRUD works.
- [ ] Category ownership is enforced.
- [ ] Duplicate and deletion rules follow approved decisions.
- [ ] Referential integrity is maintained.

## 4. Validation and Security

- [ ] Invalid inputs and identifiers are rejected.
- [ ] Date/time and enum validation follow approved rules.
- [ ] Users cannot access or modify other users' records.
- [ ] Client-supplied owner IDs are never trusted.
- [ ] SQL queries are parameterized.
- [ ] Sensitive data is not unnecessarily logged.

## 5. Integration and Reliability

- [ ] Reminder changes coordinate with Notification Service.
- [ ] Empty results return valid responses.
- [ ] Errors never produce false success.
- [ ] Duplicate submissions are handled.
- [ ] Dashboard and other consumers can reuse task data.

## 6. Testing

- [ ] Unit tests for service and validation.
- [ ] API tests for CRUD and categories.
- [ ] Repository/database integration tests.
- [ ] Authorization and user-isolation tests.
- [ ] Lifecycle and completion tests.
- [ ] Error and empty-state tests.

## 7. Release Gate

- [ ] All approved requirements pass.
- [ ] Unresolved decisions are not implemented through assumptions.
- [ ] Tests and static analysis pass.
- [ ] No unrelated features are modified.
- [ ] Documentation is updated.
