-- CareerPilot AI PostgreSQL 18 initialization script
-- Runs on first container initialization via /docker-entrypoint-initdb.d/init.sql.
-- Ensures an isolated *_test database exists alongside the primary dev database.

SELECT 'CREATE DATABASE careerpilot_test'
WHERE NOT EXISTS (
    SELECT FROM pg_database WHERE datname = 'careerpilot_test'
)\gexec
