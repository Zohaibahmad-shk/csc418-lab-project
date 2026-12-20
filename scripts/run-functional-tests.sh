#!/bin/bash
# LabNotes functional-test runner (CSC418 Lab Project).
#
# Starts Postgres + the three services + Selenium Chrome in Docker,
# waits for the web UI to answer, runs the Selenium tests, then tears
# everything down. Called by the Jenkins pipeline (Functional Testing
# stage) and runnable by hand from the repository root.
#
# Environment (all optional):
#   WEB_IMAGE, NOTES_IMAGE, USERS_IMAGE - Docker images to test
#   PYTEST_PYTHON - python executable used to run pytest
#   WEB_PORT - published port of the web service on the host
set -e

WEB_IMAGE="${WEB_IMAGE:-labnotes-web:test}"
NOTES_IMAGE="${NOTES_IMAGE:-labnotes-api:test}"
USERS_IMAGE="${USERS_IMAGE:-labnotes-users:test}"
PYTEST_PYTHON="${PYTEST_PYTHON:-python3}"
WEB_PORT="${WEB_PORT:-15000}"
NETWORK="labproject-test"
DB_PASSWORD="labproject123"

cleanup() {
  echo "Tearing down functional-test containers..."
  docker rm -f labproject-test-selenium labproject-test-web \
    labproject-test-notes labproject-test-users labproject-test-db 2>/dev/null || true
  docker network rm "$NETWORK" 2>/dev/null || true
}
trap cleanup EXIT

docker rm -f labproject-test-selenium labproject-test-web \
  labproject-test-notes labproject-test-users labproject-test-db 2>/dev/null || true
docker network create "$NETWORK" 2>/dev/null || true

echo "Starting Postgres..."
docker run -d --name labproject-test-db --network "$NETWORK" \
  -e POSTGRES_USER=labnotes -e POSTGRES_PASSWORD="$DB_PASSWORD" \
  -e POSTGRES_DB=labnotes postgres:16-alpine

echo "Waiting for Postgres..."
for _ in $(seq 1 30); do
  docker exec labproject-test-db pg_isready -U labnotes >/dev/null 2>&1 && break
  sleep 2
done

echo "Starting notes-api and users-api..."
docker run -d --name labproject-test-notes --network "$NETWORK" \
  -e DB_HOST=labproject-test-db -e DB_PASSWORD="$DB_PASSWORD" "$NOTES_IMAGE"
docker run -d --name labproject-test-users --network "$NETWORK" \
  -e DB_HOST=labproject-test-db -e DB_PASSWORD="$DB_PASSWORD" "$USERS_IMAGE"

echo "Starting web frontend on port $WEB_PORT..."
docker run -d --name labproject-test-web --network "$NETWORK" \
  -p "$WEB_PORT:5000" \
  -e NOTES_API_URL=http://labproject-test-notes:8001 \
  -e USERS_API_URL=http://labproject-test-users:8002 \
  "$WEB_IMAGE"

echo "Waiting for the web service to answer..."
# /health answers HTTP 200 even when a downstream service is down
# (status "degraded"), so wait until it reports "ok" — both APIs
# reachable — before running the tests against it.
for _ in $(seq 1 30); do
  curl -sf "http://localhost:$WEB_PORT/health" | grep -q '"status":"ok"' && break
  sleep 2
done
curl -sf "http://localhost:$WEB_PORT/health"

echo "Starting Selenium Chrome..."
docker run -d --name labproject-test-selenium --network "$NETWORK" \
  -p 4444:4444 selenium/standalone-chrome:latest

echo "Waiting for Selenium to answer..."
for _ in $(seq 1 30); do
  curl -sf "http://localhost:4444/wd/hub/status" >/dev/null 2>&1 && break
  sleep 2
done

echo "Running Selenium functional tests..."
mkdir -p test-results
APP_URL=http://labproject-test-web:5000 \
SELENIUM_REMOTE_URL=http://localhost:4444/wd/hub \
"$PYTEST_PYTHON" -m pytest tests/test_functional.py -v \
  --junitxml=test-results/functional-junit.xml
