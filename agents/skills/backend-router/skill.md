---
name: backend-router
description: Use when implementing, modifying, reviewing, or testing FastAPI routers and HTTP endpoints in DayMark backend.
---

# Router Layer Skill

Read the approved feature specification, architecture, global instructions, and relevant skills before changes.
Keep routers responsible for HTTP concerns: route definitions, request/response wiring, status codes, and calling services.
Do not place business logic, SQL, or database operations in routers.
Use approved schemas for request and response validation.
Follow API prefixes, response envelopes, and error conventions from project documentation.
Apply required dependencies for authentication, authorization, and shared services when specified.
Keep endpoints thin and avoid duplicate logic.
Test endpoint success, validation, status codes, and expected error responses.
Modify only approved files; report tests and verification honestly.
