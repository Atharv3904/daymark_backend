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
