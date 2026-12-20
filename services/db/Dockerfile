# LabNotes database server - Dockerfile (CSC418 Lab Project)
# PostgreSQL 16 (Alpine). The init script runs once, on the first
# start of an empty data directory (see init.sql).
FROM postgres:16-alpine

COPY init.sql /docker-entrypoint-initdb.d/01-init.sql
