---
name: backend-service
description: Use when implementing, modifying, reviewing, or testing DayMark backend service-layer business logic.
---

# Service Layer Skill

Read the approved feature specification, architecture, global instructions, and relevant skills first.
Keep services responsible for business rules and coordinating repositories or other approved components.
Do not handle HTTP routing concerns or write SQL directly in services.
Validate business conditions and handle expected domain outcomes consistently.
Use transactions through approved database/repository patterns when operations must be atomic.
Avoid duplicated logic, unnecessary abstractions, and unapproved behavior.
Never log or expose secrets or sensitive data.
Test success paths, business-rule failures, edge cases, and transaction behavior.
Modify only approved files and report verification honestly.
