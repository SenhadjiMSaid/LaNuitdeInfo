#!/usr/bin/env bash
# Builds the website (musee-2046/frontend) as static files into deploy/site/, served by asgi.py on Render.
# Run it after changing the frontend, then commit deploy/site/:  bash musee-2046/backend/MCP/deploy/build_site.sh
set -euo pipefail
DEPLOY="$(cd "$(dirname "$0")" && pwd)"
cd "$DEPLOY/../../../frontend"
# Same-origin API; MSYS_NO_PATHCONV stops Git Bash on Windows from turning "/api/mcp" into a Windows path.
MSYS_NO_PATHCONV=1 MUSEE_STATIC=1 VITE_API_URL=/api/mcp bun run build
rm -rf "$DEPLOY/site"
cp -r .output/public "$DEPLOY/site"
echo "Site built into $DEPLOY/site"
