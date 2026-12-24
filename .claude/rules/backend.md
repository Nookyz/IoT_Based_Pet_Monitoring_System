---
paths:
  - "backend/**"
  - "docs/api/**"
---

# Backend

FastAPI, Pydantic, SQLAlchemy 2, Alembic, PostgreSQL 16. Contract: `docs/api/backend-v1.md`.

- PEP 8, type hints, lines up to 160 characters (Ruff and Black).
- Thin routes in `app/api/v1/`, logic in `app/services/`, database access separate. All paths under `/api/v1/`.
- A schema change needs an Alembic migration.
- `POST /internal/events` checks the 1 MiB snapshot limit only after the upload is received, so it must never be
  reachable from outside the Docker network.
- Snapshots live in the `snapshots` volume (`SNAPSHOTS_DIR`) and are served only with the admin token. Deleting a camera
  deletes its events and snapshots; nothing else deletes them yet.
- Tests use SQLite. Pagination and time filters have never been checked on PostgreSQL.
