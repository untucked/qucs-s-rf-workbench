"""Verify qucs_rf from a fresh local Codex app-server over stdio."""
import asyncio
import json
from pathlib import Path
import shutil
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


async def verify():
    executable = shutil.which("codex")
    if not executable:
        raise FileNotFoundError("codex executable is not on PATH")
    with (ROOT / "logs/codex-app-server-stderr.txt").open("wb") as stderr:
        process = await asyncio.create_subprocess_exec(executable, "app-server", "--stdio", cwd=ROOT,
                                                       stdin=asyncio.subprocess.PIPE,
                                                       stdout=asyncio.subprocess.PIPE, stderr=stderr)
        events = []
        next_id = 0

        async def request(method, params=None):
            nonlocal next_id
            next_id += 1
            packet = {"method": method, "id": next_id}
            if params is not None:
                packet["params"] = params
            process.stdin.write((json.dumps(packet) + "\n").encode())
            await process.stdin.drain()
            while True:
                line = await asyncio.wait_for(process.stdout.readline(), 40)
                if not line:
                    raise RuntimeError("Codex app-server closed")
                response = json.loads(line)
                if response.get("id") == next_id:
                    if "error" in response:
                        raise RuntimeError(f"{method}: {response['error']}")
                    return response["result"]

        async def tool(thread, name, arguments, expect_error=False):
            result = await request("mcpServer/tool/call", {
                "threadId": thread, "server": "qucs_rf", "tool": name, "arguments": arguments,
            })
            if bool(result.get("isError")) != expect_error:
                raise RuntimeError(f"{name}: {result}")
            content = result.get("structuredContent") or result["content"]
            events.append({"tool": name, "error": expect_error, "result": content})
            return content

        try:
            await request("initialize", {"clientInfo": {"name": "qucs_rf_local_check", "version": "1.0"},
                                         "capabilities": {"experimentalApi": True}})
            process.stdin.write(b'{"method":"initialized"}\n')
            await process.stdin.drain()
            started = await request("thread/start", {"cwd": str(ROOT), "ephemeral": True})
            thread = started["thread"]["id"]
            status = await request("mcpServerStatus/list", {"serverName": "qucs_rf", "threadId": thread,
                                                           "detail": "toolsAndAuthOnly"})
            tools = sorted(status["data"][0]["tools"])
            events.append({"discovered_tools": tools})
            assert "run_simulation" in tools
            await tool(thread, "get_environment_status", {})
            name = f"codex_check_{uuid4().hex[:8]}"
            await tool(thread, "create_project", {"project": name, "design": {"circuit": "divider"}})
            result = await tool(thread, "run_simulation", {"project": name})
            data = await tool(thread, "get_simulation_results", {"run_id": result["run_id"], "max_points": 1})
            assert data["vectors"]["ngspice/v(vout)"]["samples"][0]["real"] == 5.0
            await tool(thread, "inspect_touchstone", {"relative_file": "../README.md"}, expect_error=True)
        finally:
            (ROOT / "logs/codex-mcp-verification.json").write_text(json.dumps(events, indent=2), encoding="utf-8")
            if process.returncode is None:
                process.terminate()
                await process.wait()
    return len(tools)


if __name__ == "__main__":
    print(f"Codex discovered {asyncio.run(verify())} tools and verified ngspice Vout = 5 V over MCP.")
