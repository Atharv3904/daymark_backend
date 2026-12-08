---
name: handoff-management
description: Mandatory stage handoff workflow for DayMark Backend features, updating HANDOFF.md with verified progress, test results, and blockers.
---

# DayMark Backend Handoff Management Skill

Follow `daymark-backend/agents/agents.md` Section 8 and the feature's `spec.md` and `EVALS.md`.

## Workflow

1. **Verify Implementation:** Confirm all stage changes exist and match actual source code and PostgreSQL state.
2. **Verify Quality & EVALS:** Run relevant `pytest` unit, database, and API integration suites; record actual command results and EVALS status (`PASS`, `FAIL`, `BLOCKED`, or `UNTESTED`).
3. **Obtain File Approval:** Ensure explicit user approval for updating `HANDOFF.md` before editing.
4. **Update `HANDOFF.md` (20–30 lines):** Include:
   - Current stage and status
   - Verified completed work
   - Files created / modified
   - Exact test results
   - Key architecture / business-rule decisions
   - Unresolved issues / `BLOCKED` items
   - Next stage
5. **Report:** Summarize the `HANDOFF.md` update and stop for user review when required by the stage.
