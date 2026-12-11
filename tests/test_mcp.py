"""Run the official SDK over stdio against the installed local server."""
from pathlib import Path
import sys
from uuid import uuid4

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]


def test_stdio_tool_discovery_and_simulation():
    async def verify():
        unique = uuid4().hex[:8]
        server = StdioServerParameters(command=sys.executable, args=[str(ROOT / "mcp/server.py")], cwd=ROOT)
        async with stdio_client(server) as (incoming, outgoing):
            async with ClientSession(incoming, outgoing) as session:
                await session.initialize()
                tools = {tool.name for tool in (await session.list_tools()).tools}
                assert {"create_project", "run_simulation", "get_simulation_results"} <= tools

                async def call(name, params, expect_error=False):
                    result = await session.call_tool(name, params)
                    assert bool(result.is_error) == expect_error, result
                    return result.structured_content

                divider = f"test_dc_{unique}"
                await call("create_project", {"project": divider, "design": {"circuit": "divider"}})
                await call("inspect_schematic", {"project": divider})
                await call("generate_netlist", {"project": divider})
                dc = await call("run_simulation", {"project": divider})
                status = await call("get_simulation_status", {"run_id": dc["run_id"]})
                assert status["state"] == "completed"
                values = await call("get_simulation_results", {"run_id": dc["run_id"]})
                assert values["vectors"]["ngspice/v(vout)"]["samples"][0]["real"] == 5.0
                match = f"test_rf_{unique}"
                await call("create_project", {"project": match, "design": {"circuit": "matching"}})
                rf = await call("run_simulation", {"project": match})
                sample = await call("get_s_parameters", {"run_id": rf["run_id"], "at_hz": 915e6})
                assert sample["s_db"][0][0] < -20
                await call("export_simulated_touchstone", {"run_id": rf["run_id"]})
                await call("inspect_touchstone", {"relative_file": "../README.md"}, expect_error=True)
                await call("run_simulation", {"project": "../outside"}, expect_error=True)

    anyio.run(verify)
