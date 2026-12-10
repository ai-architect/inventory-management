"""
Tests for task endpoints used by the Tasks modal.
"""
import pytest


@pytest.fixture
def task_payload():
    return {"title": "Review Q4 stock", "priority": "high", "dueDate": "2026-12-31"}


class TestTaskEndpoints:
    """Test suite for /api/tasks."""

    def test_get_tasks_initially_empty(self, client):
        """No API tasks exist at startup."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client, task_payload):
        """Created tasks are pending and have string ids."""
        response = client.post("/api/tasks", json=task_payload)
        assert response.status_code == 201

        task = response.json()
        # String ids keep API tasks from colliding with the client's integer mock-task ids
        assert isinstance(task["id"], str)
        assert task["id"].startswith("task-")
        assert task["title"] == "Review Q4 stock"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2026-12-31"
        assert task["status"] == "pending"

    def test_created_tasks_listed_newest_first(self, client, task_payload):
        """GET returns created tasks, newest first."""
        first = client.post("/api/tasks", json=task_payload).json()
        second = client.post("/api/tasks", json={**task_payload, "title": "Second"}).json()
        ids = [t["id"] for t in client.get("/api/tasks").json()]
        assert ids == [second["id"], first["id"]]

    def test_toggle_task(self, client, task_payload):
        """PATCH toggles pending <-> completed."""
        task_id = client.post("/api/tasks", json=task_payload).json()["id"]

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.json()["status"] == "pending"

    def test_delete_task(self, client, task_payload):
        """DELETE removes the task."""
        task_id = client.post("/api/tasks", json=task_payload).json()["id"]
        response = client.delete(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert client.get("/api/tasks").json() == []

    def test_ids_unique_after_delete(self, client, task_payload):
        """A new task never reuses an id that is still in use."""
        a = client.post("/api/tasks", json=task_payload).json()["id"]
        b = client.post("/api/tasks", json=task_payload).json()["id"]
        client.delete(f"/api/tasks/{a}")
        c = client.post("/api/tasks", json=task_payload).json()["id"]
        assert c != b

    @pytest.mark.parametrize("method", ["patch", "delete"])
    def test_nonexistent_task(self, client, method):
        """Unknown task ids return 404."""
        response = getattr(client, method)("/api/tasks/task-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.parametrize("field,value", [
        ("title", ""),
        ("title", "   "),
        ("priority", "urgent"),
        ("dueDate", "tomorrow"),
    ])
    def test_create_task_invalid(self, client, task_payload, field, value):
        """Invalid input is rejected with 422."""
        task_payload[field] = value
        response = client.post("/api/tasks", json=task_payload)
        assert response.status_code == 422
