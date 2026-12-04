# Musée 2046 – MCP server ("IA qu'à demander")

This server lets an external AI assistant (Claude Desktop, MCP Inspector, Cursor…) browse, search and
add achievements in the museum through natural language. It is **isolated**: it changes no shared
project file, and serves `data/museum_database.json` through its own Django endpoints.

```
Claude / Inspector ──MCP (stdio or Streamable HTTP)──► server.py ──HTTPX──► Django /api/mcp-test/ ──► store.py ──► data/runtime_database.json
```

| File | Role |
|---|---|
| `server.py` | MCP server (official Python SDK, `mcp==2.3.0`): the tools, confirmation logic, transports |
| `api_client.py` | HTTPX client: **the only place that knows the API's URLs** |
| `views.py`, `urls.py`, `serializers.py` | Django REST endpoints (DRF) with input validation |
| `store.py` | JSON storage (original data + runtime copy) |
| `django_settings.py`, `django_urls.py` | Settings that extend `config.settings` without editing it |
| `data/museum_database.json` | The museum's dataset (55 achievements, 8 rooms, 15 domains). Never modified. |
| `data/runtime_database.json` | Created on first use, receives the additions (git-ignored). Delete it to reset. |
| `tests/test_api.py` | Django tests for the endpoints |
| `check_mcp.py` | End-to-end check: a real MCP client calls every tool |

## The tools

| Tool | Kind | What it does |
|---|---|---|
| `list_achievements` | read | Compact list (id, title, year, domain, room, reality_status, tags) sorted by year, with optional filters `room_id`, `domain`, `reality_status`, `year_from`, `year_to`. Also returns the museum description, disclaimer, rooms and domains. |
| `search_achievements` | read | Keyword search (case- and accent-insensitive) over titles, texts, tags, year, room and domain names. Full records. |
| `get_achievement` | read | Full record of one achievement (`ach-001`…) |
| `add_achievement` | **write** | Adds an achievement **after the user confirms** |

**Reality status.** Each achievement is `existing` (real fact), `in_development` (ongoing research, imagined outcome) or `future_scenario` (fiction). The server instructions tell the AI to always say which entries are imagined. New achievements default to `future_scenario`, and an `existing` one must cite at least one source URL.

**Confirmation before adding.** `add_achievement` first validates the data with Django (dry run, nothing is saved), then:
* if the client can show forms (MCP *elicitation*, e.g. MCP Inspector), the user gets an "Ajouter cette réalisation ?" dialog;
* otherwise it returns `status: confirmation_required` with a preview and a `confirmation_token`. The AI must show the preview, ask the user, and call again with the token. The token is an HMAC of the exact arguments with a per-process secret: it can't be invented, and it doesn't work if the arguments were changed after the preview.

**Validation** runs on both layers. The MCP tool schemas carry types, lengths, the year range 2026–2046 and the allowed statuses. Django re-checks everything, plus that the room and domain exist, that the title isn't already used, and that sources are valid URLs. New ids follow the dataset (`ach-056`, `ach-057`…).

## REST endpoints (under `http://127.0.0.1:8000/api/mcp-test/`)

| Method | Path | |
|---|---|---|
| GET | `overview/` | museum, rooms, domains |
| GET | `achievements/?room_id=&domain=&reality_status=&year_from=&year_to=` | compact list |
| GET | `achievements/search/?q=lune` | search, full records |
| GET | `achievements/ach-001/` | one achievement |
| POST | `achievements/` (`?dry_run=1` to validate only) | add one |

## Commands (cmd.exe)

`main_env` already has every dependency (Django 5.2.20, DRF 3.18.3, mcp 2.3.0, httpx 0.28.1). On another machine: `pip install -r backend/requirements.txt -r backend/MCP/MCP_test/requirements.txt`.

**Window 1: Django** (leave it open)
```bat
conda activate main_env
cd C:\Users\oussa\Desktop\meusum\backend
python manage.py runserver 127.0.0.1:8000 --settings=MCP.MCP_test.django_settings
```
The `--settings` part is required: without it `/api/mcp-test/` returns 404. Check http://127.0.0.1:8000/api/mcp-test/achievements/ (`"count": 55`).

**Window 2: tests**
```bat
conda activate main_env
cd C:\Users\oussa\Desktop\meusum\backend
python manage.py test MCP.MCP_test --settings=MCP.MCP_test.django_settings
cd MCP\MCP_test
python check_mcp.py
python check_mcp.py --elicit accept
```

**Optional: Streamable HTTP server** (for remote clients)
```bat
cd C:\Users\oussa\Desktop\meusum\backend\MCP\MCP_test
python server.py --transport http --port 8001
:: in another window:
python check_mcp.py --url http://127.0.0.1:8001/mcp --elicit decline
```

**Reset the data**: `del C:\Users\oussa\Desktop\meusum\backend\MCP\MCP_test\data\runtime_database.json`

## Test with MCP Inspector

With Django running, from Window 2:
```bat
cd C:\Users\oussa\Desktop\meusum\backend\MCP\MCP_test
npx -y @modelcontextprotocol/inspector D:/Anaconda3/envs/main_env/python.exe server.py
```
(If you type paths in the Inspector's form, use `/`, not `\`.)

1. Open the URL it prints and click **Connect**.
2. Click **Tools → List Tools**: you should see 4 tools.
3. Run `list_achievements`: 55 achievements, 8 rooms and 15 domains. Try `reality_status = existing`.
4. Run `search_achievements` with `query = lune`.
5. Run `get_achievement` with `achievement_id = ach-001`.
6. Run `add_achievement` with e.g. `title = La forêt verticale de Lagos`, `year = 2037`, `domain = cities`, `room_id = room-cities`, a sentence each for `problem`, `description`, `solution` and `impact`, and `tags = ["ville", "arbres", "chaleur"]`. Tick `confirm` in the dialog. The result is `status: created` with id `ach-056`.
7. Search `lagos`: the new achievement is found.

## Connect Claude Desktop (stdio)

Settings → Developer → **Edit Config** (newer versions: Settings → Desktop app → Manage) opens `claude_desktop_config.json`.
Add at the top level (next to the existing keys):

```json
"mcpServers": {
  "musee-2046": {
    "command": "D:\\Anaconda3\\envs\\main_env\\python.exe",
    "args": ["C:\\Users\\oussa\\Desktop\\meusum\\backend\\MCP\\MCP_test\\server.py"],
    "env": { "MUSEUM_API_BASE_URL": "http://127.0.0.1:8000/api/mcp-test/" }
  }
}
```
Fully quit Claude Desktop (tray icon → Quit), start Django, reopen Claude. Check in **"+" → Connectors**. Logs: `%APPDATA%\Claude\logs\mcp-server-musee-2046.log`.

### Things to ask Claude
* « Quelles salles y a-t-il au Musée 2046, et combien de réalisations dans chacune ? »
* « Quelles réalisations sont réelles (existing) ? Donne leurs sources. »
* « Cherche ce qui concerne la Lune » / « …les océans » / « …l'énergie »
* « Que s'est-il passé entre 2040 et 2045 dans la salle Cosmos ? »
* « Raconte-moi ach-001 en détail. »
* « Ajoute une réalisation : en 2039, des architectes de Lagos construisent une forêt verticale qui rafraîchit un quartier. Salle Villes et liens, domaine villes. » Claude should show a preview and ask before adding.
* Negative tests: an achievement in 1990 or in a "room-kitchen" (rejected with the reason); an `existing` one without sources (rejected); answering "non" to the preview (nothing added).

## Remote access (Streamable HTTP)

`server.py --transport http` serves `/mcp` on 127.0.0.1 with DNS rebinding protection. To expose it through a tunnel
(e.g. `cloudflared tunnel --url http://127.0.0.1:8001`), whitelist the public hostname:
```bat
python server.py --transport http --port 8001 --allowed-host abc-xyz.trycloudflare.com
```
then add `https://abc-xyz.trycloudflare.com/mcp` as a custom connector in Claude. ⚠️ The MCP endpoint has no authentication yet: only do this for a short demo.
You can also set `MCP_TEST_WRITE_TOKEN` (same value for Django and the MCP server) so Django refuses writes that don't come from the MCP server.

## Switching to the real Django models later

1. Replace the functions in `store.py` with ORM queries (the views keep working), **or** point `MUSEUM_API_BASE_URL` at your teammates' API and adjust `ENDPOINTS` in `api_client.py`.
2. A real POST endpoint should support `?dry_run=1` (validate without saving), or drop the dry run in `server.py`.
3. The tools and the confirmation logic stay the same.
