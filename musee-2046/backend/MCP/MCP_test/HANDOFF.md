# Handoff: Musée 2046 MCP server (Nuit de l'Info 2026, challenge "IA qu'à demander")

## Context
- Project: Musée 2046, an online museum of humanity's achievements 2026–2046. Teammates build the frontend and the main Django backend.
- My part: the MCP challenge. External AI clients (Claude Desktop, MCP Inspector…) must use the museum through ≥3 MCP tools, including ≥1 write action, with clear docs. Bonus: public HTTP, security, validation, user confirmation.
- No LLM is integrated and no API key is needed: Claude is the external client.
- Rule: **don't touch shared files** (`backend/config/*`, `backend/requirements.txt`, `backend/museum/*`). Everything lives in `backend/MCP/MCP_test/`.

## Environment
- Windows 11. The user works in **cmd.exe** (not PowerShell).
- Python: conda env `main_env` = `D:\Anaconda3\envs\main_env\python.exe` (3.11). It has Django 5.2.20, DRF 3.18.3, mcp 2.3.0 (v2 SDK: `MCPServer`, not FastMCP), httpx 0.28.1. `pip check` is clean.
- Node/npx is installed (for MCP Inspector). Claude Desktop is installed, and `musee-2046` was added to its `claude_desktop_config.json` under a top-level `mcpServers` key.

## Current state: working and tested
- Data: `data/museum_database.json` is the real dataset. Top-level keys: `museum`, `domains` (15), `rooms` (8, ids `room-*`), `achievements` (55, ids `ach-001`…).
  - Achievement fields: id, title, year, domain, room_id, problem, description, solution, impact, real_world_inspiration, reality_status (`existing`/`in_development`/`future_scenario`), historical_perspective, tags, image_prompt, sources.
  - The original is never modified. Writes go to `data/runtime_database.json` (git-ignored). Delete it to reset.
- Django endpoints (POC-only settings, so the shared urls/settings stay untouched), under `/api/mcp-test/`:
  - `overview/`
  - `achievements/` (GET with filters room_id/domain/reality_status/year_from/year_to; POST, with `?dry_run=1` to validate without saving)
  - `achievements/search/?q=`
  - `achievements/<id>/`
- MCP tools (`server.py`): `list_achievements` (compact list plus rooms/domains), `search_achievements` (full records, limit), `get_achievement`, `add_achievement`.
- Confirmation for `add_achievement`: a Django dry run first. Then:
  - if the client supports elicitation, a dialog, via the SDK's `Resolve(_ask_user)` + `Elicit`, which works on both old and new (2026-07-28) protocols;
  - otherwise it returns `confirmation_required` with an HMAC token tied to the exact args, and a second call with the token writes.
- Transports: stdio (default) and `--transport http` (port 8001, `/mcp`), with DNS-rebinding protection and `--allowed-host` for tunnels.
- Optional `MCP_TEST_WRITE_TOKEN` env var: Django then requires the `X-MCP-Token` header on POST.
- Tests: 14 Django tests pass. `check_mcp.py` passes in 5 scenarios: stdio/HTTP × token/dialog accept/decline.

## Files (backend/MCP/MCP_test/)
`server.py` (MCP) · `api_client.py` (HTTPX; base URL plus the `ENDPOINTS` dict is the swap point) · `store.py` (JSON storage, the swap point for ORM) · `views.py` / `urls.py` / `serializers.py` (DRF) · `django_settings.py` / `django_urls.py` (extend the shared config) · `tests/test_api.py` · `check_mcp.py` (e2e client) · `README.md` (full user docs) · `requirements.txt` (mcp, httpx)

## How to run (cmd)
```bat
:: Window 1 (keep open)
conda activate main_env
cd C:\Users\oussa\Desktop\meusum\backend
python manage.py runserver 127.0.0.1:8000 --settings=MCP.MCP_test.django_settings
:: Window 2
conda activate main_env
cd C:\Users\oussa\Desktop\meusum\backend
python manage.py test MCP.MCP_test --settings=MCP.MCP_test.django_settings
cd MCP\MCP_test
python check_mcp.py
npx -y @modelcontextprotocol/inspector D:/Anaconda3/envs/main_env/python.exe server.py
```

## Gotchas already hit
- Plain `runserver` without `--settings=MCP.MCP_test.django_settings` → `/api/mcp-test/` 404. `/` always 404s (no home page); that's normal.
- Paths typed in the Inspector form need `/`, not `\`, because backslashes get eaten.
- The "18 unapplied migrations" warning is harmless (no DB use).
- `backend/config/__pycache__/*.pyc` are committed by a teammate: don't delete them.
- Over HTTP with the new protocol, plain `ctx.elicit()` fails (no back-channel). Use `Resolve`/`Elicit`, as now.
- In stdio mode never print to stdout (it's the protocol channel). Logs go to stderr.

## Next steps (not started)
- Integrate with the teammates' real Django models/API once ready: replace `store.py` with ORM queries or point `MUSEUM_API_BASE_URL`/`ENDPOINTS` at their API. Keep `?dry_run=1` support.
- Possible bonuses: public deployment (tunnel or host) with authentication on the MCP endpoint, more creative tools.
- Nothing is committed yet (`backend/MCP/` is untracked). Commit only when asked.

## User preferences
- Keep it simple, don't overengineer. Do only what's asked; don't add unrequested docs or sections.
- Give step-by-step cmd instructions; the user tests by hand.
