---
name: backend-testing
description: Use when writing, modifying, reviewing, debugging, or executing tests for DayMark backend features, APIs, database operations, or security behavior.
---

# DayMark Backend Testing Skill

Derive test expectations from `docs/requirements/backend_requirements.md`, `docs/architecture/backend_architecture.md`, and the feature's `spec.md`.

## Testing Rules

- **Test Levels (`pytest` + `TestClient`):**
  - **Unit / Service:** Business rules and error mapping with mocked repositories/external services (email, FCM).
  - **API / Integration:** Status codes, Pydantic validation (`422`), auth guards (`401`/`403`), and response shapes.
  - **Database / Repository:** Parameterized SQL, constraints, transactions, and rollbacks against isolated test data—never touch development or production databases.
- **Required Coverage:** Success paths, failure/error paths, boundary/validation cases, edge cases, token lifecycle, and cross-user ownership isolation.
- **Quality:** Keep tests deterministic, independent, and maintainable; avoid unrelated edits.
- **Verification Honesty:** Run the tests and report actual command results and failures honestly—never claim unverified passes.
