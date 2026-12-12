# Habit Journal – Local Run Guide

The frontend uses port **5500** and the backend uses port **8001**.

## 1. Backend terminal
```bash
cd backend
./run.sh
```

## 2. Frontend terminal
```bash
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5500

API documentation: http://127.0.0.1:8001/docs

Keep your existing `backend/storage/habit_tracker.db` when updating source files if it contains your personal records. Do not overwrite it with a database from an older archive.

Sleep reporting fix: a sleep session is attributed to the date it ends (wake-up date). Night sleep and naps are summed by that date for both the dashboard and sleep chart.
