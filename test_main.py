from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_create_and_get_todo():
    r = client.post("/todos", json={"title": "learn devops"})
    assert r.status_code == 201
    todo_id = r.json()["id"]
    assert client.get(f"/todos/{todo_id}").json()["title"] == "learn devops"


def test_update_and_delete_todo():
    todo_id = client.post("/todos", json={"title": "x"}).json()["id"]
    r = client.put(f"/todos/{todo_id}", json={"title": "x", "done": True})
    assert r.json()["done"] is True
    assert client.delete(f"/todos/{todo_id}").status_code == 204
    assert client.get(f"/todos/{todo_id}").status_code == 404

def test_metrics_and_request_id():
    r = client.get("/health")
    assert "x-request-id" in r.headers
    m = client.get("/metrics")
    assert m.status_code == 200
    assert "http_requests_total" in m.text