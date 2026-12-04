"""End-to-end check: a real MCP client discovers and calls all eight tools.

Django must be running (see README.md). Then, from this folder:
    python check_mcp.py                                  # launches server.py over stdio
    python check_mcp.py --url http://127.0.0.1:8001/mcp  # uses a running Streamable HTTP server
    python check_mcp.py --elicit accept                  # confirm writes through the dialog
    python check_mcp.py --elicit decline                 # the user refuses: nothing must be stored
It creates one visit and one activity, and (unless declined) one pending proposal and one
pending contribution, marked "Test MCP". Reject them in the Django admin afterwards.
"""

import argparse
import asyncio
import sys
import time
from pathlib import Path

import httpx
import mcp_types as types
from mcp import Client, StdioServerParameters

HERE = Path(__file__).resolve().parent
TOOLS = sorted(["search_achievements", "get_achievement", "compare_achievements", "create_personalized_visit",
                "explore_connections", "create_educational_activity", "propose_achievement", "contribute_evidence"])


def ok(label, result):
    if result.is_error:
        raise SystemExit(f"FAIL {label}: {result.content[0].text}")
    print(f"OK   {label}")
    return result.structured_content


def refused(label, result, expected_text=""):
    assert result.is_error, f"{label} should have been refused"
    message = result.content[0].text
    assert expected_text in message, message
    print(f"OK   {label} -> refused: {message[:110]}")


def make_dialog(choice):
    async def dialog(context, params: types.ElicitRequestParams):
        print(f"     (dialog: {params.message.splitlines()[0][:70]!r} -> {choice})")
        if choice == "accept":
            return types.ElicitResult(action="accept", content={"confirm": True})
        return types.ElicitResult(action="decline")
    return dialog


async def confirmed(client, tool, args, mode):
    """Calls a write tool the way an assistant must: preview, user confirmation, then write."""
    first = ok(f"{tool} (1st call)", await client.call_tool(tool, args))
    if mode == "decline":
        assert first["status"] == "cancelled", first
        print("     user declined: nothing stored")
        return first
    if first["status"] == "confirmation_required":
        assert first["preview"] and first["confirmation_token"]
        forged = await client.call_tool(tool, {**args, "confirmation_token": "0" * 32})
        assert ok(f"{tool} (forged token)", forged)["status"] == "confirmation_required"
        print("     preview shown, user says yes -> calling again with the token")
        first = ok(f"{tool} (confirmed)", await client.call_tool(tool, {**args, "confirmation_token": first["confirmation_token"]}))
    assert first["status"] == "submitted", first
    return first


async def run(args):
    target = args.url or StdioServerParameters(command=sys.executable, args=[str(HERE / "server.py")])
    stamp = int(time.time())
    async with Client(target, elicitation_callback=make_dialog(args.elicit) if args.elicit else None) as client:
        tools = sorted(t.name for t in (await client.list_tools()).tools)
        assert tools == TOOLS, tools
        print(f"OK   discovered {len(tools)} tools")

        found = ok("search_achievements 'lune'", await client.call_tool("search_achievements", {"query": "lune"}))
        print(f"     -> {[(r['id'], r['title']) for r in found['results']][:3]}")
        assert found["results"][0]["id"] == "ach-001"
        filtered = ok("search_achievements filters", await client.call_tool("search_achievements", {
            "domains": ["energy", "climate"], "reality_statuses": ["in_development"], "year_to": 2033, "page_size": 3}))
        assert all(r["domain"]["id"] in ("energy", "climate") and r["year"] <= 2033 for r in filtered["results"])
        print(f"     -> {filtered['total']} results, {filtered['pages']} pages")
        refused("search_achievements bad domain", await client.call_tool("search_achievements", {"domains": ["kitchen"]}),
                "Unknown domain")

        one = ok("get_achievement ach-008", await client.call_tool("get_achievement", {"achievement_id": "ach-008"}))
        print(f"     -> {one['achievement']['title']} [{one['achievement']['reality_status']}], "
              f"related: {[r['id'] for r in one['related']]}")
        refused("get_achievement unknown", await client.call_tool("get_achievement", {"achievement_id": "ach-999"}), "404")

        cmp = ok("compare_achievements", await client.call_tool("compare_achievements",
                                                                {"achievement_ids": ["ach-001", "ach-028", "ach-045"]}))
        print(f"     -> {len(cmp['rows'])} rows, order {cmp['common']['chronological_order']}, notes: {len(cmp['notes'])}")

        g = ok("explore_connections ach-003 depth 2", await client.call_tool("explore_connections",
                                                                             {"achievement_id": "ach-003", "depth": 2, "max_nodes": 12}))
        print(f"     -> {g['stats']}")
        e = g["edges"][0]
        print(f"     e.g. {e['source']} -[{e['type']}/{e['basis']}]- {e['target']}: {e['explanation'][:90]}")

        visit = ok("create_personalized_visit", await client.call_tool("create_personalized_visit", {
            "available_minutes": 40, "interests": ["lune", "océan"], "audience": "families",
            "title": f"Test MCP visite {stamp}"}))["visit"]
        print(f"     -> {visit['stop_count']} stops, {visit['total_minutes']}/{visit['available_minutes']} min, {visit['share_url']}")

        lune = (await httpx.AsyncClient().get(f"{args.api}achievements/ach-001/")).json()["achievement"]
        activity = ok("create_educational_activity", await client.call_tool("create_educational_activity", {
            "title": f"Test MCP quiz {stamp}", "audience": "teens", "difficulty": "easy",
            "learning_objectives": ["Connaître la mission Artemis II"], "achievement_ids": ["ach-001"],
            "questions": [{"kind": "true_false", "prompt": "Artemis II s'est posée sur la Lune.", "correct_choices": [1],
                           "explanation": "La mission a contourné la Lune sans alunissage.",
                           "achievement_id": "ach-001", "supporting_field": "description",
                           "source_urls": [lune["sources"][0]["url"]]}]}))["activity"]
        print(f"     -> {activity['question_count']} question(s), {activity['share_url']}")
        refused("create_educational_activity with invented source", await client.call_tool("create_educational_activity", {
            "title": "Quiz", "audience": "teens", "difficulty": "easy", "learning_objectives": ["Objectif test"],
            "achievement_ids": ["ach-001"], "questions": [{
                "kind": "true_false", "prompt": "Question de test ?", "correct_choices": [0],
                "explanation": "Explication de test.", "achievement_id": "ach-001", "supporting_field": "description",
                "source_urls": ["https://example.com/invented"]}]}), "sources")

        proposal_args = {"achievement": {
            "title": f"Test MCP {stamp}", "year": 2040, "domain": "ai", "room_id": "room-minds",
            "problem": "Vérifier que le serveur MCP fonctionne de bout en bout.",
            "description": "Une proposition créée par le script de vérification MCP.",
            "solution": "Le script appelle chaque outil et vérifie les réponses.",
            "impact": "Prouve que la chaîne de proposition modérée fonctionne.",
            "tags": ["test", "MCP"]}, "contributor_name": "check_mcp"}
        refused("propose_achievement 'existing' without sources", await client.call_tool("propose_achievement", {
            "achievement": {**proposal_args["achievement"], "reality_status": "existing"}}), "source")
        refused("propose_achievement duplicate title", await client.call_tool("propose_achievement", {
            "achievement": {**proposal_args["achievement"], "title": "Retour autour de la Lune"}}), "409")
        result = await confirmed(client, "propose_achievement", proposal_args, args.elicit)
        if result["status"] == "submitted":
            p = result["proposal"]
            assert p["status"] == "pending"
            print(f"     -> proposal {p['id']} is pending; published: no")
            listed = ok("search_achievements for the proposal", await client.call_tool("search_achievements", {"query": f"Test MCP {stamp}"}))
            assert listed["total"] == 0 or all("Test MCP" not in r["title"] for r in listed["results"]), "must not be published"
            print("OK   proposal not visible in the museum before moderation")

        evidence_args = {"achievement_id": "ach-023", "contribution": {
            "kind": "reference", "proposed_value": [f"https://example.org/test-mcp-{stamp}"],
            "explanation": "Source de test ajoutée par le script de vérification MCP."}}
        result = await confirmed(client, "contribute_evidence", evidence_args, args.elicit)
        if result["status"] == "submitted":
            c = result["contribution"]
            print(f"     -> contribution {c['id']} pending; original sources kept: {c['original_value']}")
            after = (await httpx.AsyncClient().get(f"{args.api}achievements/ach-023/")).json()["achievement"]
            assert not any(f"test-mcp-{stamp}" in s["url"] for s in after["sources"]), "must not be applied"
            print("OK   achievement unchanged before moderation")
    print("\nAll checks passed.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--url", help="Streamable HTTP URL instead of launching over stdio.")
    p.add_argument("--api", default="http://127.0.0.1:8000/api/mcp/", help="Django API, for direct checks.")
    p.add_argument("--elicit", choices=["accept", "decline"], help="Advertise dialog support and answer it.")
    asyncio.run(run(p.parse_args()))
