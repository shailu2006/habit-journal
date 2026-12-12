# Contributing

Thank you for your interest in Habit Journal.

## Development setup

1. Install Python 3.10+ and Node.js 20+.
2. Follow the setup instructions in the root [README](README.md).
3. Keep the backend virtual environment in `backend/.venv`; it is ignored by Git.
4. Install frontend dependencies from `frontend/package-lock.json` with `npm install`.

## Working on changes

- Keep changes focused and explain the reason for non-obvious implementation choices.
- Preserve the local-first design unless a change explicitly proposes a different architecture.
- Do not add telemetry, remote data transfer, or cloud storage without documenting it clearly.
- Preserve existing user data when changing database models or application startup behavior.
- For database schema changes, describe the migration and recovery implications in the pull request.
- Keep frontend and backend API contracts in sync.

## Before submitting

From `frontend/`:

```bash
npm run build
```

Run any backend tests available for the change. If tests are added, document the command needed to run them.

Check the staged changes carefully:

```bash
git status --short
git diff --check
git diff --cached --stat
```

Never stage or commit:

- SQLite databases or their WAL/SHM sidecar files.
- Personal habit or sleep records.
- JSON/CSV exports or recovery files.
- Local backup directories.
- Virtual environments, `node_modules`, build output, secrets or credentials.

## Pull requests

Include:
- What changed and why.
- How it was tested.
- Any database/schema impact.
- Screenshots for meaningful UI changes, with all personal data removed.

## Commit messages

Use short, descriptive messages, for example:

- `feat: add habit reminder settings`
- `fix: attribute sleep totals to wake-up date`
- `docs: clarify systemd service setup`
