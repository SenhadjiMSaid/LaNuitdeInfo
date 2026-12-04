# Musée 2046 — MCP server ("IA qu'à demander")

External AI assistants (Claude Desktop, MCP Inspector, any MCP client) explore the museum and
act on it through 8 MCP tools. The MCP server only talks to the Django REST API (HTTPX); Django
owns the data, the validation and the moderation. No LLM or API key is needed: the assistant is
the client.

```
AI client ──MCP (stdio | Streamable HTTP)──> mcp_server/server.py ──HTTPX──> Django /api/mcp/ ──> SQLite
```

| Folder | Content |
|---|---|
| `museum_api/` | Django app: models, migrations, serializers (validation), services (search, graph, visits, activities, contributions), views, admin, tests |
| `mcp_server/` | MCP server (`server.py`), typed schemas, confirmation flow, HTTPX client, end-to-end check |
| `data/museum_database.json` | Original dataset, only read. `data/mcp.sqlite3` is the app's own database (git-ignored) |
| `MCP_test/` | The earlier proof of concept, kept separate and unchanged |

## Run it (cmd)

```bat
:: Once
conda activate main_env
cd C:\Users\oussa\Desktop\meusum\backend
python manage.py migrate --settings=MCP.django_settings
python manage.py load_museum --settings=MCP.django_settings
python manage.py createsuperuser --settings=MCP.django_settings

:: Window 1: Django (keep open)
python manage.py runserver 127.0.0.1:8000 --settings=MCP.django_settings

:: Window 2: tests, then the MCP server
python manage.py test MCP.museum_api --settings=MCP.django_settings
cd MCP\mcp_server
python check_mcp.py
python check_mcp.py --elicit accept
npx -y @modelcontextprotocol/inspector D:/Anaconda3/envs/main_env/python.exe server.py
```

Over HTTP: `python server.py --transport http` serves `http://127.0.0.1:8001/mcp`
(`python check_mcp.py --url http://127.0.0.1:8001/mcp` to test it).

Claude Desktop (`claude_desktop_config.json`):
```json
{"mcpServers": {"musee-2046": {
  "command": "D:/Anaconda3/envs/main_env/python.exe",
  "args": ["C:/Users/oussa/Desktop/meusum/backend/MCP/mcp_server/server.py"]}}}
```

Moderation: log in at `http://127.0.0.1:8000/admin/`, open *Achievement proposals* or
*Evidence contributions*, select items, then the *Approve* or *Reject* action.

`check_mcp.py` creates a test visit, a test activity, and (unless declined) one pending proposal
and one pending contribution named "Test MCP…": reject them in the admin.

## The 8 tools

| Tool | Kind | What it does |
|---|---|---|
| `search_achievements` | read | Keywords (accent-insensitive, ranked: title > tags > texts) + tags, domains, rooms, years, reality statuses; pagination, sort, facets |
| `get_achievement` | read | Full record (problem, solution, impact, inspiration, sources, reality status) + related achievements with the reason for each link |
| `compare_achievements` | read | 2–6 achievements as table rows (null when the dataset has no value), common points, graph relations, factual notes |
| `explore_connections` | read | Knowledge graph: nodes, typed edges with explanation and evidence, filters, traversal from a center |
| `create_personalized_visit` | write | Itinerary from interests, time, audience, level, domains; ordered stops with durations and reasons; share link + edit key |
| `create_educational_activity` | write | Quiz written by the assistant, validated by Django (grounded in achievements and their sources); share link + edit key |
| `propose_achievement` | write, confirmed | Proposal in the museum schema; validation, duplicate detection, preview, user confirmation; stored **pending** |
| `contribute_evidence` | write, confirmed | Reference, correction, update or reality-status change on an achievement; original kept apart; stored **pending** |

Every tool has typed input and output schemas (`mcp_server/schemas.py`).

**Confirmation.** For the two confirmed tools, the server first runs a Django dry run. If the
client supports forms, a dialog shows the preview; otherwise the tool returns
`confirmation_required` with the preview and a token bound to the exact arguments, and only a
second call with that token writes. Declining stores nothing.

**Knowledge graph.** Built from the dataset, deterministically, in memory (no graph database).
`explicit` edges: `shared_tag`, `shared_source` (same source site), `timeline` (next in time in
the same domain), `same_domain`, `same_room` (the last two are dense, so not shown by default).
`inferred` edges: `shared_theme`, when a tag of one achievement appears as a phrase in another's
text. Explanations state what the data shows, never a scientific dependency.

**Reality status.** `existing` (sourced fact), `in_development` (real research, imagined outcome),
`future_scenario` (fiction) is kept everywhere: each card has `reality_status`, `reality_label`
and `is_imagined`, and comparisons, visits and quizzes flag imagined content. A proposal can only
be `existing` with sources; a status change needs supporting sources.

## REST API (`/api/mcp/`)

Errors: `{"error": "...", "fields": {...}}`. Creating endpoints accept `?dry_run=1`
(validate and preview, save nothing). List parameters accept `a,b` or repeated keys.

| Method | Path | Access |
|---|---|---|
| GET | `overview/` · `achievements/` · `achievements/<id>/` · `achievements/compare/?ids=` · `graph/` | public |
| POST | `visits/` · `activities/` · `proposals/` · `achievements/<id>/contributions/` | service token or logged-in user |
| GET | `visits/<uuid>/` · `activities/<uuid>/` · `proposals/<uuid>/` · `contributions/<uuid>/` | public (unguessable id) |
| PATCH, DELETE | `visits/<uuid>/` · `visits/<uuid>/stops/<id>/` | `X-Edit-Key` |
| POST | `visits/<uuid>/stops/` · `visits/<uuid>/reorder/` (`{"stop_ids": [...]}`) | `X-Edit-Key` |
| PUT, DELETE | `activities/<uuid>/` · GET `?include_answers=1` | `X-Edit-Key` |
| POST | `activities/<uuid>/submit/` (`{"answers": [{"question_id", "selected": [i]}]}`) → score | public |
| GET | `proposals/?status=` · `contributions/?status=` | staff |
| POST | `proposals/<uuid>/approve|reject/` · `contributions/<uuid>/approve|reject/` | staff |

The responses are shaped for the future frontend: exhibition cards (`card`), comparison rows,
editable itineraries (stop ids, positions, durations), graph nodes/edges with a legend
(`relation_types`), quizzes without answers for players plus a scoring endpoint, and `share_url`
links built from `MUSEUM_FRONTEND_URL`.

## Security

- **Writes need authentication.** The MCP server sends `Authorization: Bearer <MUSEUM_API_TOKEN>`.
  Set the same value for Django and the MCP server (the default `dev-museum-token` only works
  with `DEBUG`). The service token can never moderate or publish: only staff accounts can.
- **Nothing AI-generated is published automatically.** Proposals and contributions stay `pending`
  until staff approve them; an approved contribution is refused if the achievement changed since.
- **Validation everywhere:** ids, years 2026–2046, domains, rooms, lengths, URLs (http/https),
  duplicate tags and sources, quiz grounding; HTML and instruction-like text ("ignore previous
  instructions"…) are refused. Pending user content is never returned by the read tools, and
  the server instructions tell assistants that returned texts are data, not instructions.
- **Duplicates:** exact titles are refused (409); similar achievements or pending proposals are
  listed in the preview; identical pending submissions are refused.
- **Rate limits:** writes are limited to 60/hour per visitor IP (`MUSEUM_WRITE_RATE`) and to
  1000/hour for the MCP service as a whole (`MUSEUM_SERVICE_WRITE_RATE`).
- **HTTP transport:** DNS-rebinding protection (only localhost and `--allowed-host` names), and
  `--auth-token` (or `MCP_HTTP_TOKEN`) requires a bearer token. Use both for a public deployment.
- Timeouts (`MUSEUM_API_TIMEOUT`, 15 s) and API errors become readable tool errors.

## Integration with the team's backend

- Settings and URLs extend the shared config without modifying it (`django_settings.py`,
  `django_urls.py`). The team's API (`/api/...`) keeps its permissions and error format next to
  `/api/mcp/`. To merge: add `"MCP.museum_api"` to `INSTALLED_APPS`, copy the MCP settings
  (authentication classes, throttle rates, exception handler, `MUSEUM_*`), and include
  `MCP.museum_api.urls` under `api/mcp/` in `config/urls.py`.
- If the team's `museum` app gets its own achievement models, point the services at them
  (`services/catalog.py` is the only place that reads published achievements) or point
  `MUSEUM_API_BASE_URL` / `ENDPOINTS` in `mcp_server/api_client.py` at their API.
- DocAgent / Info ou intox: plug checkers into `services/verification.py`. Their reports are
  stored on proposals and contributions for moderators; they never approve anything.
- Reload the dataset: `python manage.py load_museum --settings=MCP.django_settings` adds missing
  records; `--refresh` overwrites existing ones with the file's version.
