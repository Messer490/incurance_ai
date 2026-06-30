# Backend

FastAPI backend foundation for the insurance legal assistant.

## Run In Docker

From the repository root:

```bash
docker compose up --build
```

## Health Check

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "ok",
  "service": "insurance-ai-assistant-backend"
}
```

## Migrations

Alembic is configured but no domain models or migrations exist yet.

From inside the backend container:

```bash
alembic current
```

Future milestones should add models first, then generate migrations.
