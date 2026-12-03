# SPEC.md — Profile Backend

**Project:** DayMark | **Platform:** FastAPI + PostgreSQL + Supabase Storage | **Status:** Planned

## 1. Overview

Profile manages authenticated users' profile information and preferences. Authentication owns identity, credentials and sessions. Supabase Storage stores profile photos. Shared Notification Service integration is deferred to a future task.

## 2. Functional Requirements

### Profile Management

- Retrieve and update approved profile fields, including `full_name`.
- Upload, replace and remove profile photos.
- Use Authentication as the authoritative email source (read-only).
- Preserve existing registration-time profile creation.
- Prevent duplicate profiles and unauthorized access.

### Profile Photo Storage

- Use Supabase Storage with the Supabase Python SDK through FastAPI.
- Bucket: `profile-photos`.
- Formats: JPEG, PNG and WebP.
- Maximum size: 5 MB.
- Validate actual file content, MIME type and size.
- Store images in Supabase Storage and only their storage references in PostgreSQL.
- Use user-specific paths: `{user_id}/profile-photo.{extension}`.
- Protect storage credentials and restrict user access.

### Timezone and Appearance

- Store and validate IANA timezone identifiers.
- Default timezone: `Asia/Kolkata`.
- Support `system`, `light` and `dark` themes.
- Default theme: `system`.
- Persist preferences and make them available to Flutter.
- Follow approved timezone and DST rules.

### Reminder Preferences

- Support approved global notification and daily planning reminder preferences.
- Persist user-specific settings.
- Do not implement notification scheduling or delivery in Profile.
- Defer Shared Notification Service integration.

## 3. API Endpoints

All endpoints require authentication.

- `GET /api/v1/profile` — Retrieve profile.
- `PATCH /api/v1/profile` — Update profile.
- `POST /api/v1/profile/photo` — Upload/replace photo.
- `DELETE /api/v1/profile/photo` — Remove photo.
- `GET /api/v1/profile/settings` — Retrieve settings.
- `PATCH /api/v1/profile/settings` — Update settings.

Follow existing API request, response and error conventions.

## 4. Database

Inspect existing schema before migrations.

Potential fields:

- `user_id`
- `full_name`
- `profile_photo_url` or storage reference
- `timezone`
- `theme_preference`
- Existing audit timestamps and user references.

Use versioned SQL migrations, constraints, foreign keys and parameterized SQL. Resolve existing `profiles.email` migration drift without unnecessary duplicate email storage. Never store image bytes in PostgreSQL.

## 5. Architecture

Follow:

`Router → Schemas → Service → Repository → PostgreSQL`

Mandatory module structure:

```text
profile/
├── router.py
├── schemas.py
├── service.py
└── repository.py
```

Use Supabase Storage integration for image operations, keeping storage responsibilities separate from PostgreSQL repository operations.

## 6. Environment and Security

Backend `.env`:

```env
SUPABASE_URL=your_project_url
SUPABASE_SECRET_KEY=your_secret_key
SUPABASE_STORAGE_BUCKET=profile-photos
```

- Use the Supabase Python SDK.
- Keep privileged credentials backend-only.
- Never expose the Secret Key to Flutter or commit credentials.
- Derive user ID using `get_current_user_id`.
- Validate uploads and enforce user ownership.
- Follow centralized exception handling.

## 7. Acceptance Criteria

- Profile retrieval and updates work.
- Photo upload, replacement and deletion work through FastAPI and Supabase Storage.
- PostgreSQL stores photo references.
- Theme and timezone preferences persist.
- Existing registration-time profile creation remains functional.
- Database migrations preserve existing records.
- Security, validation and error handling are tested.
- Notification Service integration remains deferred.

## 8. Implementation Rules

Read `agents.md`, relevant skills, existing code and EVALS. Perform a read-only audit first, identify schema differences, prepare an implementation plan and wait for approval. Follow existing conventions, avoid duplicate functionality and do not invent unresolved business rules or modify unrelated modules.

**Principle:** Profile owns user information and preferences. Authentication owns identity. FastAPI manages storage operations. Supabase Storage stores images. PostgreSQL stores profile data. Shared Notification Service owns notification execution.
