"""MCP server for Musée 2046 ("Museum of Humanity").

It exposes four tools that call the Django REST API through HTTPX:
  - list_achievements   (read)  compact list with filters, plus rooms and domains
  - search_achievements (read)  keyword search, full records
  - get_achievement     (read)  one full record
  - add_achievement     (write) only after the user confirms

Run it:
  python server.py                       # stdio, for Claude Desktop / MCP Inspector
  python server.py --transport http      # Streamable HTTP on http://127.0.0.1:8001/mcp
"""

import argparse
import hashlib
import hmac
import json
import logging
import secrets
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field

from mcp.server import MCPServer
from mcp.server.mcpserver import AcceptedElicitation, Context, Elicit, ElicitationResult, Resolve
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations

from api_client import MuseumAPI, MuseumAPIError

logger = logging.getLogger("musee2046.mcp")
api = MuseumAPI()

server = MCPServer(
    name="musee-2046",
    title="Musée 2046 – Museum of Humanity",
    version="0.3.0",
    instructions=(
        "Tools for Musée 2046, a museum that looks back from 2046 on twenty years of achievements (2026-2046). "
        "Content is in French. Achievements are grouped into rooms (room_id, e.g. 'room-health', 'room-cosmos') "
        "and domains (e.g. 'ai', 'space', 'energy'); list_achievements returns all room and domain ids. "
        "Each achievement has a reality_status: 'existing' (real fact), 'in_development' (ongoing research, "
        "the outcome is imagined) or 'future_scenario' (fiction). Always make clear to the user which entries "
        "are imagined: they are not facts or predictions. "
        "Use list_achievements to browse, search_achievements to find by keyword, get_achievement for details, "
        "and add_achievement only when the user asks to add one. Never add an achievement without the user's "
        "explicit confirmation."
    ),
)

RealityStatus = Literal["existing", "in_development", "future_scenario"]
RoomId = Annotated[str, Field(pattern=r"^[a-z0-9-]{2,30}$", description="Room id, e.g. 'room-health', 'room-cosmos'. See list_achievements.")]
DomainId = Annotated[str, Field(pattern=r"^[a-z0-9-]{2,30}$", description="Domain id, e.g. 'ai', 'space', 'energy'. See list_achievements.")]
Year = Annotated[int, Field(ge=2026, le=2046)]


def _text(min_length: int, max_length: int, description: str):
    return Annotated[str, Field(min_length=min_length, max_length=max_length, description=description)]


# Fields of a new achievement (same constraints as the Django serializer).
Title = _text(3, 80, "Short title, in French.")
Problem = _text(10, 300, "The problem it answers, in French.")
Description = _text(10, 300, "What happened, in French.")
Solution = _text(10, 300, "How it works, in French.")
Impact = _text(10, 300, "Its impact on humanity, in French.")
Inspiration = _text(0, 250, "Real projects or research that inspired it.")
Perspective = _text(0, 250, "A sentence looking back from 2046, in French.")
ImagePrompt = _text(0, 250, "Description of an illustration, without text or logos.")
Tags = Annotated[list[Annotated[str, Field(min_length=2, max_length=30)]], Field(min_length=1, max_length=5, description="1 to 5 keywords, in French.")]
Sources = Annotated[list[Annotated[str, Field(pattern=r"^https?://", max_length=300)]], Field(max_length=5, description="Source URLs. Required (at least one) when reality_status is 'existing'.")]

# Per-process secret: confirmation tokens can't be guessed and stop working when the server restarts.
_TOKEN_SECRET = secrets.token_bytes(32)
NO_DIALOG = "no-dialog"
STATUS_LABELS = {"existing": "réel", "in_development": "en développement", "future_scenario": "scénario imaginé"}


def _confirmation_token(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()
    return hmac.new(_TOKEN_SECRET, canonical, hashlib.sha256).hexdigest()[:24]


async def _call(coro) -> dict:
    """Turns API errors into ToolErrors, whose message the AI client sees."""
    try:
        return await coro
    except MuseumAPIError as exc:
        raise ToolError(str(exc)) from exc


def _payload(**fields) -> dict:
    return {k: ([x.strip() for x in v] if isinstance(v, list) else v.strip() if isinstance(v, str) else v)
            for k, v in fields.items()}


async def _validate(payload: dict) -> dict:
    """Django-side validation (room, domain, duplicate title...) without saving. Returns the would-be record."""
    return (await _call(api.create_achievement(payload, dry_run=True)))["achievement"]


class Confirmation(BaseModel):
    confirm: bool = Field(description="Ajouter cette réalisation au musée ?")


def _preview_text(a: dict) -> str:
    return (
        "Ajouter cette réalisation au Musée 2046 ?\n\n"
        f"{a['id']} – {a['title']} ({a['year']})\n"
        f"Salle : {a['room_id']} · Domaine : {a['domain']} · Statut : {STATUS_LABELS[a['reality_status']]}\n"
        f"Problème : {a['problem']}\nDescription : {a['description']}\n"
        f"Solution : {a['solution']}\nImpact : {a['impact']}\nTags : {', '.join(a['tags'])}"
    )


async def _ask_user(
    title: str, year: int, domain: str, room_id: str, problem: str, description: str, solution: str,
    impact: str, tags: list[str], reality_status: str, real_world_inspiration: str,
    historical_perspective: str, image_prompt: str, sources: list[str], ctx: Context,
) -> Elicit[Confirmation] | str:
    """Resolver run by the SDK before add_achievement's body.

    If the client can show forms, it validates the achievement and asks the user through a
    confirmation dialog; the SDK picks the right mechanism for the negotiated protocol.
    Otherwise it returns NO_DIALOG and the tool falls back to the confirmation token.
    """
    caps = ctx.client_capabilities
    elicitation = caps.elicitation if caps is not None else None
    if elicitation is None or (elicitation.form is None and elicitation.url is not None):
        return NO_DIALOG
    preview = await _validate(_payload(
        title=title, year=year, domain=domain, room_id=room_id, problem=problem, description=description,
        solution=solution, impact=impact, tags=tags, reality_status=reality_status,
        real_world_inspiration=real_world_inspiration, historical_perspective=historical_perspective,
        image_prompt=image_prompt, sources=sources))
    return Elicit(_preview_text(preview), Confirmation)


READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)


@server.tool(title="List achievements", annotations=READ_ONLY)
async def list_achievements(
    room_id: Annotated[RoomId | None, Field(description="Only this room.")] = None,
    domain: Annotated[DomainId | None, Field(description="Only this domain.")] = None,
    reality_status: Annotated[RealityStatus | None, Field(description="Only real facts ('existing'), ongoing research ('in_development') or fiction ('future_scenario').")] = None,
    year_from: Annotated[Year | None, Field(description="Earliest year (inclusive).")] = None,
    year_to: Annotated[Year | None, Field(description="Latest year (inclusive).")] = None,
) -> dict[str, Any]:
    """List the museum's achievements (compact: id, title, year, domain, room, reality_status, tags), sorted by year.

    Also returns the museum description and disclaimer, the rooms and the domains with their ids.
    Use get_achievement for an achievement's full text.
    """
    overview = await _call(api.get_overview())
    data = await _call(api.list_achievements(room_id=room_id, domain=domain, reality_status=reality_status,
                                              year_from=year_from, year_to=year_to))
    return {**overview, **data}


@server.tool(title="Search achievements", annotations=READ_ONLY)
async def search_achievements(
    query: Annotated[str, Field(min_length=2, max_length=100, description="Keywords, French works best (e.g. 'lune', 'vaccin', 'énergie'). Case and accents are ignored; every word must match.")],
    room_id: Annotated[RoomId | None, Field(description="Restrict to one room.")] = None,
    domain: Annotated[DomainId | None, Field(description="Restrict to one domain.")] = None,
    reality_status: Annotated[RealityStatus | None, Field(description="Restrict to one reality status.")] = None,
    limit: Annotated[int, Field(ge=1, le=20, description="Maximum number of results.")] = 10,
) -> dict[str, Any]:
    """Search achievements by keywords across title, texts, tags, year, room and domain. Returns full records."""
    data = await _call(api.search_achievements(query, room_id=room_id, domain=domain, reality_status=reality_status))
    return {**data, "achievements": data["achievements"][:limit], "truncated": data["count"] > limit}


@server.tool(title="Get an achievement", annotations=READ_ONLY)
async def get_achievement(
    achievement_id: Annotated[str, Field(pattern=r"^[a-z0-9-]{2,30}$", description="Achievement id, e.g. 'ach-001'.")],
) -> dict[str, Any]:
    """Get the full record of one achievement: problem, description, solution, impact, inspiration, sources..."""
    return await _call(api.get_achievement(achievement_id))


@server.tool(
    title="Add an achievement",
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False),
)
async def add_achievement(
    title: Title,
    year: Annotated[Year, Field(description="Year of the achievement, 2026 to 2046.")],
    domain: DomainId,
    room_id: RoomId,
    problem: Problem,
    description: Description,
    solution: Solution,
    impact: Impact,
    tags: Tags,
    user_answer: Annotated[ElicitationResult[Confirmation], Resolve(_ask_user)],
    reality_status: Annotated[RealityStatus, Field(description="'future_scenario' (default, imagined), 'in_development' or 'existing' (real fact, needs sources).")] = "future_scenario",
    real_world_inspiration: Inspiration = "",
    historical_perspective: Perspective = "",
    image_prompt: ImagePrompt = "",
    sources: Sources = [],  # noqa: B006 - pydantic copies defaults
    confirmation_token: Annotated[str | None, Field(description="Leave empty on the first call. Only pass the token returned by the previous call AFTER the user has explicitly confirmed.")] = None,
) -> dict[str, Any]:
    """Add a new achievement to the museum. This writes data, so it needs the user's confirmation.

    The server first validates the achievement and asks the user to confirm. If the client
    can show a confirmation dialog, that dialog is used. Otherwise the first call returns
    status 'confirmation_required' with a preview and a confirmation_token: show the
    preview to the user, ask them, and only if they say yes call add_achievement again
    with exactly the same arguments plus that confirmation_token.
    """
    payload = _payload(
        title=title, year=year, domain=domain, room_id=room_id, problem=problem, description=description,
        solution=solution, impact=impact, tags=tags, reality_status=reality_status,
        real_world_inspiration=real_world_inspiration, historical_perspective=historical_perspective,
        image_prompt=image_prompt, sources=sources)
    cancelled = {"status": "cancelled", "message": "The user did not confirm. Nothing was added."}

    if not isinstance(user_answer, AcceptedElicitation):  # dialog declined or dismissed
        return cancelled
    if isinstance(user_answer.data, Confirmation):  # dialog answered
        if not user_answer.data.confirm:
            return cancelled
    else:  # NO_DIALOG: the AI client must ask the user in the chat, then send the token back
        preview = await _validate(payload)
        expected = _confirmation_token(payload)
        if not confirmation_token or not hmac.compare_digest(confirmation_token, expected):
            return {
                "status": "confirmation_required",
                "message": (
                    "Nothing has been added yet. Show this preview to the user and ask them to confirm. "
                    "Only if they explicitly agree, call add_achievement again with the same arguments "
                    "and this confirmation_token."
                    + (" (The token given did not match these arguments.)" if confirmation_token else "")
                ),
                "preview": preview,
                "confirmation_token": expected,
            }

    created = (await _call(api.create_achievement(payload)))["achievement"]
    logger.info("Achievement added: %s", created["id"])
    return {"status": "created", "achievement": created}


def main() -> None:
    parser = argparse.ArgumentParser(description="Musée 2046 MCP server.")
    parser.add_argument("--transport", choices=["stdio", "http"], default="stdio")
    parser.add_argument("--host", default="127.0.0.1", help="HTTP only. Keep 127.0.0.1 unless deploying behind a proxy.")
    parser.add_argument("--port", type=int, default=8001, help="HTTP only.")
    parser.add_argument("--allowed-host", action="append", default=[], metavar="HOST",
                        help="HTTP only. Public hostname to accept besides localhost, e.g. a tunnel's "
                             "'abc.trycloudflare.com'. Repeatable.")
    args = parser.parse_args()

    # Logs go to stderr: in stdio mode, stdout is reserved for the MCP protocol.
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)

    if args.transport == "stdio":
        server.run("stdio")
    else:
        # DNS rebinding protection: only these Host/Origin headers are accepted.
        hosts = ["127.0.0.1:*", "localhost:*", "[::1]:*", *args.allowed_host]
        security = TransportSecuritySettings(
            allowed_hosts=hosts,
            allowed_origins=[f"http://{h}" for h in hosts[:3]] + [f"https://{h}" for h in args.allowed_host],
        )
        server.run("streamable-http", host=args.host, port=args.port, streamable_http_path="/mcp",
                   transport_security=security)


if __name__ == "__main__":
    main()
