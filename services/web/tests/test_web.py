"""Unit tests for the web frontend microservice.

Run from services/web:  pytest -v
The downstream services (notes-api, users-api) are replaced with
unittest.mock, so no other service needs to be running. These tests
verify the web service's own logic: page rendering, author validation
through users-api, and note creation/deletion through notes-api.
"""

from unittest.mock import MagicMock, patch

import pytest

from app import create_app


@pytest.fixture()
def client():
    app = create_app(
        notes_api_url="http://notes-api:8001", users_api_url="http://users-api:8002"
    )
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def _mock_response(status=200, json_data=None):
    response = MagicMock()
    response.status_code = status
    response.json.return_value = json_data if json_data is not None else {}
    return response


def test_index_renders_notes(client):
    notes = [{"id": 1, "title": "Hello", "content": "World", "author": "zohaib"}]
    with patch("app.requests.get", return_value=_mock_response(200, notes)):
        response = client.get("/")
    assert response.status_code == 200
    assert b"Hello" in response.data
    assert b"World" in response.data
    assert b"zohaib" in response.data


def test_index_empty_when_notes_api_down(client):
    import requests

    with patch("app.requests.get", side_effect=requests.RequestException("down")):
        response = client.get("/")
    assert response.status_code == 200
    assert b"No notes yet" in response.data


def test_add_note_validates_author_then_creates(client):
    with (
        patch(
            "app.requests.get",
            return_value=_mock_response(
                200, {"username": "zohaib", "full_name": "Zohaib Ahmad Tariq"}
            ),
        ),
        patch("app.requests.post", return_value=_mock_response(201, {})) as mock_post,
    ):
        response = client.post(
            "/add",
            data={"title": "Test", "content": "Body", "author": "zohaib"},
        )
    assert response.status_code == 302  # redirect back to the list
    mock_post.assert_called_once()
    _, kwargs = mock_post.call_args
    assert kwargs["json"] == {"title": "Test", "content": "Body", "author": "zohaib"}


def test_add_note_unknown_author_shows_error(client):
    with patch("app.requests.get", return_value=_mock_response(404, {})):
        response = client.post(
            "/add",
            data={"title": "Test", "content": "Body", "author": "ghost"},
        )
    assert response.status_code == 200
    assert b"Unknown user" in response.data
    assert b"ghost" in response.data


def test_add_note_missing_fields_shows_error(client):
    response = client.post("/add", data={"title": "", "content": "", "author": "zohaib"})
    assert response.status_code == 200
    assert b"both required" in response.data


def test_delete_note_calls_api(client):
    with patch("app.requests.delete", return_value=_mock_response(200, {})) as mock_delete:
        response = client.post("/delete/3")
    assert response.status_code == 302
    mock_delete.assert_called_once_with("http://notes-api:8001/api/notes/3", timeout=5)


def test_health_all_up(client):
    with patch("app.requests.get", return_value=_mock_response(200, {"status": "ok"})):
        response = client.get("/health")
    data = response.get_json()
    assert response.status_code == 200
    assert data["status"] == "ok"
    assert data["notes-api"] == "ok"
    assert data["users-api"] == "ok"


def test_health_degraded_when_downstream_down(client):
    import requests

    with patch("app.requests.get", side_effect=requests.RequestException("down")):
        response = client.get("/health")
    data = response.get_json()
    assert data["status"] == "degraded"
    assert data["notes-api"] == "unreachable"
    assert data["users-api"] == "unreachable"


def test_metrics_endpoint(client):
    pytest.importorskip("prometheus_client")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert b"http_requests_total" in response.data
