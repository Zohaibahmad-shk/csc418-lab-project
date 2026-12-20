"""LabNotes web frontend microservice (CSC418 Lab Project).

Serves the notes UI and talks to the other two microservices over HTTP:
  - notes-api (GET/POST/DELETE /api/notes) for all note data
  - users-api (GET /api/users/<username>) to validate a note's author
    before the note is created

This service stores nothing itself; every note read or write goes
through notes-api, and every author check goes through users-api.

Routes:
    GET    /                  notes page (fetched from notes-api)
    POST   /add                validate author via users-api, then create
                              the note via notes-api
    POST   /delete/<id>       delete a note via notes-api
    GET    /health            checks both downstream services
    GET    /metrics           Prometheus metrics (only when prometheus-client
                              is installed; otherwise the route is absent)
"""

import os
import time

import requests
from flask import Flask, jsonify, redirect, render_template, request, url_for

try:
    from prometheus_client import (
        CONTENT_TYPE_LATEST,
        Counter,
        Histogram,
        generate_latest,
    )

    _METRICS_AVAILABLE = True
except ImportError:  # pragma: no cover - metrics are optional locally
    _METRICS_AVAILABLE = False

# Metric objects, created once per process by _init_metrics().
_REQUESTS_TOTAL = None
_REQUEST_DURATION = None


def _init_metrics(app):
    """Expose /metrics and count/time every request (Prometheus).

    The metric objects are created once per process (module-level
    singletons): create_app() is called once per test, and registering
    the same metric names twice raises DuplicatedTimeseries.
    """
    if not _METRICS_AVAILABLE:
        return

    global _REQUESTS_TOTAL, _REQUEST_DURATION
    if _REQUESTS_TOTAL is None:
        _REQUESTS_TOTAL = Counter(
            "http_requests", "Total HTTP requests", ["method", "endpoint", "status"]
        )
        _REQUEST_DURATION = Histogram(
            "http_request_duration_seconds",
            "HTTP request duration in seconds",
            ["method", "endpoint"],
        )
    requests_total = _REQUESTS_TOTAL
    request_duration = _REQUEST_DURATION

    @app.before_request
    def _before_request():
        request._metrics_start = time.time()

    @app.after_request
    def _after_request(response):
        try:
            duration = time.time() - request._metrics_start
            endpoint = request.url_rule.rule if request.url_rule else request.path
            requests_total.labels(request.method, endpoint, response.status_code).inc()
            request_duration.labels(request.method, endpoint).observe(duration)
        except Exception:
            pass
        return response

    @app.route("/metrics")
    def metrics():
        return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


def create_app(notes_api_url=None, users_api_url=None):
    app = Flask(__name__)
    notes_url = notes_api_url or os.environ.get("NOTES_API_URL", "http://localhost:8001")
    users_url = users_api_url or os.environ.get("USERS_API_URL", "http://localhost:8002")
    platform = os.environ.get("PLATFORM_LABEL", "Local Development")
    version = os.environ.get("APP_VERSION", "v1")
    _init_metrics(app)

    def _fetch_notes():
        try:
            response = requests.get(f"{notes_url}/api/notes", timeout=5)
            if response.status_code == 200:
                return response.json()
        except requests.RequestException:
            pass
        return []

    @app.route("/")
    def index():
        return render_template(
            "index.html",
            notes=_fetch_notes(),
            platform=platform,
            version=version,
            error=None,
        )

    @app.route("/add", methods=["POST"])
    def add_note():
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        author = request.form.get("author", "zohaib").strip() or "zohaib"
        if not title or not content:
            return render_template(
                "index.html",
                notes=_fetch_notes(),
                platform=platform,
                version=version,
                error="Title and content are both required.",
            )
        # The author must exist in users-api before a note is created.
        try:
            user_response = requests.get(f"{users_url}/api/users/{author}", timeout=5)
            author_known = user_response.status_code == 200
        except requests.RequestException:
            author_known = False
        if not author_known:
            return render_template(
                "index.html",
                notes=_fetch_notes(),
                platform=platform,
                version=version,
                error=f"Unknown user '{author}'. The author must exist in users-api first.",
            )
        try:
            requests.post(
                f"{notes_url}/api/notes",
                json={"title": title, "content": content, "author": author},
                timeout=5,
            )
        except requests.RequestException:
            pass
        return redirect(url_for("index"))

    @app.route("/delete/<int:note_id>", methods=["POST"])
    def delete_note(note_id):
        try:
            requests.delete(f"{notes_url}/api/notes/{note_id}", timeout=5)
        except requests.RequestException:
            pass
        return redirect(url_for("index"))

    @app.route("/health")
    def health():
        status = {
            "status": "ok",
            "service": "web",
            "version": version,
            "notes-api": "unknown",
            "users-api": "unknown",
        }
        for name, url in (("notes-api", notes_url), ("users-api", users_url)):
            try:
                response = requests.get(f"{url}/health", timeout=3)
                status[name] = "ok" if response.status_code == 200 else "error"
            except requests.RequestException:
                status[name] = "unreachable"
        if "unreachable" in status.values() or "error" in status.values():
            status["status"] = "degraded"
        return jsonify(status)

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5000)
