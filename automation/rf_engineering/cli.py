"""Command-line fallback for Qucs-S and local RF automation."""
import argparse
import json
from pathlib import Path
import subprocess

from .environment import Installation, WORKSPACE
from .schematic import inspect, set_lumped_value, voltage_divider
from .simulator import generate_netlist, run


def main():
    cli = argparse.ArgumentParser(prog="rf_engineering")
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("status")
    commands.add_parser("benchmarks")
    divider = commands.add_parser("divider")
    divider.add_argument("schematic", type=Path)
    fit = commands.add_parser("fit-antenna")
    fit.add_argument("touchstone", type=Path)
    fit.add_argument("project", type=Path)
    fit.add_argument("--band-hz", nargs=2, type=float, default=(902e6, 928e6))
    for name in ("inspect", "open", "netlist", "run", "set-value"):
        command = commands.add_parser(name)
        command.add_argument("schematic", type=Path)
        if name in {"netlist", "run"}:
            command.add_argument("output", type=Path)
            command.add_argument("--backend", choices=("qucsator_rf", "ngspice"), required=True)
            command.add_argument("--timeout", type=int, default=30)
        if name == "set-value":
            command.add_argument("component")
            command.add_argument("value")
    args = cli.parse_args()
    install = Installation.load()
    if args.command == "status":
        print(WORKSPACE)
        for tool in ("qucs_s", "qucsator_rf", "ngspice"):
            path = getattr(install, tool)
            print(f"{tool}: {path} ({'found' if path.is_file() else 'missing'})")
    elif args.command == "divider":
        print(voltage_divider(args.schematic.stem).save(args.schematic))
    elif args.command == "inspect":
        print(json.dumps(inspect(args.schematic), indent=2))
    elif args.command == "open":
        if not args.schematic.is_file():
            cli.error("schematic file is missing")
        subprocess.Popen([install.qucs_s, args.schematic.resolve()], cwd=args.schematic.resolve().parent)
    elif args.command == "netlist":
        print(generate_netlist(args.schematic, args.output, args.backend, install, args.timeout))
    elif args.command == "run":
        result = run(args.schematic, args.output, args.backend, install, args.timeout)
        print(json.dumps({"axes": {k: len(v) for k, v in result.axes.items()},
                          "variables": {k: len(v) for k, v in result.values.items()}}, indent=2))
    elif args.command == "set-value":
        set_lumped_value(args.schematic, args.component, args.value)
    elif args.command == "benchmarks":
        from .benchmarks import execute
        print(execute(WORKSPACE, install))
    elif args.command == "fit-antenna":
        from .touchstone_workflow import fit_antenna
        print(json.dumps(fit_antenna(args.touchstone, args.project, args.band_hz, install), indent=2))
