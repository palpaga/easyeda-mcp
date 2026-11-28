"""Test MCP startup; --self-test also checks a simulated EasyEDA round trip."""
import argparse
import asyncio
import json
import sys
from pathlib import Path

import websockets
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

ROOT = Path(__file__).resolve().parent


def payload(result):
    if result.is_error:
        raise RuntimeError(str(result.content))
    return json.loads(result.content[0].text)


async def check(self_test=False):
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(ROOT / "bridge" / "bridge_server.py")],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write, read_timeout_seconds=15) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = {tool.name for tool in tools.tools}
            assert {"get_canvas_source", "eval_browser_js", "easyeda_connection_status"} <= names
            print(f"MCP initialise : {len(names)} outils disponibles.")
            status = payload(await session.call_tool("easyeda_connection_status", {}))
            print("Connexion EasyEDA reelle :", status["connected"])
            if self_test:
                if status["connected"]:
                    raise RuntimeError("Fermer EasyEDA avant le test simule pour eviter toute confusion.")
                async with websockets.connect("ws://127.0.0.1:3579") as ws:
                    call = asyncio.create_task(session.call_tool("get_canvas_source", {"type": "json"}))
                    request = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
                    assert request["action"] == "GET_SOURCE"
                    await ws.send(json.dumps({"req_id": request["req_id"], "status": "success", "data": {"test": "simulated"}}))
                    assert payload(await call)["data"] == {"test": "simulated"}
                    print("Aller-retour MCP / WebSocket simule : OK.")
                    call = asyncio.create_task(session.call_tool("get_canvas_source", {"type": "json"}))
                    request = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
                    await ws.send(json.dumps({"req_id": request["req_id"], "status": "error", "error": "simulated error"}))
                    assert (await call).is_error
                    print("Propagation des erreurs de l'editeur : OK.")
                missing = await session.call_tool("get_canvas_source", {"type": "json"})
                assert missing.is_error
                print("Erreur explicite sans editeur connecte : OK.")
            elif status["connected"]:
                result = payload(await session.call_tool("eval_browser_js", {"code": "({apiAvailable: typeof api === 'function'})"}))
                print("API EasyEDA :", result)
            else:
                print("Charger l'extension dans EasyEDA puis ouvrir une nouvelle conversation Codex.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    asyncio.run(check(parser.parse_args().self_test))
