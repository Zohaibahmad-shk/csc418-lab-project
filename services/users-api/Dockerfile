# LabNotes users-api - Dockerfile (CSC418 Lab Project)
# Flask user lookup/validation service, backed by PostgreSQL.
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py entrypoint.sh ./

# Files copied into the image must be readable by the nobody user (the
# container runs as nobody, see below), but copied files can carry
# restrictive modes, so the entrypoint is made executable and everything
# under /app is made readable for all users.
RUN chmod 755 entrypoint.sh && chmod -R a+rX /app

# Run as the nobody user (uid 65534, already present in the base image).
USER nobody

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

EXPOSE 8002

ENTRYPOINT ["./entrypoint.sh"]
