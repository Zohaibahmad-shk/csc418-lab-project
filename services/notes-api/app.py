"""LabNotes notes-api microservice (CSC418 Lab Project).

REST API for notes, backed by PostgreSQL. The web frontend and the
users-api are separate services; this service only owns the notes table.

Routes:
    GET    /api/notes            list all notes (newest first)
    POST   /api/notes            create a note (JSON: title, content, author)
    DELETE /api/notes/<id>       delete a note
    GET    /health               liveness check (runs SELECT 1 on the database)
    GET    /metrics              Prometheus metrics (only when prometheus-client
                                 is installed; otherwise the route is absent)
"""

import os
import time

from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text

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

db = SQLAlchemy()


class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    content = db.Column(db.Text, nullable=False)
    author = db.Column(db.String(80), nullable=False, default="zohaib")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "author": self.author,
        }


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


def create_app(database_uri=None):
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        database_uri
        or os.environ.get("DATABASE_URL")
        or "postgresql://labnotes:labproject123@localhost:5432/labnotes"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    _init_metrics(app)

    @app.route("/api/notes", methods=["GET"])
    def list_notes():
        notes = Note.query.order_by(Note.id.desc()).all()
        return jsonify([note.to_dict() for note in notes])

    @app.route("/api/notes", methods=["POST"])
    def create_note():
        data = request.get_json(silent=True) or {}
        title = str(data.get("title", "")).strip()
        content = str(data.get("content", "")).strip()
        author = str(data.get("author", "zohaib")).strip() or "zohaib"
        if not title or not content:
            return jsonify({"error": "title and content are required"}), 400
        note = Note(title=title, content=content, author=author)
        db.session.add(note)
        db.session.commit()
        return jsonify(note.to_dict()), 201

    @app.route("/api/notes/<int:note_id>", methods=["DELETE"])
    def delete_note(note_id):
        note = Note.query.get_or_404(note_id)
        db.session.delete(note)
        db.session.commit()
        return jsonify({"deleted": note_id})

    @app.route("/health")
    def health():
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ok", "service": "notes-api"})

    with app.app_context():
        db.create_all()
    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=8001)
