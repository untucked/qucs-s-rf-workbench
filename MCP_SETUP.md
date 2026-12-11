# Codex MCP setup and verification

The user-level Codex configuration contains an enabled stdio server named `qucs_rf`. It starts the workspace's virtual-environment Python with the absolute path to `mcp/server.py`. Registration used `codex mcp add` after backing up the TOML. The backup path is in `logs/codex-config-backup-path.txt`. A parsed TOML comparison verified that the other settings survived registration. [Official Codex MCP setup](https://developers.openai.com/codex/mcp).

After moving the workspace, remove the old `qucs_rf` entry and rerun these commands from the new workspace root:

~~~powershell
$python = (Resolve-Path '.\.venv\Scripts\python.exe').Path
$server = (Resolve-Path '.\mcp\server.py').Path
codex mcp add qucs_rf -- $python $server
codex mcp get qucs_rf
~~~

In the desktop app, use **Settings → MCP servers → Restart** after configuration changes. If the active chat retains its earlier tool inventory, open a new chat rooted at RF-Engineering and type `/mcp`. CLI users can exit and start a fresh CLI session.

> Use the qucs_rf MCP tools to create a new project named my_divider using the divider template. Run it using ngspice and read ngspice/v(vout) from the result. Report the simulated and expected voltage, backend, and schematic path.

| Tools | Purpose |
| --- | --- |
| `get_environment_status`, `list_projects` | Check installation and identify managed projects. |
| `create_project`, `inspect_schematic`, `open_in_qucs` | Create a typed divider or match, inspect native wiring, and open a managed schematic in the GUI. |
| `generate_netlist`, `run_simulation`, `get_simulation_status` | Create an independent local job. Runs are synchronous and stored in `results/mcp`. |
| `get_simulation_results`, `get_s_parameters` | Read bounded complex vectors, plus the 50 Ω S and Z matrix at the nearest RF sample. |
| `export_simulated_touchstone`, `inspect_touchstone` | Export a completed simulation or inspect a local library file's span, passivity, and reciprocity. |

A fresh local Codex app-server discovered 12 tools, created a native project, ran ngspice and returned exactly 5 V over MCP. A path-traversal test returned an error. The test used local protocol calls without a model turn. The SDK verification additionally exercised QucsatorRF and export. Repeat with `.\.venv\Scripts\python.exe mcp/verify_codex.py`. Verification JSON (`logs/codex-mcp-verification.json`).

Simulator jobs regenerate from the typed `circuit.json` spec. Run GUI edits in Qucs-S or through the trusted local Python CLI. The server limits elapsed time, job parallelism and dataset size. It restricts workspace paths and exposes no raw deck or shell tool.
