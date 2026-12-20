#!/bin/sh
# LabNotes web frontend entrypoint.
#
# This service keeps no state of its own: it calls notes-api and
# users-api over HTTP. Their addresses come from the NOTES_API_URL and
# USERS_API_URL environment variables (Kubernetes Service DNS names).
set -e

# Start the application server (app factory, so gunicorn calls create_app()).
exec python -m gunicorn --bind 0.0.0.0:5000 --workers 2 "app:create_app()"
