# LabNotes web frontend - Dockerfile (CSC418 Lab Project)
# Flask UI + API gateway. Talks to notes-api and users-api over HTTP.
FROM python:3.12-slim

# APP_VERSION is shown in the page badge. The pipeline builds v2 with a
# different value to demonstrate a rolling update.
ARG APP_VERSION=v1
ENV APP_VERSION=${APP_VERSION}

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py entrypoint.sh ./
COPY templates ./templates

# Files copied into the image must be readable by the nobody user (the
# container runs as nobody, see below), but copied files can carry
# restrictive modes, so the entrypoint is made executable and everything
# under /app is made readable for all users.
RUN chmod 755 entrypoint.sh && chmod -R a+rX /app

# Run as the nobody user (uid 65534, already present in the base image).
USER nobody

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

EXPOSE 5000

ENTRYPOINT ["./entrypoint.sh"]
