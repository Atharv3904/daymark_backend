---
name: backend-feature-file-structure
description: Use when implementing, modifying, reviewing, or testing DayMark backend features to ensure the mandatory file structure, file responsibilities, and relevant skill instructions are followed.
---

# Backend Feature File Structure

## Mandatory Structure

Every backend feature must contain these four files:

```text
feature_name/
├── router.py
├── schemas.py
├── service.py
└── repository.py
```

## File Responsibilities

### `router.py`

- API endpoints and routing.
- Request handling.
- Calling services.
- Response handling.
- Read and follow the relevant skill instructions before implementation.

### `schemas.py`

- Request and response schemas.
- Data validation.
- Serialization.
- Read and follow the relevant skill instructions before implementation.

### `service.py`

- Business logic.
- Feature workflows.
- Service orchestration.
- Read and follow the relevant skill instructions before implementation.

### `repository.py`

- Database operations.
- SQL queries.
- Data persistence and retrieval.
- Read and follow the relevant skill instructions before implementation.

## Skill Instructions

- Before implementing or modifying a file, read the relevant existing skills for that file.
- Read only the skills relevant to the current task.
- Follow the instructions, conventions, and architectural rules defined in those skills.
- Do not duplicate skill instructions or introduce unnecessary context into this skill.

## Enforcement Rules

1. Every backend feature must contain all four mandatory files.
2. Each file must follow its corresponding responsibilities and relevant skill instructions.
3. Never skip a mandatory file.
4. Follow the existing project conventions and architecture.
5. Inspect the existing feature structure and relevant skills before implementation.
6. Do not create unnecessary files or duplicate existing functionality.

## Architecture

```text
Router
  ↓
Schemas
  ↓
Service
  ↓
Repository
  ↓
Database
```

**This structure is mandatory for every backend feature.**
