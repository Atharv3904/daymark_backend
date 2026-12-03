# EVALS.md — Profile Backend

**Project:** DayMark | **Platform:** FastAPI + PostgreSQL + Supabase Storage | **Status:** Planned

## 1. Purpose

Verify Profile Backend against `SPEC.md`. Test actual API behavior, database persistence, Supabase Storage operations, security and automated tests. Code existence alone is not sufficient evidence.

## 2. Profile Management

- [ ] **PROFILE-01:** Retrieve authenticated user's profile.
- [ ] Update approved profile fields successfully.
- [ ] Update `full_name` with valid input.
- [ ] Reject invalid profile inputs.
- [ ] Preserve unchanged fields during PATCH.
- [ ] Return authoritative email from Authentication.
- [ ] Prevent duplicate profile records.
- [ ] Verify profile ownership.

## 3. Profile Photo — Supabase Storage

- [ ] **PROFILE-02:** Upload valid JPEG, PNG and WebP images.
- [ ] Replace an existing profile photo.
- [ ] Remove profile photo successfully.
- [ ] Verify actual image is stored in Supabase Storage.
- [ ] Verify PostgreSQL stores only the image reference.
- [ ] Retrieve the correct photo reference.
- [ ] Reject unsupported formats.
- [ ] Reject files exceeding 5 MB.
- [ ] Reject corrupted or invalid image content.
- [ ] Verify user-specific storage paths.
- [ ] Prevent users from accessing or modifying another user's photo.
- [ ] Handle Supabase upload, replacement and deletion failures safely.
- [ ] Verify database and storage consistency after failures.

## 4. Timezone

- [ ] **PROFILE-03:** Retrieve and update timezone.
- [ ] Accept valid IANA timezone identifiers.
- [ ] Reject invalid identifiers.
- [ ] Verify default timezone is `Asia/Kolkata`.
- [ ] Verify persistence after restart and re-login.
- [ ] Verify timezone is available to downstream features.
- [ ] Verify UTC-to-IST conversion and local date calculations.
- [ ] Test approved timezone-change and DST rules.

## 5. Account & Appearance Settings

- [ ] **PROFILE-04:** Retrieve and update supported settings.
- [ ] Reject invalid setting values.
- [ ] Preserve unchanged settings during PATCH.

- [ ] **PROFILE-05:** Support `system`, `light` and `dark`.
- [ ] Default theme is `system`.
- [ ] Persist theme changes.
- [ ] Return saved theme after re-login.
- [ ] Verify Flutter can consume the saved preference.

## 6. Reminder Preferences

- [ ] **PROFILE-06:** Retrieve approved notification preferences.
- [ ] Update global notification preference.
- [ ] Persist preferences for the authenticated user.
- [ ] Validate supported preference inputs.
- [ ] Reject unsupported reminder types.

- [ ] **PROFILE-07:** Configure daily planning reminder.
- [ ] Enable and disable reminder.
- [ ] Save valid reminder time.
- [ ] Reject invalid reminder time.
- [ ] Retrieve saved configuration.
- [ ] Verify approved timezone policy.

**Note:** Shared Notification Service integration is deferred. Scheduling, delivery, cancellation and rescheduling are not required in this implementation.

## 7. Database & Persistence

- [ ] **PROFILE-08:** Profile data persists after API restart.
- [ ] Settings persist after restart.
- [ ] Theme and timezone persist correctly.
- [ ] Photo references persist correctly.
- [ ] Reminder preferences persist where implemented.
- [ ] Database constraints and foreign keys are enforced.
- [ ] User ownership is enforced.
- [ ] Migrations work on a clean database.
- [ ] Migrations work against the existing database.
- [ ] Existing registration-time profile creation remains functional.
- [ ] Existing records are preserved.
- [ ] `profiles.email` schema drift is reconciled.
- [ ] No unrelated schema changes are introduced.

## 8. Security & User Isolation

- [ ] **PROFILE-10:** All Profile endpoints require authentication.
- [ ] Unauthenticated requests return standard errors.
- [ ] User ID comes from `get_current_user_id`.
- [ ] Client-provided IDs cannot override ownership.
- [ ] User A cannot access User B's profile, settings or photo.
- [ ] SQL queries use parameterized inputs.
- [ ] Supabase Secret Key remains backend-only.
- [ ] Credentials are loaded from environment variables.
- [ ] Credentials are not exposed in API responses or logs.
- [ ] Unauthorized storage operations are rejected.
- [ ] Sensitive profile information is not exposed in logs.

## 9. API & Error Handling

- [ ] Routes follow existing project conventions.
- [ ] Request and response schemas are validated.
- [ ] PATCH preserves unchanged fields.
- [ ] Multipart photo upload works correctly.
- [ ] Invalid requests return standardized errors.
- [ ] Missing profile returns approved response.
- [ ] Database and Supabase failures are handled safely.
- [ ] Unexpected errors do not expose stack traces or secrets.

## 10. Architecture & Code Quality

- [ ] Router → Schemas → Service → Repository architecture is followed.
- [ ] Supabase Storage responsibilities are separated from database repository operations.
- [ ] Existing authentication and database infrastructure are reused.
- [ ] Registration-time profile initialization is preserved.
- [ ] No duplicate authentication logic is introduced.
- [ ] No notification scheduling engine is implemented in Profile.
- [ ] Profile remains authoritative for user preferences.
- [ ] No unnecessary dependencies are introduced.
- [ ] No unrelated modules or files are modified.

## 11. Final Evaluation

- [ ] Backend automated tests pass.
- [ ] API integration tests pass.
- [ ] Database tests pass.
- [ ] Supabase Storage integration tests pass.
- [ ] Photo validation and security tests pass.
- [ ] User-isolation tests pass.
- [ ] Migration tests pass.
- [ ] All applicable SPEC requirements have verification evidence.

**Final Status:** PASS / FAIL / BLOCKED

**Evidence:** Record test names, commands, actual results and unresolved issues.

**Deferred:** Shared Notification Service integration and scheduling tests.

**Rule:** Mark PASS only when behavior is verified. Mark BLOCKED when a required dependency or unresolved decision prevents verification. Code existence alone is not sufficient.
