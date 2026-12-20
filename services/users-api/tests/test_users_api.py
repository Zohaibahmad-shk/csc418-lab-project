"""Unit tests for the users-api microservice.

Run from services/users-api:  pytest -v
The tests use a temporary SQLite database file, so no PostgreSQL
server is needed. Database tests run against SQLite on purpose:
they verify the API logic, not the production database engine.
"""

import os
import tempfile

import pytest

from app import create_app


@pytest.fixture()
def client():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    app = create_app(f"sqlite:///{path}")
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client
    os.unlink(path)


def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "service": "users-api"}


def test_default_user_seeded(client):
    response = client.get("/api/users/zohaib")
    assert response.status_code == 200
    user = response.get_json()
    assert user["username"] == "zohaib"
    assert user["full_name"] == "Zohaib Ahmad Tariq"


def test_list_users_contains_default(client):
    users = client.get("/api/users").get_json()
    assert len(users) == 1
    assert users[0]["username"] == "zohaib"


def test_create_user(client):
    response = client.post(
        "/api/users", json={"username": "naeem", "full_name": "Muhammad Naeem"}
    )
    assert response.status_code == 201
    user = response.get_json()
    assert user["username"] == "naeem"
    assert user["full_name"] == "Muhammad Naeem"
    assert client.get("/api/users/naeem").status_code == 200


def test_create_user_missing_fields_rejected(client):
    response = client.post("/api/users", json={"username": "nofullname"})
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_create_duplicate_user_rejected(client):
    response = client.post(
        "/api/users", json={"username": "zohaib", "full_name": "Someone Else"}
    )
    assert response.status_code == 400
    assert "already exists" in response.get_json()["error"]


def test_unknown_user_returns_404(client):
    assert client.get("/api/users/doesnotexist").status_code == 404


def test_metrics_endpoint(client):
    pytest.importorskip("prometheus_client")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert b"http_requests_total" in response.data
