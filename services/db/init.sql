-- LabNotes database schema (CSC418 Lab Project).
-- Runs once, on the first start of an empty Postgres data directory.
-- The services also call db.create_all() at start-up, so this script is
-- a safety net and a readable record of the schema.
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(80) NOT NULL UNIQUE,
    full_name VARCHAR(120) NOT NULL
);

CREATE TABLE IF NOT EXISTS note (
    id SERIAL PRIMARY KEY,
    title VARCHAR(120) NOT NULL,
    content TEXT NOT NULL,
    author VARCHAR(80) NOT NULL DEFAULT 'zohaib'
);

INSERT INTO users (username, full_name)
VALUES ('zohaib', 'Zohaib Ahmad Tariq')
ON CONFLICT (username) DO NOTHING;
