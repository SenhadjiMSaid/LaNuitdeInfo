"""End-to-end check: a real MCP client discovers and calls every tool.

Django must be running. Then:
    python check_mcp.py                                  # launches server.py over stdio
    python check_mcp.py --url http://127.0.0.1:8001/mcp  # uses a running Streamable HTTP server
    python check_mcp.py --elicit accept                  # confirm through the confirmation dialog
    python check_mcp.py --elicit decline                 # the user refuses: nothing must be written
"""

import argparse
import asyncio
import sys
import time
from pathlib import Path

import mcp_types as types
from mcp import Client, StdioServerParameters

from api_client import MuseumAPI

HERE = Path(__file__).resolve().parent
TOOLS = ["add_achievement", "get_achievement", "list_achievements", "search_achievements"]


def show(label, result):
    if result.is_error:
        raise SystemExit(f"FAIL {label}: {result.content[0].text}")
    print(f"OK   {label}")
    return result.structured_content


def make_dialog(choice):
    async def dialog(context, params: types.ElicitRequestParams):
        print(f"     (confirmation dialog shown: {params.message.splitlines()[0]!r} -> {choice})")
        if choice == "accept":
            return types.ElicitResult(action="accept", content={"confirm": True})
        return types.ElicitResult(action="decline")
    return dialog


async def count() -> int:
    return (await MuseumAPI().list_achievements())["count"]


async def run(args):
    target = args.url or StdioServerParameters(command=sys.executable, args=[str(HERE / "server.py")])
    async with Client(target, elicitation_callback=make_dialog(args.elicit) if args.elicit else None) as client:
        tools = sorted(t.name for t in (await client.list_tools()).tools)
        assert tools == TOOLS, tools
        print(f"OK   discovered tools: {tools}")

        listed = show("list_achievements", await client.call_tool("list_achievements", {}))
        print(f"     {listed['count']} achievements, {len(listed['rooms'])} rooms, {len(listed['domains'])} domains")
        fiction = show("list_achievements (future_scenario, room-cosmos)", await client.call_tool(
            "list_achievements", {"reality_status": "future_scenario", "room_id": "room-cosmos"}))
        assert all(a["reality_status"] == "future_scenario" and a["room_id"] == "room-cosmos" for a in fiction["achievements"])
        print(f"     -> {fiction['count']} results")

        found = show("search_achievements 'lune'", await client.call_tool("search_achievements", {"query": "lune"}))
        print(f"     -> {[(a['id'], a['title']) for a in found['achievements']][:3]}")

        one = show("get_achievement ach-001", await client.call_tool("get_achievement", {"achievement_id": "ach-001"}))
        print(f"     -> {one['achievement']['title']} [{one['achievement']['reality_status']}]")

        bad = await client.call_tool("add_achievement", {"title": "X", "year": 1990, "domain": "ai", "room_id": "room-minds",
                                                         "problem": "?", "description": "?", "solution": "?",
                                                         "impact": "?", "tags": []})
        assert bad.is_error, "invalid input should be rejected"
        print("OK   invalid add_achievement rejected by input validation")
        bad = await client.call_tool("add_achievement", {**valid_args("Salle inconnue"), "room_id": "room-kitchen"})
        assert bad.is_error and "Unknown room" in bad.content[0].text, bad
        print("OK   unknown room rejected by Django, with the reason")

        title = f"Test MCP {int(time.time())}"
        before = await count()
        first = show("add_achievement (1st call)", await client.call_tool("add_achievement", valid_args(title)))
        print(f"     status: {first['status']}")
        if args.elicit == "decline":
            assert first["status"] == "cancelled", first
            assert await count() == before, "nothing must be written"
            print("OK   user declined, nothing was written")
            print("\nAll checks passed.")
            return
        if first["status"] == "confirmation_required":
            assert await count() == before, "must not write before confirmation"
            print(f"     nothing written yet (preview id {first['preview']['id']}), confirming with token")
            first = show("add_achievement (confirmed)", await client.call_tool(
                "add_achievement", {**valid_args(title), "confirmation_token": first["confirmation_token"]}))
        assert first["status"] == "created", first
        new_id = first["achievement"]["id"]
        print(f"     created id: {new_id}")

        again = show("search_achievements for the new one", await client.call_tool("search_achievements", {"query": title}))
        assert [a["id"] for a in again["achievements"]] == [new_id], again
        direct = await MuseumAPI().get_achievement(new_id)
        assert direct["achievement"]["title"] == title
        print("OK   new achievement retrievable through MCP and directly from Django")
    print("\nAll checks passed.")


def valid_args(title: str) -> dict:
    return {"title": title, "year": 2040, "domain": "ai", "room_id": "room-minds",
            "problem": "Vérifier que le serveur MCP fonctionne de bout en bout.",
            "description": "Une réalisation créée par le script de vérification MCP.",
            "solution": "Le script appelle chaque outil et vérifie les réponses.",
            "impact": "Prouve que l'outil d'ajout fonctionne réellement.",
            "tags": ["test", "MCP", "vérification"]}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--url", help="Streamable HTTP URL instead of launching over stdio.")
    p.add_argument("--elicit", choices=["accept", "decline"], help="Advertise dialog support and answer the confirmation dialog.")
    asyncio.run(run(p.parse_args()))
