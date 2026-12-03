from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.core.exceptions import DatabaseUnavailableError
from app.modules.dashboard.router import get_dashboard_service


def _register_user(client: TestClient, email: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_dashboard_requires_auth_and_validates_date(client: TestClient) -> None:
    assert client.get("/api/v1/dashboard").status_code == 401
    headers = _register_user(client, "dash-val@example.com")
    assert client.get("/api/v1/dashboard?date=not-a-date", headers=headers).status_code == 422


def test_dashboard_zero_tasks_and_user_isolation(client: TestClient) -> None:
    headers_a = _register_user(client, "dash-a@example.com")
    headers_b = _register_user(client, "dash-b@example.com")

    client.patch(
        "/api/v1/profile",
        json={"full_name": "Atharv", "timezone": "UTC"},
        headers=headers_a,
    )

    today_str = date.today().isoformat()
    client.post(
        "/api/v1/tasks",
        json={"title": "User B secret task", "due_date": today_str},
        headers=headers_b,
    )

    res_a = client.get(f"/api/v1/dashboard?date={today_str}", headers=headers_a)
    assert res_a.status_code == 200
    body = res_a.json()
    assert body["user"]["full_name"] == "Atharv"
    assert body["timezone"] == "UTC"
    assert body["daily_summary"]["total_tasks"] == 0
    assert body["daily_summary"]["completion_percentage"] == 0
    assert body["upcoming_tasks"] == []


def test_dashboard_metrics_overdue_isolation_upcoming_ordering_and_mutations(
    client: TestClient,
) -> None:
    headers = _register_user(client, "dash-full@example.com")
    client.patch(
        "/api/v1/profile",
        json={"full_name": "Atharv", "timezone": "UTC"},
        headers=headers,
    )

    today = date.today()
    yesterday = (today - timedelta(days=1)).isoformat()
    tomorrow = (today + timedelta(days=1)).isoformat()
    today_str = today.isoformat()

    # Yesterday overdue task: counted in overdue_tasks, NOT in today's total_tasks
    client.post(
        "/api/v1/tasks",
        json={"title": "Overdue task", "due_date": yesterday, "priority": "high"},
        headers=headers,
    )

    # Today: 2 tasks (1 completed, 1 pending), plus 1 cancelled (excluded)
    t_done = client.post(
        "/api/v1/tasks",
        json={"title": "Morning review", "due_date": today_str, "priority": "low"},
        headers=headers,
    ).json()["id"]
    client.patch(
        f"/api/v1/tasks/{t_done}",
        json={"status": "completed"},
        headers=headers,
    )
    t_pending = client.post(
        "/api/v1/tasks",
        json={
            "title": "Urgent API work",
            "due_date": today_str,
            "priority": "urgent",
        },
        headers=headers,
    ).json()["id"]
    client.post(
        "/api/v1/tasks",
        json={"title": "Cancelled item", "due_date": today_str},
        headers=headers,
    )

    # Upcoming tasks tomorrow with different priorities
    for idx, prio in enumerate(["low", "high", "urgent", "medium", "low"]):
        client.post(
            "/api/v1/tasks",
            json={
                "title": f"Tomorrow {idx}-{prio}",
                "due_date": tomorrow,
                "priority": prio,
            },
            headers=headers,
        )

    dash = client.get(f"/api/v1/dashboard?date={today_str}", headers=headers)
    assert dash.status_code == 200
    data = dash.json()

    # Overdue = 1, Today total = 3 (morning review + urgent + cancelled item before cancel)
    assert data["daily_summary"]["total_tasks"] == 3
    assert data["daily_summary"]["completed_tasks"] == 1
    assert data["daily_summary"]["pending_tasks"] == 2
    assert data["daily_summary"]["overdue_tasks"] == 1
    assert data["daily_summary"]["completion_percentage"] == 33

    # Upcoming is bounded to <= 5, excludes overdue, orders today before tomorrow
    upcoming = data["upcoming_tasks"]
    assert len(upcoming) == 5
    assert upcoming[0]["title"] == "Urgent API work"
    # Tomorrow items ordered by priority rank (urgent before high)
    tomorrow_titles = [t["title"] for t in upcoming if t["due_date"] == tomorrow]
    assert tomorrow_titles[0].endswith("urgent")
    assert tomorrow_titles[1].endswith("high")

    # Soft delete t_pending -> immediately reflected
    assert client.delete(f"/api/v1/tasks/{t_pending}", headers=headers).status_code == 204
    dash_after = client.get(f"/api/v1/dashboard?date={today_str}", headers=headers).json()
    assert dash_after["daily_summary"]["total_tasks"] == 2
    assert dash_after["daily_summary"]["completion_percentage"] == 50


def test_dashboard_handles_database_failure_without_fabricated_metrics(
    client: TestClient,
) -> None:
    headers = _register_user(client, "dash-err@example.com")

    class _FailingDashboardService:
        def get_dashboard(self, *args, **kwargs):  # type: ignore[no-untyped-def]
            raise DatabaseUnavailableError()

    client.app.dependency_overrides[get_dashboard_service] = (
        lambda: _FailingDashboardService()
    )
    try:
        res = client.get("/api/v1/dashboard", headers=headers)
        assert res.status_code == 503
        assert res.json()["error_code"] == "DATABASE_UNAVAILABLE"
    finally:
        client.app.dependency_overrides.pop(get_dashboard_service, None)
