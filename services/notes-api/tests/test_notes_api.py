"""Unit tests for the notes-api microservice.

Run from services/notes-api:  pytest -v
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
    assert response.get_json() == {"status": "ok", "service": "notes-api"}


def test_list_notes_empty(client):
    response = client.get("/api/notes")
    assert response.status_code == 200
    assert response.get_json() == []


def test_create_note(client):
    response = client.post(
        "/api/notes",
        json={"title": "Lab test note", "content": "Created by pytest", "author": "zohaib"},
    )
    assert response.status_code == 201
    note = response.get_json()
    assert note["id"] == 1
    assert note["title"] == "Lab test note"
    assert note["content"] == "Created by pytest"
    assert note["author"] == "zohaib"


def test_create_note_default_author(client):
    response = client.post(
        "/api/notes", json={"title": "No author", "content": "Author defaults to zohaib"}
    )
    assert response.status_code == 201
    assert response.get_json()["author"] == "zohaib"


def test_create_note_missing_title_rejected(client):
    response = client.post("/api/notes", json={"content": "No title here"})
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_create_note_missing_content_rejected(client):
    response = client.post("/api/notes", json={"title": "No content here"})
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_list_notes_after_create(client):
    client.post("/api/notes", json={"title": "First", "content": "One"})
    client.post("/api/notes", json={"title": "Second", "content": "Two"})
    response = client.get("/api/notes")
    notes = response.get_json()
    assert len(notes) == 2
    assert notes[0]["title"] == "Second"  # newest first
    assert notes[1]["title"] == "First"


def test_delete_note(client):
    client.post("/api/notes", json={"title": "To delete", "content": "Bye"})
    response = client.delete("/api/notes/1")
    assert response.status_code == 200
    assert response.get_json() == {"deleted": 1}
    assert client.get("/api/notes").get_json() == []


def test_delete_missing_note_returns_404(client):
    assert client.delete("/api/notes/99").status_code == 404


def test_metrics_endpoint(client):
    pytest.importorskip("prometheus_client")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert b"http_requests_total" in response.data
