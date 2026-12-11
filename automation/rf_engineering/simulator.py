"""Generate netlists with the official frontend and run local backends."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from .dataset import Dataset, read_dataset
from .environment import Installation


class SimulationError(RuntimeError):
    """Netlisting, execution or output validation failed."""


def invoke(argv: list, cwd: Path, log: Path, timeout: float) -> str:
    command = [str(value) for value in argv]
    env = dict(os.environ)
    if os.name == "nt" and Path(command[0]).name.lower() == "qucs-s.exe":
        env["QT_QPA_PLATFORM"] = "windows"
    try:
        process = subprocess.run(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, check=False, timeout=timeout,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired) as exc:
        log.write_bytes(f"{command!r}\n{exc}\n".encode() + (getattr(exc, "output", None) or b""))
        raise SimulationError(f"Could not complete {Path(command[0]).name}: {exc}. See {log.name}") from exc
    output = process.stdout.decode("utf-8", errors="replace")
    log.write_text(f"{command!r}\nExit code: {process.returncode}\n{output}", encoding="utf-8")
    if process.returncode or re.search(r"(?im)^\s*(?:error|fatal)(?:[:, ]|$)", output):
        tail = " ".join(output.strip().splitlines()[-5:])[:700]
        raise SimulationError(f"{Path(command[0]).name} failed. {tail} See {log.name}")
    return output


def generate_netlist(source: Path, destination: Path, backend: str,
                     installation: Installation, timeout: int = 30) -> Path:
    source, destination = source.resolve(), destination.resolve()
    if backend not in {"ngspice", "qucsator_rf"}:
        raise ValueError(f"Unknown backend: {backend}")
    if not 1 <= timeout <= installation.max_timeout_seconds:
        raise ValueError(f"Timeout must be 1–{installation.max_timeout_seconds} seconds")
    if not source.is_file():
        raise FileNotFoundError(source)
    if source == destination or destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    flags = ["--ngspice"] if backend == "ngspice" else []
    invoke([installation.qucs_s, "-n", *flags, "-i", source, "-o", destination],
           source.parent, destination.with_suffix(".netlist.log"), timeout)
    if not destination.is_file() or not destination.stat().st_size:
        raise SimulationError("Qucs-S produced no netlist")
    return destination


def run(source: Path, output_dir: Path, backend: str, installation: Installation,
        timeout: int = 30) -> Dataset:
    source, output_dir = source.resolve(), output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    netlist = output_dir / ("circuit.cir" if backend == "ngspice" else "circuit.net")
    generate_netlist(source, netlist, backend, installation, timeout)
    snapshot = output_dir / "schematic.sch"
    if source != snapshot:
        shutil.copyfile(source, snapshot)
    if backend == "qucsator_rf":
        result = output_dir / "result.dat"
        invoke([installation.qucsator_rf, "-i", netlist, "-o", result],
               source.parent, output_dir / "simulation.log", timeout)
    else:
        # Qucs-S netlists include control scripts and fixed relative names for raw outputs.
        result = output_dir / "result.dat"
        run_ngspice_netlist(netlist, result, installation, timeout)
    if not result.is_file():
        raise SimulationError("Simulator did not produce the expected dataset")
    try:
        dataset = read_dataset(result, installation.max_dataset_bytes)
    except (KeyError, ValueError) as exc:
        raise SimulationError(f"Invalid dataset: {exc}") from exc
    summary = {"backend": backend, "schematic": str(source), "timeout_seconds": timeout,
               "schematic_sha256": hashlib.sha256(snapshot.read_bytes()).hexdigest(),
               "axes": {name: len(data) for name, data in dataset.axes.items()},
               "variables": list(dataset.values)}
    (output_dir / "run.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return dataset


def run_ngspice_netlist(netlist: Path, result: Path,
                        installation: Installation, timeout: int) -> None:
    """Run the control script from Qucs-S with an isolated output directory."""
    output = result.parent
    invoke([installation.ngspice, "-n", "-b", netlist],
           output, output / "simulation.log", timeout)
    from .spice_raw import convert_raw_files
    convert_raw_files(output, result, installation.max_dataset_bytes)
