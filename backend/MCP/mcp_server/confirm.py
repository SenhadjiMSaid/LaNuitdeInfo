"""Explicit user confirmation for write tools (reused from the proof of concept).

1. If the client can show forms, a resolver validates the request with a Django dry run
   and asks the user in a dialog (Elicit). The SDK picks the right mechanism for the
   negotiated protocol version.
2. Otherwise the tool returns 'confirmation_required' with a preview and an HMAC token
   bound to the exact arguments; only a second call with that token writes.
"""

import hashlib
import hmac
import json
import secrets
from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import BaseModel, Field

from mcp.server.mcpserver import AcceptedElicitation, Context, ElicitationResult

# Per-process secret: tokens can't be forged and expire when the server restarts.
_SECRET = secrets.token_bytes(32)
NO_DIALOG = "no-dialog"


class Confirmation(BaseModel):
    confirm: bool = Field(description="Confirmer l'envoi ?")


def can_ask(ctx: Context) -> bool:
    caps = ctx.client_capabilities
    elicitation = caps.elicitation if caps is not None else None
    return elicitation is not None and not (elicitation.form is None and elicitation.url is not None)


def token_for(tool: str, payload: dict) -> str:
    canonical = json.dumps({"tool": tool, "payload": payload}, sort_keys=True, ensure_ascii=False).encode()
    return hmac.new(_SECRET, canonical, hashlib.sha256).hexdigest()[:32]


async def confirmed_write(
    *,
    tool: str,
    payload: dict,
    answer: ElicitationResult[Confirmation],
    token: str | None,
    preview: Callable[[], Awaitable[dict]],
    write: Callable[[], Awaitable[dict]],
) -> dict[str, Any]:
    """Runs `write` only once the user has confirmed, through the dialog or the token round trip."""
    cancelled = {"status": "cancelled", "message": "The user did not confirm. Nothing was sent."}
    if not isinstance(answer, AcceptedElicitation):  # dialog declined or dismissed
        return cancelled
    if isinstance(answer.data, Confirmation):  # dialog answered
        if not answer.data.confirm:
            return cancelled
    else:  # NO_DIALOG: the assistant must ask the user in the chat, then send the token back
        shown = await preview()
        expected = token_for(tool, payload)
        if not token or not hmac.compare_digest(token, expected):
            return {
                "status": "confirmation_required",
                "message": (
                    "Nothing has been sent yet. Show this preview to the user (including any possible duplicates "
                    f"and notes) and ask them to confirm. Only if they explicitly agree, call {tool} again with "
                    "exactly the same arguments plus this confirmation_token."
                    + (" (The token given did not match these arguments.)" if token else "")
                ),
                "preview": shown,
                "confirmation_token": expected,
            }
    return await write()
