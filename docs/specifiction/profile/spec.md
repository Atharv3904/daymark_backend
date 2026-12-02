# SPEC.md — Profile Backend

**Project:** DayMark | **Platform:** FastAPI + PostgreSQL | **Status:** Planned

## 1. Overview

Profile manages authenticated users' profile information and preferences. It is the authoritative source for profile data, timezone, appearance, and user-level reminder/notification preferences.

Authentication owns identity, credentials, and sessions. Shared Notification Service owns notification permissions, scheduling, delivery, rescheduling, and cancellation.

## 2. Functional Requirements

### Profile

- Retrieve and update approved profile fields, including name.
- Upload, replace, retrieve, and remove profile photo.
- Validate profile inputs and photo type/size/content.
- Associate profile with authenticated user.
- Avoid duplicate profile records.

### Timezone

- Store, retrieve, and update the user's timezone.
- Validate IANA timezone identifiers.
- Default timezone: `Asia/Kolkata` (IST, UTC+05:30).
- Allow users to change their timezone when supported.
- Support accurate local dates, daily/weekly calculations, streaks, and reminders.
- Ensure timezone changes are reflected across relevant features.

### Account & Appearance Settings

- Retrieve and update supported settingsReplace IIC.
- Support themes: `system`, `light`, `dark`.
- Default theme: `system`.
- Persist theme preference across sessions and synchronize with Flutter.
- Validate settings and preserve unchanged fields.

### Reminders & Notifications

- Retrieve and update approved notification preferences.
- Support global notification enable/disable.
- Support daily planning reminder enable/disable and time configuration.
- Support other reminder types only when approved.
- Persist preferences for the authenticated user.
- Communicate changes to the shared Notification Service.

Defaults, reminder types, frequencies, timezone policy, and permission-denied behavior require approval.

## 3. API

All endpoints require authentication.

- `GET /api/v1/profile` — Retrieve profile.
- `PATCH /api/v1/profile` — Update approved profile fields.
- `POST /api/v1/profile/photo` — Upload/replace photo.
- `DELETE /api/v1/profile/photo` — Remove photo.
- `GET /api/v1/profile/settings` — Retrieve settings.
- `PATCH /api/v1/profile/settings` — Update settings and preferences.

Follow existing API conventions for request/response contracts.

## 4. Database

Review existing `profiles` table before changes.

Potential fields: `user_id`, `name`, `profile_photo_url/storage_reference`, `timezone`, `theme_preference`, `created_at`, `updated_at`.

Reminder settings may use the profile table or a separate table based on approved architecture.

Use versioned SQL migrations, appropriate constraints, foreign keys, parameterized queries, and user-specific data ownership. Avoid duplicate profiles and unrelated schema changes.

## 5. Architecture

Follow:

`Router → Schema → Service → Repository → PostgreSQL`

- Router: endpoints and authentication.
- Schema: validation and response models.
- Service: profile, timezone, settings, theme, reminder logic and coordination.
- Repository: database operations.

Reuse existing project conventions and infrastructure.

## 6. Security & Integration

- Derive user ID from `get_current_user_id`.
- Never trust client-provided owner IDs.
- Restrict access to the authenticated user's data.
- Validate all inputs and uploads.
- Avoid logging sensitive profile information.
- Follow centralized error handling.
- Profile owns preferences; Notification Service owns notification execution.
- Other modules must consume Profile data instead of duplicating timezone/preferences.
- Flutter must apply the saved theme globally.

## 7. Requirements

| ID         | Requirement                                   |
| ---------- | --------------------------------------------- |
| PROFILE-01 | Retrieve/update profile and name              |
| PROFILE-02 | Upload, replace, and remove photo             |
| PROFILE-03 | Retrieve/update validated timezone            |
| PROFILE-04 | Retrieve/update account settings              |
| PROFILE-05 | Support and persist System/Light/Dark theme   |
| PROFILE-06 | Retrieve/update reminder preferences          |
| PROFILE-07 | Configure daily planning reminder             |
| PROFILE-08 | Persist user-specific preferences             |
| PROFILE-09 | Coordinate changes with Notification Service  |
| PROFILE-10 | Secure user isolation and standardized errors |

## 8. Acceptance Criteria

Profile operations work securely; approved fields and photos are validated; timezone and theme persist; settings/reminder preferences persist; Notification Service receives preference changes; errors are handled correctly; migrations and tests follow project conventions.

## 9. Implementation Rules

Read `agents.md`, relevant skills, and actual code. Perform a read-only audit first. Verify existing schema and architecture, prepare a plan, and wait for approval. Do not invent unresolved rules, introduce dependencies, or modify unrelated modules.

**Principle:** Profile owns user information and preferences. Authentication owns identity. Notification Service owns notification execution.
