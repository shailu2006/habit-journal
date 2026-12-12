# Linux startup services (systemd)

This guide documents the optional systemd setup used to start Habit Journal automatically on Linux.

The maintainer's setup uses two units:

- `habit-tracker-backend.service`
- `habit-tracker-frontend.service`

The backend starts the FastAPI application. The frontend starts the Vite development server and is ordered after the backend.

> **Machine-specific configuration:** the original units use absolute paths for the Linux username, project directory and Node.js installation. Adapt every path and username for your machine. Do not blindly install the examples from this public repository.

## 1. Confirm paths

Find the project directory:

```bash
pwd
```

Find Node and npm:

```bash
which node
which npm
node --version
npm --version
```

The frontend service must use the Node.js installation that contains the npm executable and can access the project's installed dependencies.

## 2. Backend unit

Create the unit:

```bash
sudo nano /etc/systemd/system/habit-tracker-backend.service
```

Example template (replace `YOUR_USER` and the project path):

```ini
[Unit]
Description=Habit Journal Backend
After=network.target

[Service]
Type=simple
User=YOUR_USER
WorkingDirectory=/home/YOUR_USER/Projects/habit-tracker/backend
ExecStart=/home/YOUR_USER/Projects/habit-tracker/backend/run.sh
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

Ensure `backend/run.sh` is executable and uses the intended virtual environment.

## 3. Frontend unit

Create the unit:

```bash
sudo nano /etc/systemd/system/habit-tracker-frontend.service
```

Example template (replace the user, project path and Node.js path):

```ini
[Unit]
Description=Habit Journal Frontend
After=network.target habit-tracker-backend.service

[Service]
Type=simple
User=YOUR_USER
WorkingDirectory=/home/YOUR_USER/Projects/habit-tracker/frontend
Environment="PATH=/path/to/node/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/path/to/node/bin/npm run dev
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

For example, a Node installation managed by nvm may live under `~/.nvm/versions/node/<version>/bin`. Use the actual path reported by your system. systemd does not automatically load interactive shell startup files, so explicitly configuring the executable path is important.

## 4. Enable and start

After creating or editing the unit files:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now habit-tracker-backend.service
sudo systemctl enable --now habit-tracker-frontend.service
```

The maintainer's usual manual operation commands are:

```bash
sudo systemctl enable --now habit-tracker-backend.service
sudo systemctl restart habit-tracker-frontend.service
systemctl status habit-tracker-frontend.service --no-pager
```

The backend enable/start command configures it to start at boot and starts it immediately. Restarting the frontend restarts its current process; it does not by itself enable frontend startup at boot. To enable frontend startup at boot, use the `enable --now` command above.

## 5. Check status and logs

```bash
systemctl status habit-tracker-backend.service --no-pager
systemctl status habit-tracker-frontend.service --no-pager

sudo journalctl -u habit-tracker-backend.service -n 100 --no-pager
sudo journalctl -u habit-tracker-frontend.service -n 100 --no-pager
```

Follow logs live:

```bash
sudo journalctl -u habit-tracker-backend.service -f
sudo journalctl -u habit-tracker-frontend.service -f
```

## 6. Restart after code changes

```bash
sudo systemctl restart habit-tracker-backend.service
sudo systemctl restart habit-tracker-frontend.service
```

## 7. Stop or disable

```bash
sudo systemctl stop habit-tracker-frontend.service
sudo systemctl stop habit-tracker-backend.service

sudo systemctl disable habit-tracker-frontend.service
sudo systemctl disable habit-tracker-backend.service
```

## Operational note

The frontend unit runs `npm run dev`, which is the Vite development server, not a production web server. This setup is suitable for the maintainer's local workstation workflow. A production deployment should use a built frontend and an appropriately configured static web server.