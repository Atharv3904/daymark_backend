from datetime import date, timedelta

from fastapi.testclient import TestClient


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


def test_productivity_requires_authentication(client: TestClient) -> None:
    assert client.get("/api/v1/productivity/overview").status_code == 401
    assert client.get("/api/v1/productivity/weekly").status_code == 401
    assert client.get("/api/v1/productivity/streaks").status_code == 401
    assert client.get("/api/v1/productivity/heatmap").status_code == 401


def test_productivity_rules_threshold_empty_days_and_reopen(
    client: TestClient,
) -> None:
    headers = _register_user(client, "prod@example.com")
    today = date.today()
    d_minus_3 = (today - timedelta(days=3)).isoformat()
    d_minus_2 = (today - timedelta(days=2)).isoformat()  # empty day (neutral)
    d_minus_1 = (today - timedelta(days=1)).isoformat()

    # d_minus_3: 5 tasks, 4 completed -> 80% (productive!)
    for i in range(4):
        _create_task(client, headers, title=f"D3 done {i}", due_date=d_minus_3, status="completed")
    _create_task(client, headers, title="D3 pending", due_date=d_minus_3, status="pending")

    # d_minus_2: empty day -> neutral, does not break streak

    # d_minus_1: 1 task completed + 1 cancelled -> 100% of 1 eligible (productive!)
    t_reopen = _create_task(client, headers, title="D1 done", due_date=d_minus_1, status="completed")
    _create_task(client, headers, title="D1 cancel", due_date=d_minus_1, status="cancelled")

    # Undated completed task must not affect scheduled metrics
    _create_task(client, headers, title="Undated", due_date=None, status="completed")

    streaks = client.get("/api/v1/productivity/streaks", headers=headers)
    assert streaks.status_code == 200
    assert streaks.json()["current_streak"] == 2
    assert streaks.json()["longest_streak"] == 2
    assert streaks.json()["total_productive_days"] == 2

    # Reopening d_minus_1 task drops d_minus_1 to 0% and breaks current streak
    assert (
        client.patch(
            f"/api/v1/tasks/{t_reopen}",
            json={"status": "pending"},
            headers=headers,
        ).status_code
        == 200
    )
    streaks_after = client.get("/api/v1/productivity/streaks", headers=headers)
    assert streaks_after.status_code == 200
    assert streaks_after.json()["current_streak"] == 0
    assert streaks_after.json()["total_productive_days"] == 1

    # Weekly summary returns 7 Mon-Sun days with null for empty days
    weekly = client.get(
        f"/api/v1/productivity/weekly?date={d_minus_3}",
        headers=headers,
    )
    assert weekly.status_code == 200
    days = weekly.json()["days"]
    assert len(days) == 7
    assert days[0]["day_label"] == "Mon"
    assert days[6]["day_label"] == "Sun"
    empty_days = [d for d in days if d["eligible_tasks"] == 0]
    assert all(d["completion_percentage"] is None for d in empty_days)


def test_productivity_overview_heatmap_validation_and_empty_history(
    client: TestClient,
) -> None:
    headers = _register_user(client, "prod-api@example.com")

    # Empty history returns valid 200 responses
    overview = client.get("/api/v1/productivity/overview", headers=headers)
    assert overview.status_code == 200
    body = overview.json()
    assert body["daily_eligible_tasks"] == 0
    assert body["daily_completed_tasks"] == 0
    assert body["daily_completion_percentage"] == 0
    assert body["weekly_score"] == 0
    assert body["monthly_score"] == 0
    assert body["streaks"] == {
        "current_streak": 0,
        "longest_streak": 0,
        "total_productive_days": 0,
    }

    heatmap_empty = client.get("/api/v1/productivity/heatmap", headers=headers)
    assert heatmap_empty.status_code == 200
    assert heatmap_empty.json() == []

    # Invalid query params return 422
    assert (
        client.get("/api/v1/productivity/overview?date=not-a-date", headers=headers).status_code
        == 422
    )
    bad_range = client.get(
        "/api/v1/productivity/heatmap?start_date=2026-12-10&end_date=2026-12-01",
        headers=headers,
    )
    assert bad_range.status_code == 422
    assert bad_range.json()["error_code"] == "PRODUCTIVITY_INVALID_DATE_RANGE"


def test_productivity_user_isolation_and_calendar_dashboard_consistency(
    client: TestClient,
) -> None:
    headers_a = _register_user(client, "prod-iso-a@example.com")
    headers_b = _register_user(client, "prod-iso-b@example.com")

    overview_init = client.get("/api/v1/productivity/overview", headers=headers_a)
    assert overview_init.status_code == 200
    today = date.fromisoformat(overview_init.json()["date"])
    yesterday = (today - timedelta(days=1)).isoformat()

    # User A has 1 of 2 completed yesterday (50% -> not productive automatically)
    _create_task(client, headers_a, title="A1", due_date=yesterday, status="completed")
    _create_task(client, headers_a, title="A2", due_date=yesterday, status="pending")

    # Calendar manual completion marks yesterday productive across Productivity & Dashboard
    manual_put = client.put(
        f"/api/v1/calendar/days/{yesterday}/manual-completion",
        headers=headers_a,
    )
    assert manual_put.status_code == 200
    assert manual_put.json()["status"] == "completed"

    overview_a = client.get(
        f"/api/v1/productivity/overview?date={yesterday}",
        headers=headers_a,
    )
    dashboard_a = client.get(
        f"/api/v1/dashboard?date={yesterday}",
        headers=headers_a,
    )
    heatmap_a = client.get(
        f"/api/v1/productivity/heatmap?start_date={yesterday}&end_date={today.isoformat()}",
        headers=headers_a,
    )
    assert overview_a.status_code == 200
    assert dashboard_a.status_code == 200
    assert heatmap_a.status_code == 200

    ov_json = overview_a.json()
    db_json = dashboard_a.json()
    assert ov_json["daily_completion_percentage"] == 50
    assert ov_json["weekly_score"] == db_json["weekly_summary"]["completion_percentage"]
    assert ov_json["streaks"] == db_json["streaks"]
    assert ov_json["streaks"]["total_productive_days"] == 1
    assert heatmap_a.json() == [
        {
            "date": yesterday,
            "eligible_tasks": 2,
            "completed_tasks": 1,
            "completion_percentage": 50,
            "is_productive": True,
        }
    ]

    # User B remains completely isolated
    overview_b = client.get(
        f"/api/v1/productivity/overview?date={yesterday}",
        headers=headers_b,
    )
    assert overview_b.status_code == 200
    assert overview_b.json()["daily_eligible_tasks"] == 0
    assert overview_b.json()["streaks"]["total_productive_days"] == 0

    # Undo manual completion reverts Productivity & Dashboard
    assert (
        client.delete(
            f"/api/v1/calendar/days/{yesterday}/manual-completion",
            headers=headers_a,
        ).status_code
        == 200
    )
    streaks_after_undo = client.get("/api/v1/productivity/streaks", headers=headers_a)
    assert streaks_after_undo.status_code == 200
    assert streaks_after_undo.json()["total_productive_days"] == 0
