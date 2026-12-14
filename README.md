# Habit Journal

A local-first personal habit and sleep journal. The application uses a React + TypeScript frontend, a FastAPI backend, and SQLite for local data storage.

> **Privacy by design:** the application is intended to run on your own computer. Habit and sleep records are stored in the backend's local SQLite database. Do not commit your database, exports, backups, credentials, or other personal data to this public repository.

## Features

- Track habit sessions with timestamps and relevant measurements such as duration and repetitions.
- Record night sleep and naps as start/end intervals.
- Track a daily eye-care checklist with eight fixed exercises and date-based completion history.
- Review eye-care consistency in daily, monthly and annual weekly charts; any completed exercise counts as a completed day.
- Maintain habits and daily frequency settings.
- View a daily dashboard and session history.
- Review weekly and monthly habit and sleep trends (7 days and 12 months).
- Export records as JSON or CSV and create SQLite backups.
- Edit sleep records to correct dates and times.
- Light and dark themes, with the theme preference stored in browser local storage.

### Sleep reporting

Sleep is credited to the date the session ends (the wake-up date), not the date it starts. Night sleep and naps ending on the same date are combined for daily totals. The dashboard and 14-day chart use this same rule. The chart compares daily total sleep with an 8-hour target.

## Technology

- Frontend: React, TypeScript, Vite, Recharts and Lucide React.
- Backend: Python, FastAPI, SQLAlchemy and SQLite.
- API server: Uvicorn.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the high-level design.

## Requirements

- Python 3.10 or newer.
- Node.js and npm (Node.js 20 or newer is recommended).

## Run locally

The configured local ports are **5500** for the frontend and **8001** for the backend.

### 1. Backend

```bash
cd backend

# Create and activate a virtual environment if you do not already have one.
python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
./run.sh
```

The API is available at [http://127.0.0.1:8001](http://127.0.0.1:8001). Interactive API documentation is at [http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs).

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open [http://127.0.0.1:5500](http://127.0.0.1:5500).

The Vite development server is configured to use port 5500 and proxy API requests to the backend on port 8001. It is configured to fail rather than silently select a different port if 5500 is occupied.

### Production build check

From the frontend directory:

```bash
npm run build
```

## Run automatically on Linux with systemd

The project can be run as two systemd services so the backend and frontend start automatically with Linux. This is an optional, machine-specific deployment method.

**Start/enable the backend and restart the frontend:**

```bash
sudo systemctl enable --now habit-tracker-backend.service
sudo systemctl restart habit-tracker-frontend.service
systemctl status habit-tracker-frontend.service --no-pager
```

Service unit examples and installation instructions are in [docs/LINUX_SYSTEMD.md](docs/LINUX_SYSTEMD.md). The example units must be adapted to the local username, project path, and Node.js installation before installation. Do not copy machine-specific absolute paths from another computer without checking them.

Useful service commands:

```bash
sudo systemctl status habit-tracker-backend.service --no-pager
sudo systemctl status habit-tracker-frontend.service --no-pager
sudo journalctl -u habit-tracker-backend.service -n 100 --no-pager
sudo journalctl -u habit-tracker-frontend.service -n 100 --no-pager
sudo systemctl restart habit-tracker-backend.service
sudo systemctl restart habit-tracker-frontend.service
```

## Data location, backups and recovery

The SQLite database is stored at:

```text
backend/storage/habit_tracker.db
```

Keep this file when updating application source code. Do not replace it with a database from a source archive or another installation.

The application includes export and backup capabilities. For the separate hourly local backup arrangement, see [docs/BACKUPS.md](docs/BACKUPS.md). The backup directory should remain outside the Git working tree.

## Repository layout

```text
habit-journal/
├── backend/              # FastAPI application and requirements
├── frontend/             # React + TypeScript + Vite application
├── docs/                 # Architecture, operations and recovery guides
├── .gitignore
└── README.md
```

## Security and privacy

- This repository is public. Never commit personal databases, database sidecar files, exports, backup files, credentials, tokens, or environment files.
- The application is designed for local use. Do not expose the development servers to an untrusted network without first implementing appropriate authentication and security controls.
- The systemd examples run the services as an unprivileged user; systemd itself uses sudo for service management.
- Review changes to `.gitignore` before staging files.

## Current scope and limitations

- No user authentication or cloud synchronisation is included.
- The frontend development server and local API are intended for loopback/local use.
- Habit schedule records support flexible/fixed/hybrid-capable representations in the API model; the current UI uses a flexible default for newly created habits. A dedicated schedule editor and slot-aware adherence reporting remain future enhancements.
- Sleep entries represent actual recorded intervals; planned sleep windows are not automatically counted as completed sleep.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development and contribution workflow.

## License

No license has been selected yet. Until a license is added, the repository is publicly viewable, but reuse and redistribution are not automatically granted.