#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m playwright install --with-deps chromium --only-shell
if [[ ! -f .env ]]; then
  sed "s/^ADMIN_PASSWORD=$/ADMIN_PASSWORD=$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')/" .env.example > .env
fi
echo '请查看 .env 中的随机密码，配置通知，然后执行 bash service.sh'
