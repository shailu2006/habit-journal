# Architecture

## Overview

Habit Journal is a local-first web application split into a browser frontend and a local API backend.

```text
Browser
  |
  | http://127.0.0.1:5500
  v
Vite development server
  |
  | /api proxy
  v
FastAPI / Uvicorn
  |
  v
SQLAlchemy
  |
  v
SQLite: backend/storage/habit_tracker.db
```

## Frontend

The frontend is a React + TypeScript application built and served by Vite. Recharts is used for data visualisation and Lucide React supplies icons. The development server is configured for loopback access on port 5500 and proxies API requests to port 8001.

## Backend

The backend uses FastAPI, Uvicorn, SQLAlchemy 2.x and Pydantic. It exposes the application API and persists records to a local SQLite database.

Backend dependencies are declared in `backend/requirements.txt`.

## Persistence

The database file is located at `backend/storage/habit_tracker.db`. The application data includes habits, habit schedules, habit sessions and sleep sessions.

Database files are runtime user data and must not be version-controlled. SQLite WAL and SHM sidecar files must also remain local.

## Sleep date semantics

A sleep session is credited to its end date (wake-up date). Night sleep and naps ending on the same calendar date are combined for daily totals. The dashboard and 14-day chart should apply the same attribution rule.

## Runtime services

On the maintainer's Linux machine, systemd manages separate backend and frontend services. See [LINUX_SYSTEMD.md](LINUX_SYSTEMD.md) for machine-specific installation guidance.

## Design boundaries

The application is intended for local personal use. The current project does not provide authentication, cloud synchronisation or a remote multi-user deployment model. Avoid binding the local development services to external network interfaces without adding suitable security controls.