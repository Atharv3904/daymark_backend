# EVALS.md — Profile Backend

**Project:** DayMark | **Platform:** FastAPI + PostgreSQL | **Status:** Planned

## 1. Purpose

Verify that Profile Backend satisfies the requirements defined in `SPEC.md`. Evals must test actual behavior through API, database, and automated tests—not merely code existence.

## 2. Profile

- [ ] **PROFILE-01:** Retrieve profile for authenticated user.
- [ ] Update approved profile fields successfully.
- [ ] Update name with valid input.
- [ ] Reject invalid profile inputs.
- [ ] Preserve unchanged fields during PATCH.
- [ ] Profile is associated with the correct authenticated user.
- [ ] Duplicate profile records are prevented.

## 3. Profile Photo

- [ ] **PROFILE-02:** Upload a valid profile photo.
- [ ] Replace an existing profile photo.
- [ ] Remove profile photo successfully.
- [ ] Retrieve/display the correct photo reference.
- [ ] Reject unsupported file types.
- [ ] Reject files exceeding approved size limits.
- [ ] Reject invalid or corrupted image content.
- [ ] Ensure users cannot access or modify another user's photo.

## 4. Timezone

- [ ] **PROFILE-03:** Retrieve the user's timezone.
- [ ] Update timezone successfully.
- [ ] Accept valid IANA timezone identifiers.
- [ ] Reject invalid timezone identifiers.
- [ ] Verify default timezone is `Asia/Kolkata` (India Standard Time, UTC+05:30).
- [ ] Verify timezone persistence after restart/re-login.
- [ ] Verify timezone is available for downstream date, weekly, streak, and reminder calculations.
- [ ] Verify local date/time calculations use IST correctly when the timezone is `Asia/Kolkata`.
- [ ] Verify UTC timestamps are converted correctly to IST for display and local date calculations.

## 5. Account & Appearance Settings

- [ ] **PROFILE-04:** Retrieve supported settings.
- [ ] Update supported settings successfully.
- [ ] Reject invalid setting values.
- [ ] Preserve unchanged settings during PATCH.

- [ ] **PROFILE-05:** Support `system`, `light`, and `dark` themes.
- [ ] Default theme is `system` when no preference exists.
- [ ] Persist theme changes.
- [ ] Return saved theme after re-login.
- [ ] Verify Flutter can consume and apply the saved theme.

## 6. Reminder & Notification Preferences

- [ ] **PROFILE-06:** Retrieve notification preferences.
- [ ] Update global notification enable/disable preference.
- [ ] Persist notification preferences for the authenticated user.
- [ ] Verify disabling notifications updates the saved preference.
- [ ] Verify enabling notifications updates the saved preference.
- [ ] Validate reminder preference inputs.
- [ ] Verify unsupported reminder types are rejected.

- [ ] **PROFILE-07:** Configure daily planning reminder.
- [ ] Enable and disable daily planning reminder.
- [ ] Save a valid reminder time.
- [ ] Reject invalid reminder times.
- [ ] Retrieve the saved reminder configuration.
- [ ] Verify timezone policy is applied correctly.

## 7. Persistence & Database

- [ ] **PROFILE-08:** Profile data persists after API restart.
- [ ] Settings persist after API restart.
- [ ] Reminder preferences persist after API restart.
- [ ] Theme and timezone persist correctly.
- [ ] Database constraints prevent invalid data.
- [ ] Foreign keys and user ownership are enforced.
- [ ] Migrations execute successfully on a clean database.
- [ ] Migrations work against an existing database.
- [ ] No unrelated database schema changes are introduced.

## 8. Notification Service Integration

- [ ] **PROFILE-09:** Preference changes are communicated to Notification Service.
- [ ] Global notification disable is reflected in notification behavior.
- [ ] Daily reminder changes are reflected in scheduling.
- [ ] Changes trigger appropriate rescheduling or cancellation.
- [ ] Notification Service remains responsible for execution.
- [ ] Failed integration is handled consistently.
- [ ] Profile preferences remain consistent after integration failures/retries.

## 9. Security & User Isolation

- [ ] **PROFILE-10:** All endpoints require authentication.
- [ ] Unauthenticated requests return the standard authentication error.
- [ ] User ID is derived from authenticated identity.
- [ ] Client-provided user IDs cannot override ownership.
- [ ] User A cannot read User B's profile.
- [ ] User A cannot update User B's profile.
- [ ] User A cannot access, replace, or delete User B's photo.
- [ ] User A cannot read or modify User B's settings.
- [ ] SQL queries use parameterized inputs.
- [ ] Sensitive profile data is not exposed in logs.

## 10. API & Error Handling

- [ ] API routes follow existing project conventions.
- [ ] Request and response schemas are validated.
- [ ] PATCH behavior is correct.
- [ ] Invalid requests return standardized validation errors.
- [ ] Missing profile returns the approved response.
- [ ] Database failures are handled safely.
- [ ] Unexpected errors return standardized responses.
- [ ] No internal stack traces or sensitive details are exposed.

## 11. Architecture & Code Quality

- [ ] Router → Schema → Service → Repository architecture is followed.
- [ ] Responsibilities are separated correctly.
- [ ] Existing database and authentication infrastructure are reused.
- [ ] No duplicate authentication logic is introduced.
- [ ] No duplicate notification scheduling logic is introduced.
- [ ] Profile remains the authoritative source for user preferences.
- [ ] No unnecessary dependencies are introduced.
- [ ] No unrelated modules or files are modified.

## 12. Final Evaluation

- [ ] All applicable automated tests pass.
- [ ] API integration tests pass.
- [ ] Database tests pass.
- [ ] Security and user-isolation tests pass.
- [ ] Migration tests pass.
- [ ] Notification integration tests pass.
- [ ] All SPEC requirements have evidence of verification.

**Final Status:** PASS / FAIL / BLOCKED

**Evidence:** Record test names, commands, results, and any unresolved issues.

**Rule:** A requirement is PASS only when its behavior is verified. Code existence alone is not sufficient.
