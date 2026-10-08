#!/usr/bin/env bash
set -euo pipefail
app_dir=${1:?APP_DIR required}
app_user=${2:?service user required}
[[ "$app_dir" =~ ^/[a-zA-Z0-9/_-]+$ && "$app_dir" != / ]]
[[ "$app_user" =~ ^[a-zA-Z0-9_-]+$ ]]
id "$app_user" >/dev/null
test -x /usr/bin/node
test -x /usr/bin/python3.12
mkdir -p "$app_dir/frontend/releases" "$app_dir/backend/data" "$app_dir/backend/local_uploads"
if [ ! -x "$app_dir/backend/.venv/bin/python" ] || ! "$app_dir/backend/.venv/bin/python" -c 'import sys; assert sys.version_info[:2] == (3,12)' 2>/dev/null; then
  if [ -d "$app_dir/backend/.venv" ]; then mv "$app_dir/backend/.venv" "$app_dir/backend/.venv-backup-$(date +%s)"; fi
  /usr/bin/python3.12 -m venv "$app_dir/backend/.venv"
fi
if [ ! -f "$app_dir/.env" ] && [ -f "$app_dir/backend/.env" ]; then
  install -m 600 "$app_dir/backend/.env" "$app_dir/.env"
fi
test -f "$app_dir/.env" || { echo "Configure $app_dir/.env before setup" >&2; exit 1; }
chmod 600 "$app_dir/.env"
frontend_unit=$(mktemp)
backend_unit=$(mktemp)
trap 'rm -f "$frontend_unit" "$backend_unit"' EXIT
cat > "$frontend_unit" <<EOF
[Unit]
Description=Printeze Shop Next.js standalone frontend
After=network.target printeze-shop-backend.service
Wants=printeze-shop-backend.service
ConditionPathExists=$app_dir/frontend/current/server.js

[Service]
Type=simple
User=$app_user
WorkingDirectory=$app_dir/frontend/current
Environment=NODE_ENV=production
Environment=NEXT_TELEMETRY_DISABLED=1
Environment=HOSTNAME=127.0.0.1
Environment=PORT=3000
ExecStart=/usr/bin/node $app_dir/frontend/current/server.js
Restart=on-failure
RestartSec=5
TimeoutStopSec=30
NoNewPrivileges=true
PrivateTmp=true
UMask=0027

[Install]
WantedBy=multi-user.target
EOF
cat > "$backend_unit" <<EOF
[Unit]
Description=Printeze Shop FastAPI backend
After=network.target

[Service]
Type=simple
User=$app_user
WorkingDirectory=$app_dir/backend
EnvironmentFile=$app_dir/.env
ExecStart=$app_dir/backend/.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
Restart=on-failure
RestartSec=5
TimeoutStopSec=30
NoNewPrivileges=true
PrivateTmp=true
UMask=0027

[Install]
WantedBy=multi-user.target
EOF
sudo -n install -m 644 "$frontend_unit" /etc/systemd/system/printeze-shop-frontend.service
sudo -n install -m 644 "$backend_unit" /etc/systemd/system/printeze-shop-backend.service
sudo -n systemd-analyze verify /etc/systemd/system/printeze-shop-{frontend,backend}.service
sudo -n systemctl daemon-reload
sudo -n systemctl enable printeze-shop-frontend.service printeze-shop-backend.service
echo 'Services installed and enabled; deployment starts them after runtime files and migrations are ready.'
