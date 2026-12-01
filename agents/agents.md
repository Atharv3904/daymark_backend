# DayMark Backend — Agent Instructions

## Project Context

DayMark is a productivity application. Backend: **FastAPI + PostgreSQL**. Frontend: Flutter. Backend path: `daymark-backend/`.

## Architecture

Follow a simple feature-based architecture:

**Router → Schema → Service → Repository → Database**

- Router: HTTP endpoints and response handling.
- Schema: request/response validation.
- Service: business logic.
- Repository: database queries.
- Core: shared configuration, security, exceptions, and utilities.

Keep features independent and avoid unnecessary abstractions.

## Development Rules

1. Always inspect existing code and documentation before making changes.
2. Follow existing conventions and architecture.
3. Never modify unrelated files or duplicate existing functionality.
4. Do not implement anything without an approved specification and plan.
5. Ask for approval before significant changes or decisions.
6. Use parameterized SQL and validate all inputs.
7. Never expose secrets, passwords, tokens, or sensitive data.
8. Verify changes with appropriate tests and report results honestly.
9. Keep documentation updated when architecture or behavior changes.

## Workflow

**Understand → Inspect → Audit → Specification → Plan → Approval → Implement → Test → Report**

Treat project documentation and approved specifications as the source of truth.

## Documentation & Skills

1. Before working on any feature, identify and read its relevant `SPEC.md` and `SKILL.md` files.
2. Read the applicable architecture, requirements, implementation plan, and feature-specific documentation.
3. Follow the instructions and constraints defined in the relevant skills and specifications.
4. If multiple skills apply, read all relevant skills before implementation.
5. Never assume a specification or skill's contents. Read the actual files from the project.
6. If required documentation is missing, unclear, or conflicting, stop and report the issue before proceeding.
7. Use the approved specification and plan as the source of truth for implementation.
