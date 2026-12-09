from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.exceptions import AppError, DatabaseUnavailableError
from app.modules.insights.repository import ProductivityRepository
from app.modules.task.service import TaskService


def _register_user(client: TestClient, email: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _create_task(
    client: TestClient,
    headers: dict[str, str],
    *,
    title: str,
    due_date: str | None,
    status: str = "pending",
) -> str:
    payload: dict[str, object] = {"title": title}
    if due_date is not None:
        payload["due_date"] = due_date
    res = client.post("/api/v1/tasks", json=payload, headers=headers)
    assert res.status_code == 201
    task_id = res.json()["id"]
    if status != "pending":
        patch = client.patch(
            f"/api/v1/tasks/{task_id}",
            json={"status": status},
            headers=headers,
        )
        assert patch.status_code == 200
    return task_id


def test_calendar_requires_authentication(client: TestClient) -> None:
    today = date.today().isoformat()
    assert client.get("/api/v1/calendar/month?year=2026&month=12").status_code == 401
    assert client.get(f"/api/v1/calendar/week?date={today}").status_code == 401
    assert client.get(f"/api/v1/calendar/day?date={today}").status_code == 401
    assert (
        client.put(f"/api/v1/calendar/days/{today}/manual-completion").status_code
        == 401
    )
    assert (
        client.delete(
            f"/api/v1/calendar/days/{today}/manual-completion"
        ).status_code
        == 401
    )


def test_calendar_month_week_day_and_state_precedence(client: TestClient) -> None:
    headers = _register_user(client, "cal@example.com")

    day_initial = client.get("/api/v1/calendar/day", headers=headers)
    assert day_initial.status_code == 200
    current_local_date = date.fromisoformat(day_initial.json()["current_local_date"])

    yesterday = current_local_date - timedelta(days=1)
    two_days_ago = current_local_date - timedelta(days=2)
    tomorrow = current_local_date + timedelta(days=1)

    # two_days_ago: 5 eligible, 4 completed -> 80% -> completed (automatic)
    for idx in range(4):
        _create_task(
            client,
            headers,
            title=f"Auto done {idx}",
            due_date=two_days_ago.isoformat(),
            status="completed",
        )
    _create_task(
        client,
        headers,
        title="Auto pending",
        due_date=two_days_ago.isoformat(),
        status="pending",
    )

    # yesterday: 2 eligible, 1 completed -> 50% -> missed
    _create_task(
        client,
        headers,
        title="Missed done",
        due_date=yesterday.isoformat(),
        status="completed",
    )
    _create_task(
        client,
        headers,
        title="Missed pending",
        due_date=yesterday.isoformat(),
        status="pending",
    )

    # today: 2 eligible, 1 completed -> 50% -> partial
    _create_task(
        client,
        headers,
        title="Today done",
        due_date=current_local_date.isoformat(),
        status="completed",
    )
    _create_task(
        client,
        headers,
        title="Today pending",
        due_date=current_local_date.isoformat(),
        status="pending",
    )

    # tomorrow: 1 eligible pending -> 0% -> pending
    _create_task(
        client,
        headers,
        title="Tomorrow pending",
        due_date=tomorrow.isoformat(),
        status="pending",
    )

    # Month retrieval
    month_res = client.get(
        f"/api/v1/calendar/month?year={current_local_date.year}&month={current_local_date.month}",
        headers=headers,
    )
    assert month_res.status_code == 200
    month_body = month_res.json()
    assert month_body["year"] == current_local_date.year
    assert month_body["month"] == current_local_date.month
    assert month_body["timezone"] == "Asia/Kolkata"
    assert len(month_body["days"]) >= 28

    # Week retrieval (Monday - Sunday)
    week_res = client.get(
        f"/api/v1/calendar/week?date={current_local_date.isoformat()}",
        headers=headers,
    )
    assert week_res.status_code == 200
    week_body = week_res.json()
    week_start = date.fromisoformat(week_body["week_start"])
    week_end = date.fromisoformat(week_body["week_end"])
    assert week_start.weekday() == 0
    assert week_end.weekday() == 6
    assert (week_end - week_start).days == 6
    assert len(week_body["days"]) == 7

    # Day retrieval checks
    for target, expected_status, expected_source, expected_pct in [
        (two_days_ago, "completed", "automatic", 80),
        (yesterday, "missed", "none", 50),
        (current_local_date, "partial", "none", 50),
        (tomorrow, "pending", "none", 0),
    ]:
        res = client.get(
            f"/api/v1/calendar/day?date={target.isoformat()}",
            headers=headers,
        )
        assert res.status_code == 200
        body = res.json()
        summary = body["summary"]
        assert summary["status"] == expected_status
        assert summary["completion_source"] == expected_source
        assert summary["completion_percentage"] == expected_pct
        assert summary["is_manually_completed"] is False
        assert summary["is_current_day"] is (target == current_local_date)


def test_manual_completion_idempotent_undo_and_validation(
    client: TestClient,
    db_connection: psycopg.Connection,
) -> None:
    headers = _register_user(client, "manual@example.com")
    current_local_date = date.fromisoformat(
        client.get("/api/v1/calendar/day", headers=headers).json()["current_local_date"]
    )
    yesterday = current_local_date - timedelta(days=1)
    two_days_ago = current_local_date - timedelta(days=2)
    tomorrow = current_local_date + timedelta(days=1)

    # Yesterday has 1 pending task -> missed
    _create_task(
        client,
        headers,
        title="Incomplete past task",
        due_date=yesterday.isoformat(),
        status="pending",
    )

    # Future date rejected
    future_res = client.put(
        f"/api/v1/calendar/days/{tomorrow.isoformat()}/manual-completion",
        headers=headers,
    )
    assert future_res.status_code == 422

    # Date with no eligible tasks rejected
    empty_res = client.put(
        f"/api/v1/calendar/days/{two_days_ago.isoformat()}/manual-completion",
        headers=headers,
    )
    assert empty_res.status_code == 422

    # Cancelled-only date also has no eligible tasks -> rejected
    _create_task(
        client,
        headers,
        title="Cancelled only",
        due_date=two_days_ago.isoformat(),
        status="cancelled",
    )
    cancelled_res = client.put(
        f"/api/v1/calendar/days/{two_days_ago.isoformat()}/manual-completion",
        headers=headers,
    )
    assert cancelled_res.status_code == 422

    # Mark yesterday manually completed twice -> idempotent, single DB row, 0% preserved
    first_put = client.put(
        f"/api/v1/calendar/days/{yesterday.isoformat()}/manual-completion",
        headers=headers,
    )
    assert first_put.status_code == 200
    assert first_put.json()["status"] == "completed"
    assert first_put.json()["is_manually_completed"] is True
    assert first_put.json()["completion_source"] == "manual"
    assert first_put.json()["completion_percentage"] == 0

    second_put = client.put(
        f"/api/v1/calendar/days/{yesterday.isoformat()}/manual-completion",
        headers=headers,
    )
    assert second_put.status_code == 200
    assert second_put.json()["is_manually_completed"] is True

    with db_connection.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM manual_day_completions")
        row = cur.fetchone()
        assert row is not None and row[0] == 1

    # Day detail includes manual_completion_at
    detail = client.get(
        f"/api/v1/calendar/day?date={yesterday.isoformat()}",
        headers=headers,
    )
    assert detail.status_code == 200
    assert detail.json()["manual_completion_at"] is not None
    assert len(detail.json()["tasks"]) == 1

    # Undo restores task-derived missed state
    undo_res = client.delete(
        f"/api/v1/calendar/days/{yesterday.isoformat()}/manual-completion",
        headers=headers,
    )
    assert undo_res.status_code == 200
    assert undo_res.json()["status"] == "missed"
    assert undo_res.json()["is_manually_completed"] is False
    assert undo_res.json()["completion_source"] == "none"

    # Past date with 100% completed tasks can still be manually completed
    _create_task(
        client,
        headers,
        title="Already 100%",
        due_date=two_days_ago.isoformat(),
        status="completed",
    )
    full_manual = client.put(
        f"/api/v1/calendar/days/{two_days_ago.isoformat()}/manual-completion",
        headers=headers,
    )
    assert full_manual.status_code == 200
    assert full_manual.json()["status"] == "completed"
    assert full_manual.json()["completion_source"] == "manual"


def test_calendar_user_isolation_and_profile_timezone(client: TestClient) -> None:
    user_a = _register_user(client, "user_a@example.com")
    user_b = _register_user(client, "user_b@example.com")

    # Update user_b timezone to Pacific/Kiritimati (+14:00)
    tz_res = client.patch(
        "/api/v1/profile/settings",
        json={"timezone": "Pacific/Kiritimati"},
        headers=user_b,
    )
    assert tz_res.status_code == 200

    day_b = client.get("/api/v1/calendar/day", headers=user_b)
    assert day_b.status_code == 200
    expected_b_date = datetime.now(UTC).astimezone(ZoneInfo("Pacific/Kiritimati")).date()
    assert day_b.json()["timezone"] == "Pacific/Kiritimati"
    assert day_b.json()["current_local_date"] == expected_b_date.isoformat()

    # User A creates and manually completes a task today; User B must not see it
    date_a = client.get("/api/v1/calendar/day", headers=user_a).json()["current_local_date"]
    _create_task(client, user_a, title="User A private task", due_date=date_a)
    assert (
        client.put(
            f"/api/v1/calendar/days/{date_a}/manual-completion",
            headers=user_a,
        ).status_code
        == 200
    )

    user_b_day_a = client.get(f"/api/v1/calendar/day?date={date_a}", headers=user_b)
    assert user_b_day_a.status_code == 200
    assert user_b_day_a.json()["summary"]["status"] == "no_scheduled_tasks"
    assert user_b_day_a.json()["summary"]["total_tasks"] == 0
    assert user_b_day_a.json()["summary"]["is_manually_completed"] is False
    assert user_b_day_a.json()["tasks"] == []


def test_calendar_task_lifecycle_reopen_due_date_move_and_soft_delete(
    client: TestClient,
) -> None:
    headers = _register_user(client, "lifecycle@example.com")
    current_local_date = date.fromisoformat(
        client.get("/api/v1/calendar/day", headers=headers).json()["current_local_date"]
    )
    yesterday = current_local_date - timedelta(days=1)
    tomorrow = current_local_date + timedelta(days=1)

    task_id = _create_task(
        client,
        headers,
        title="Lifecycle task",
        due_date=yesterday.isoformat(),
        status="completed",
    )
    day_completed = client.get(
        f"/api/v1/calendar/day?date={yesterday.isoformat()}",
        headers=headers,
    )
    assert day_completed.status_code == 200
    assert day_completed.json()["summary"]["status"] == "completed"
    assert day_completed.json()["summary"]["completion_source"] == "automatic"
    assert day_completed.json()["summary"]["completion_percentage"] == 100

    # Reopen completed task -> past day becomes missed (0%)
    reopen = client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"status": "pending"},
        headers=headers,
    )
    assert reopen.status_code == 200
    day_reopened = client.get(
        f"/api/v1/calendar/day?date={yesterday.isoformat()}",
        headers=headers,
    )
    assert day_reopened.status_code == 200
    assert day_reopened.json()["summary"]["status"] == "missed"
    assert day_reopened.json()["summary"]["completion_percentage"] == 0
    assert day_reopened.json()["summary"]["pending_tasks"] == 1
    assert day_reopened.json()["summary"]["overdue_tasks"] == 1

    # Move due_date from yesterday -> tomorrow
    move = client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"due_date": tomorrow.isoformat()},
        headers=headers,
    )
    assert move.status_code == 200
    old_day = client.get(
        f"/api/v1/calendar/day?date={yesterday.isoformat()}",
        headers=headers,
    )
    new_day = client.get(
        f"/api/v1/calendar/day?date={tomorrow.isoformat()}",
        headers=headers,
    )
    assert old_day.json()["summary"]["status"] == "no_scheduled_tasks"
    assert old_day.json()["tasks"] == []
    assert new_day.json()["summary"]["status"] == "pending"
    assert new_day.json()["summary"]["total_tasks"] == 1
    assert new_day.json()["summary"]["overdue_tasks"] == 0
    assert len(new_day.json()["tasks"]) == 1

    # Soft delete -> tomorrow returns to no_scheduled_tasks
    deleted = client.delete(f"/api/v1/tasks/{task_id}", headers=headers)
    assert deleted.status_code == 204
    after_delete = client.get(
        f"/api/v1/calendar/day?date={tomorrow.isoformat()}",
        headers=headers,
    )
    assert after_delete.json()["summary"]["status"] == "no_scheduled_tasks"
    assert after_delete.json()["summary"]["total_tasks"] == 0
    assert after_delete.json()["tasks"] == []


def test_calendar_validation_boundaries_and_counts(client: TestClient) -> None:
    headers = _register_user(client, "bounds@example.com")

    # 422 validation checks
    assert client.get("/api/v1/calendar/month?year=1969&month=1", headers=headers).status_code == 422
    assert client.get("/api/v1/calendar/month?year=2101&month=1", headers=headers).status_code == 422
    assert client.get("/api/v1/calendar/month?year=2026&month=0", headers=headers).status_code == 422
    assert client.get("/api/v1/calendar/month?year=2026&month=13", headers=headers).status_code == 422
    assert client.get("/api/v1/calendar/month?year=2026", headers=headers).status_code == 422
    assert client.get("/api/v1/calendar/week?date=not-a-date", headers=headers).status_code == 422
    assert client.get("/api/v1/calendar/day?date=not-a-date", headers=headers).status_code == 422
    assert client.put("/api/v1/calendar/days/not-a-date/manual-completion", headers=headers).status_code == 422
    assert client.delete("/api/v1/calendar/days/not-a-date/manual-completion", headers=headers).status_code == 422

    # Month-length boundaries: leap Feb (29), non-leap Feb (28), Dec (31)
    assert len(client.get("/api/v1/calendar/month?year=2024&month=2", headers=headers).json()["days"]) == 29
    assert len(client.get("/api/v1/calendar/month?year=2026&month=2", headers=headers).json()["days"]) == 28
    assert len(client.get("/api/v1/calendar/month?year=2026&month=12", headers=headers).json()["days"]) == 31

    # Week boundaries when anchored on Monday vs Sunday
    mon_week = client.get("/api/v1/calendar/week?date=2026-12-07", headers=headers).json()
    sun_week = client.get("/api/v1/calendar/week?date=2026-12-13", headers=headers).json()
    assert mon_week["week_start"] == "2026-12-07"
    assert mon_week["week_end"] == "2026-12-13"
    assert sun_week["week_start"] == "2026-12-07"
    assert sun_week["week_end"] == "2026-12-13"

    # Current-day overdue_tasks (end_time < current_local_time) vs cancelled exclusion
    tz_res = client.patch(
        "/api/v1/profile/settings",
        json={"timezone": "Asia/Kolkata"},
        headers=headers,
    )
    assert tz_res.status_code == 200
    now_ist = datetime.now(UTC).astimezone(ZoneInfo("Asia/Kolkata"))
    today_ist = now_ist.date()

    # Only test time-based overdue when current local time is after 00:05
    if now_ist.hour > 0 or now_ist.minute >= 5:
        overdue_res = client.post(
            "/api/v1/tasks",
            json={
                "title": "Overdue today",
                "due_date": today_ist.isoformat(),
                "end_time": "00:01:00",
            },
            headers=headers,
        )
        assert overdue_res.status_code == 201
        _create_task(
            client,
            headers,
            title="Cancelled today",
            due_date=today_ist.isoformat(),
            status="cancelled",
        )
        day_counts = client.get(
            f"/api/v1/calendar/day?date={today_ist.isoformat()}",
            headers=headers,
        ).json()["summary"]
        assert day_counts["total_tasks"] == 1
        assert day_counts["completed_tasks"] == 0
        assert day_counts["pending_tasks"] == 1
        assert day_counts["overdue_tasks"] == 1


def test_calendar_day_partial_failures_and_error_isolation(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    headers = _register_user(client, "partial_err@example.com")
    today_str = client.get("/api/v1/calendar/day", headers=headers).json()[
        "current_local_date"
    ]
    _create_task(
        client,
        headers,
        title="Visible when history fails",
        due_date=today_str,
        status="pending",
    )

    # Normal success has summary != None and both errors == None
    ok_res = client.get(f"/api/v1/calendar/day?date={today_str}", headers=headers)
    assert ok_res.status_code == 200
    ok_body = ok_res.json()
    assert ok_body["summary"] is not None
    assert ok_body["history_error"] is None
    assert ok_body["tasks_error"] is None
    assert len(ok_body["tasks"]) == 1

    # 1) History fails, tasks succeed -> 200 partial failure
    def _fail_aggregates(*args: object, **kwargs: object) -> object:
        raise psycopg.OperationalError("simulated history db failure")

    monkeypatch.setattr(
        ProductivityRepository,
        "get_daily_aggregates",
        _fail_aggregates,
    )
    hist_fail_res = client.get(
        f"/api/v1/calendar/day?date={today_str}",
        headers=headers,
    )
    assert hist_fail_res.status_code == 200
    hist_fail_body = hist_fail_res.json()
    assert hist_fail_body["summary"] is None
    assert hist_fail_body["manual_completion_at"] is None
    assert hist_fail_body["history_error"] == {
        "code": "CALENDAR_HISTORY_UNAVAILABLE",
        "message": "Unable to load day summary and history right now. Please try again.",
    }
    assert hist_fail_body["tasks_error"] is None
    assert len(hist_fail_body["tasks"]) == 1
    assert hist_fail_body["tasks"][0]["title"] == "Visible when history fails"

    # 2) Both history and tasks fail -> 503
    def _fail_tasks(*args: object, **kwargs: object) -> object:
        raise DatabaseUnavailableError()

    monkeypatch.setattr(TaskService, "list_tasks", _fail_tasks)
    both_fail_res = client.get(
        f"/api/v1/calendar/day?date={today_str}",
        headers=headers,
    )
    assert both_fail_res.status_code == 503

    # 3) Tasks fail, history succeeds -> 200 partial failure
    monkeypatch.undo()
    monkeypatch.setattr(TaskService, "list_tasks", _fail_tasks)
    tasks_fail_res = client.get(
        f"/api/v1/calendar/day?date={today_str}",
        headers=headers,
    )
    assert tasks_fail_res.status_code == 200
    tasks_fail_body = tasks_fail_res.json()
    assert tasks_fail_body["summary"] is not None
    assert tasks_fail_body["summary"]["total_tasks"] == 1
    assert tasks_fail_body["history_error"] is None
    assert tasks_fail_body["tasks"] == []
    assert tasks_fail_body["tasks_error"] == {
        "code": "CALENDAR_TASKS_UNAVAILABLE",
        "message": "Unable to load scheduled tasks for this date right now. Please try again.",
    }

    # 4) Unexpected AppError propagates cleanly without being masked as partial failure
    def _unexpected_app_error(*args: object, **kwargs: object) -> object:
        raise AppError(
            status_code=400,
            error_code="UNEXPECTED_CALENDAR_ERR",
            message="Bad calendar state.",
        )

    monkeypatch.setattr(TaskService, "list_tasks", _unexpected_app_error)
    app_err_res = client.get(
        f"/api/v1/calendar/day?date={today_str}",
        headers=headers,
    )
    assert app_err_res.status_code == 400
    assert app_err_res.json()["error_code"] == "UNEXPECTED_CALENDAR_ERR"
