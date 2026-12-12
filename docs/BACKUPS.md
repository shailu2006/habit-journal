# Database backup and recovery

Habit Journal stores personal records in a local SQLite database:

```text
backend/storage/habit_tracker.db
```

## Important data-safety rules

- Keep the database outside version control.
- Do not overwrite the live database when updating application source code.
- Do not copy only the main database file while SQLite is actively writing if you need a consistent backup. Use SQLite's online backup API or stop the backend cleanly before making a filesystem copy.
- Keep backups outside the project directory.
- Periodically test that a backup can be opened and restored.

## Hourly local backup arrangement

The maintainer's ParrotOS setup uses a Python script at:

```text
~/habit-journal-backups/backup_habit_journal.py
```

It uses Python's SQLite backup API to create timestamped database copies in:

```text
~/habit-journal-backups/
```

The script performs an SQLite integrity check and retains up to 168 database backup files (approximately seven days of hourly backups). A cron entry schedules it at minute zero of each hour.

Example cron entry (adjust the home path for your Linux user):

```cron
0 * * * * /usr/bin/python3 /home/YOUR_USER/habit-journal-backups/backup_habit_journal.py
```

The backup directory and script are deliberately outside the Git repository. Do not move personal database backups into the public project.

Check backups and logs:

```bash
ls -lht ~/habit-journal-backups/*.db
tail -20 ~/habit-journal-backups/backup.log
crontab -l
```

This is a same-computer backup. It protects against many application-level mistakes, but not physical disk failure. For stronger protection, maintain an additional copy on an external drive or secure cloud backup.

## Restore

Before restoring, stop the backend service so it cannot write to the database:

```bash
sudo systemctl stop habit-tracker-backend.service
```

Make a separate copy of the current database before replacing anything. Then restore a known-good backup to `backend/storage/habit_tracker.db`, preserving ownership and permissions for the service user.

After restoring, check the database integrity:

```bash
python3 - <<'PY'
import sqlite3
from pathlib import Path

db = Path("backend/storage/habit_tracker.db")
with sqlite3.connect(db) as conn:
    print(conn.execute("PRAGMA integrity_check").fetchone()[0])
PY
```

Start the backend again:

```bash
sudo systemctl start habit-tracker-backend.service
```

Do not perform a restore until you have identified the correct backup and preserved the current database.