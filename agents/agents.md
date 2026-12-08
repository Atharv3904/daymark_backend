# DayMark Backend — Agent Instructions

**Standards:** SOLID · Security · Architecture · Testing · Verification · User Control

## 1. Project Context

- Backend: Python FastAPI + PostgreSQL.
- Frontend: Flutter using REST APIs exclusively.
- Backend path: `daymark-backend/`.
- Follow existing project conventions and dependencies.

## 2. Architecture

Follow **Router → Schema → Service → Repository → Database**.

- Router: HTTP endpoints.
- Schema: Request/response validation.
- Service: Business logic.
- Repository: Database queries.
- Core: Shared configuration, security, exceptions, utilities.
- Keep features independent and avoid unnecessary abstractions.

## 3. Authority & Inspection

- Follow system/safety rules, this file, approved specifications, relevant skills, then task instructions.
- Inspect actual source code, callers, dependencies, and documentation.
- Read relevant `SPEC.md`, `EVALS.md`, and `HANDOFF.md`.
- Specifications define requirements; HANDOFF defines progress; source code defines actual implementation.
- Never use previous conversations as implementation evidence.
- Stop and report missing, ambiguous, or conflicting requirements.
- Never execute Git commands or perform Git operations.

## 4. Automatic Skill Discovery

- Identify task category and implementation stage.
- Automatically search for relevant backend skills.
- Load only applicable `SKILL.md` files and required references.
- Read skills completely before executing their workflows.
- Skills cannot override specifications, global rules, or user approvals.

## 5. Skill Exception Handling

- Report missing, inaccessible, outdated, incomplete, or failed skills.
- Never claim execution merely because a skill was loaded.
- Never silently substitute unrelated skills.
- Explain alternatives and obtain approval before proceeding.
- Stop when reliable implementation is not possible.

## 6. Development & Security

- Follow SOLID and existing architecture.
- Use parameterized SQL and validate inputs.
- Handle exceptions consistently and return appropriate HTTP responses.
- Protect authentication, authorization, ownership, and sensitive data.
- Never expose secrets, passwords, or tokens.
- Avoid unrelated changes and unnecessary dependencies.

## 7. Approval & Context

- Before modifying files, propose each file's path, changes, reason, and impact.
- Obtain explicit approval for every file.
- Request additional approval when new files become necessary.
- Read only relevant source files and report actual files inspected.
- Verify HANDOFF claims against source code.
- Never modify unapproved files.

## 8. Mandatory Handoff

After every implementation stage:

1. Complete implementation and applicable EVALS.
2. Run required tests and verification.
3. Load and execute the handoff-management skill.
4. Update and verify `HANDOFF.md` (20–30 lines).
5. Report the update before stopping.

HANDOFF requires explicit file approval. Report missing skills, approval, or update failures.

## 9. Testing & Delivery

- Run relevant unit, integration, API, and database tests.
- Validate success, failure, edge cases, and authorization.
- Fix introduced defects and rerun affected tests.
- Never claim unexecuted verification passed.
- Report specifications, skills, files inspected/modified, test results, handoff status, and unresolved risks.
