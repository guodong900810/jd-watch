#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ -x .venv/bin/python && -f .env ]] || { echo '请先运行 bash install.sh'; exit 1; }
[[ "$PWD" =~ ^/[a-zA-Z0-9_./-]+$ ]] || { echo '请使用不含空格的英文路径'; exit 1; }
sudo tee /etc/systemd/system/jd-watch.service >/dev/null <<UNIT
[Unit]
Description=JD Watch
After=network-online.target
[Service]
User=$(id -un)
WorkingDirectory=$PWD
ExecStart=$PWD/.venv/bin/python -u server.py
Restart=always
RestartSec=10
UMask=0077
NoNewPrivileges=yes
[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable jd-watch.service
sudo systemctl restart jd-watch.service
sudo systemctl status --no-pager jd-watch.service
