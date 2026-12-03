from fastapi.testclient import TestClient


def _register_user(client: TestClient, email: str) -> tuple[str, dict[str, str]]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123"},
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return res.json()["user_id"], {"Authorization": f"Bearer {token}"}


def test_task_endpoints_require_authentication(client: TestClient) -> None:
    assert client.get("/api/v1/tasks").status_code == 401
    assert client.post("/api/v1/tasks", json={"title": "Test"}).status_code == 401
    assert client.get("/api/v1/categories").status_code == 401


def test_categories_built_in_and_custom_lifecycle(client: TestClient) -> None:
    _, headers_a = _register_user(client, "cat-a@example.com")
    _, headers_b = _register_user(client, "cat-b@example.com")

    cats = client.get("/api/v1/categories", headers=headers_a)
    assert cats.status_code == 200
    names = {c["name"] for c in cats.json()}
    assert {
        "Work",
        "Study",
        "Personal",
        "Health",
        "Fitness",
        "Shopping",
        "Finance",
        "Other",
    }.issubset(names)

    built_in_id = next(c["id"] for c in cats.json() if c["is_built_in"])
    assert (
        client.patch(
            f"/api/v1/categories/{built_in_id}",
            json={"name": "Hack"},
            headers=headers_a,
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/v1/categories/{built_in_id}",
            headers=headers_a,
        ).status_code
        == 403
    )

    created = client.post(
        "/api/v1/categories",
        json={"name": "Deep Work"},
        headers=headers_a,
    )
    assert created.status_code == 201
    custom_id = created.json()["id"]

    dup = client.post(
        "/api/v1/categories",
        json={"name": "  deep work  "},
        headers=headers_a,
    )
    assert dup.status_code == 409

    # User B cannot see or modify User A's custom category
    assert (
        client.patch(
            f"/api/v1/categories/{custom_id}",
            json={"name": "Stolen"},
            headers=headers_b,
        ).status_code
        == 404
    )

    task_res = client.post(
        "/api/v1/tasks",
        json={"title": "Focus block", "category_id": custom_id},
        headers=headers_a,
    )
    assert task_res.status_code == 201
    task_id = task_res.json()["id"]

    assert (
        client.delete(
            f"/api/v1/categories/{custom_id}",
            headers=headers_a,
        ).status_code
        == 204
    )

    task_after = client.get(f"/api/v1/tasks/{task_id}", headers=headers_a)
    assert task_after.status_code == 200
    assert task_after.json()["category_id"] is None


def test_task_crud_transitions_validation_and_soft_delete(
    client: TestClient,
) -> None:
    _, headers_a = _register_user(client, "task-a@example.com")
    _, headers_b = _register_user(client, "task-b@example.com")

    # Invalid date/time ranges rejected
    assert (
        client.post(
            "/api/v1/tasks",
            json={
                "title": "Bad dates",
                "start_date": "2026-12-05",
                "due_date": "2026-12-03",
            },
            headers=headers_a,
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/tasks",
            json={
                "title": "Bad times",
                "start_date": "2026-12-03",
                "due_date": "2026-12-03",
                "start_time": "14:00:00",
                "end_time": "13:00:00",
            },
            headers=headers_a,
        ).status_code
        == 422
    )

    created = client.post(
        "/api/v1/tasks",
        json={
            "title": "Ship Dashboard",
            "due_date": "2026-12-03",
            "priority": "urgent",
        },
        headers=headers_a,
    )
    assert created.status_code == 201
    task = created.json()
    assert task["status"] == "pending"
    assert task["completed_at"] is None
    task_id = task["id"]

    # Cross-user isolation
    assert client.get(f"/api/v1/tasks/{task_id}", headers=headers_b).status_code == 404
    assert (
        client.patch(
            f"/api/v1/tasks/{task_id}",
            json={"title": "Hijack"},
            headers=headers_b,
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/tasks/{task_id}", headers=headers_b).status_code == 404

    # Transition pending -> completed sets completed_at
    completed = client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"status": "completed"},
        headers=headers_a,
    )
    assert completed.status_code == 200
    assert completed.json()["completed_at"] is not None

    # Reopen completed -> pending clears completed_at
    reopened = client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"status": "pending"},
        headers=headers_a,
    )
    assert reopened.status_code == 200
    assert reopened.json()["status"] == "pending"
    assert reopened.json()["completed_at"] is None

    # Cancel task -> terminal
    cancelled = client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"status": "cancelled"},
        headers=headers_a,
    )
    assert cancelled.status_code == 200
    assert (
        client.patch(
            f"/api/v1/tasks/{task_id}",
            json={"status": "pending"},
            headers=headers_a,
        ).status_code
        == 422
    )

    # Soft delete excludes from active queries
    assert client.delete(f"/api/v1/tasks/{task_id}", headers=headers_a).status_code == 204
    assert client.get(f"/api/v1/tasks/{task_id}", headers=headers_a).status_code == 404
    assert client.get("/api/v1/tasks", headers=headers_a).json() == []
