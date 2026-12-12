# Development guide

## Project directories

- `backend/`: FastAPI application.
- `frontend/`: React + TypeScript + Vite application.
- `docs/`: project and operational documentation.

## Backend setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
./run.sh
```

Backend dependencies currently include FastAPI, Uvicorn, SQLAlchemy and Pydantic. The application API is served on the configured local backend port, 8001.

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

The frontend development server is configured for port 5500. Use the committed package lock file to keep dependency resolution reproducible.

## Build

```bash
cd frontend
npm run build
```

## Local services

For the Linux systemd setup, use [LINUX_SYSTEMD.md](LINUX_SYSTEMD.md).

## Data safety during development

The local database is user data. Do not delete or replace it when pulling code changes. Before any database schema change:

1. Take a verified SQLite backup.
2. Document the schema change and migration behavior.
3. Ensure existing records remain readable.
4. Test the change against a copy of the database, not the only live copy.

Never commit database files, exports, backup archives or personal records.