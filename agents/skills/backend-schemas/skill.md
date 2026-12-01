---
name: backend-schemas
description: Use when creating, modifying, reviewing, or testing Pydantic request, response, or data-validation schemas in DayMark backend.
---

# Schema Layer Skill

Read the approved specification, architecture, global instructions, and relevant skills first.
Keep schemas responsible for input validation, serialization, and response shape—not business logic or database access.
Use Pydantic types and constraints for backend validation.
Enforce required fields, formats, lengths, and approved normalization rules.
Define separate request and response schemas when their purposes differ.
Never expose passwords, password hashes, secrets, or internal database fields in responses.
Follow the approved API contract; do not invent fields or behavior.
Test valid inputs, invalid inputs, boundary cases, and response serialization.
Modify only approved files and report verification honestly.
