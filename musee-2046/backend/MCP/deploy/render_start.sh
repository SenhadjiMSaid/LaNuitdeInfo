#!/usr/bin/env bash
# Render start command (from the repo root):  bash musee-2046/backend/MCP/deploy/render_start.sh
# Rebuilds the SQLite database from the JSON catalogue, then serves Django + MCP on $PORT.
set -euo pipefail
cd "$(dirname "$0")/../.."   # backend/

export DJANGO_SETTINGS_MODULE=MCP.django_settings
# Render gives the public hostname; Django and the MCP server only answer to it (and to localhost).
export DJANGO_ALLOWED_HOSTS="127.0.0.1,localhost,${RENDER_EXTERNAL_HOSTNAME:?set by Render}${EXTRA_ALLOWED_HOSTS:+,$EXTRA_ALLOWED_HOSTS}"

python manage.py migrate --noinput
python manage.py load_museum
# Staff account for moderation, from DJANGO_SUPERUSER_USERNAME / DJANGO_SUPERUSER_PASSWORD (optional).
if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ]; then
  python manage.py createsuperuser --noinput --email "${DJANGO_SUPERUSER_EMAIL:-admin@example.com}" 2>/dev/null || true
fi

export FORWARDED_ALLOW_IPS="*"   # Render's proxy sets X-Forwarded-Proto/For
exec uvicorn MCP.deploy.asgi:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --timeout-keep-alive 75
