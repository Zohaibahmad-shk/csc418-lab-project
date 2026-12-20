"""LabNotes users-api microservice (CSC418 Lab Project).

User lookup and validation service, backed by the same PostgreSQL
server as notes-api (it owns the users table). The web frontend calls
this service to validate a note's author before creating the note,
which is what makes the three services genuinely interdependent.

Routes:
    GET    /api/users               list all users
    GET    /api/users/<username>    look up one user (404 when unknown)
    POST   /api/users               create a user (JSON: username, full_name)
    GET    /health                  liveness check (runs SELECT 1 on the database)
    GET    /metrics                 Prometheus metrics (only when prometheus-client
                                    is installed; otherwise the route is absent)
"""

import os
import time

from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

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


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False, unique=True)
    full_name = db.Column(db.String(120), nullable=False)

    def to_dict(self):
        return {"id": self.id, "username": self.username, "full_name": self.full_name}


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

    @app.route("/api/users", methods=["GET"])
    def list_users():
        users = User.query.order_by(User.id).all()
        return jsonify([user.to_dict() for user in users])

    @app.route("/api/users/<username>", methods=["GET"])
    def get_user(username):
        user = User.query.filter_by(username=username).first_or_404()
        return jsonify(user.to_dict())

    @app.route("/api/users", methods=["POST"])
    def create_user():
        data = request.get_json(silent=True) or {}
        username = str(data.get("username", "")).strip()
        full_name = str(data.get("full_name", "")).strip()
        if not username or not full_name:
            return jsonify({"error": "username and full_name are required"}), 400
        user = User(username=username, full_name=full_name)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return jsonify({"error": f"username '{username}' already exists"}), 400
        return jsonify(user.to_dict()), 201

    @app.route("/health")
    def health():
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ok", "service": "users-api"})

    with app.app_context():
        db.create_all()
        # Seed the default user (the project owner) on first start.
        if User.query.filter_by(username="zohaib").first() is None:
            db.session.add(User(username="zohaib", full_name="Zohaib Ahmad Tariq"))
            db.session.commit()
    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=8002)
