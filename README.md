# Qucs-S RF Workbench

This Windows workspace combines the Qucs-S editor with QucsatorRF, ngspice, Xyce, Python, and the local Codex MCP server named `qucs_rf`. Simulator processes and numerical calculations run on this workstation.

## Open and simulate

1. Launch `software/bin/qucs-s.exe`. For a fresh clone, first install the tools described in [software/README.md](software/README.md) and build the Python environment below.
2. Open [matching_ideal.sch](benchmarks/rf_matching_915MHz/rf_matching_915MHz_prj/matching_ideal.sch) with **File → Open**. Run the simulation to populate its Smith chart and S11 plot.
3. Select **Qucsator** in the simulator toolbar and press **F2** for RF schematics. For [voltage_divider.sch](benchmarks/voltage_divider/voltage_divider_prj/voltage_divider.sch), select **Ngspice**.
4. Use **Simulation → Simulators Settings** to view executable paths. Use **Project → Open Project** to open native `_prj` directories. Save a copy under `projects/` before changing a reference schematic.

See the [installation report](INSTALLATION_REPORT.md), [benchmark results](BENCHMARK_REPORT.md), [automation API](AUTOMATION_API.md), [MCP setup](MCP_SETUP.md), [component library](COMPONENT_LIBRARY.md), and [example prompts](documentation/EXAMPLE_CODEX_PROMPTS.md).

The [Windows tests workflow](.github/workflows/windows-tests.yml) runs pytest on pushes and pull requests targeting `main`. It installs the checksum-verified Qucs-S portable release with QucsatorRF and ngspice. Xyce is optional for the local harmonic-balance benchmarks.

## Command-line workflow

From RF-Engineering in PowerShell:

~~~powershell
$env:PYTHONPATH = 'automation'
$python = '.\.venv\Scripts\python.exe'
& $python -m rf_engineering status
& $python -m pytest -q
& $python -m rf_engineering benchmarks
& $python -m rf_engineering.backend_checks
~~~

`benchmarks` preserves prior runs. `results/latest_reference.txt` points to the newest run, which contains raw data, complex S-parameters, logs, netlists, and plots. Run it after cloning to generate these files locally.

To create and simulate a separate native design:

~~~powershell
$schematic = 'projects/my_divider_prj/my_divider.sch'
& $python -m rf_engineering divider $schematic
& $python -m rf_engineering run $schematic results/my_divider_run --backend ngspice
& $python -m rf_engineering open $schematic
~~~

To fit a measured or EM-simulated antenna, substitute a measured S1P for the included synthetic sample. Use a new project directory for each fit.

~~~powershell
& $python -m rf_engineering fit-antenna libraries/touchstone/synthetic_antenna.s1p projects/antenna_fit_prj --band-hz 902000000 928000000
~~~

## Reinstall, update, or remove

- Rebuild Python using `py -3.12 -m venv .venv` in a clean copy, then `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`. The package can then be installed with `pip install --no-deps -e .`. The lock records the versions tested on Windows x64.
- Follow [software/README.md](software/README.md) to recover the binaries and tagged examples. Stage new Qucs-S releases separately and change `configuration/tools.json` and the GUI simulator paths after smoke tests pass. Qucs-S serialization and netlisting can change.
- Run `codex mcp remove qucs_rf` to unregister this workspace. The original TOML backup is recorded in `logs/codex-config-backup-path.txt`.
- Close Qucs-S. After backing up projects, models and results, remove the workspace, or remove only `software` and `.venv` to retain engineering files. Qucs-S also saves user settings under `HKCU\Software\qucs\qucs_s` and may create `~/QucsWorkspace`. These locations can be shared with another Qucs-S installation.

Git includes the engineering sources, native reference schematics, and synthetic S1P files. Local projects, binaries, logs, generated datasets, and vendor models are ignored by default.

## License

The original workbench files are available under the [MIT License](LICENSE). Third-party software, libraries, and upstream examples retain their respective licenses.
