"""Local stdio tools for typed, generated Qucs-S circuits."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from threading import BoundedSemaphore
from typing import Annotated, Any, Literal
from uuid import uuid4

from mcp.server.mcpserver import MCPServer
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "automation"))

from rf_engineering.dataset import read_dataset
from rf_engineering.designs import antenna_match
from rf_engineering.environment import Installation, NAME_PATTERN, contained_path, validate_name
from rf_engineering.rf import db, export_touchstone, import_touchstone, network_quality
from rf_engineering.schematic import inspect, voltage_divider
from rf_engineering.simulator import generate_netlist as write_netlist, run

mcp = MCPServer("Qucs-S RF Engineering", version="0.1.0")
INSTALL = Installation.load(ROOT)
PROJECTS = contained_path(ROOT, "projects")
RUNS = contained_path(ROOT, "results/mcp")
slots = BoundedSemaphore(2)
ProjectName = Annotated[str, Field(pattern=f"^{NAME_PATTERN}$")]
RunId = Annotated[str, Field(pattern="^run_[0-9a-f]{32}$")]
Timeout = Annotated[int, Field(ge=1, le=INSTALL.max_timeout_seconds)]
Resistance = Annotated[float, Field(ge=0.01, le=1e9, allow_inf_nan=False)]


class Circuit(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Divider(Circuit):
    circuit: Literal["divider"] = "divider"
    input_v: Annotated[float, Field(ge=-1000, le=1000, allow_inf_nan=False)] = 10
    series_ohm: Resistance = 1000
    shunt_ohm: Resistance = 1000


class Matching(Circuit):
    circuit: Literal["matching"] = "matching"
    inductance_nh: Annotated[float, Field(ge=0.01, le=1000, allow_inf_nan=False)] = 9.56669
    capacitance_pf: Annotated[float, Field(ge=0.01, le=1000, allow_inf_nan=False)] = 3.47880
    load_capacitance_pf: Annotated[float, Field(ge=0.01, le=1000, allow_inf_nan=False)] = 5.798
    load_resistance_ohm: Resistance = 25


Spec = Annotated[Divider | Matching, Field(discriminator="circuit")]


class Manifest(Circuit):
    design: Spec


def project_path(project: str) -> Path:
    return contained_path(PROJECTS, validate_name(project) + "_prj")


def design_schematic(name: str, spec: Spec):
    if isinstance(spec, Divider):
        return voltage_divider(name, spec.input_v, spec.series_ohm, spec.shunt_ohm), "ngspice"
    return antenna_match(name, spec.inductance_nh * 1e-9, spec.capacitance_pf * 1e-12,
                         spec.load_capacitance_pf * 1e-12, load_r_ohm=spec.load_resistance_ohm), "qucsator_rf"


def manifest(project: str):
    path = contained_path(project_path(project), "circuit.json")
    if path.stat().st_size > 8192:
        raise ValueError("Project manifest exceeds the byte limit")
    return Manifest.model_validate_json(path.read_bytes()).design


def prepare_run(project: str):
    spec = manifest(project)
    sch, backend = design_schematic(project, spec)
    run_id = f"run_{uuid4().hex}"
    folder = contained_path(RUNS, run_id)
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "job.json").write_text(json.dumps({"project": project, "backend": backend}, indent=2))
    return run_id, folder, backend, sch.save(folder / f"{project}.sch")


@mcp.tool(structured_output=True)
def get_environment_status() -> dict[str, Any]:
    """Report local executable availability and simulation resource limits."""
    return {
        "workspace": ROOT.name,
        "binary_available": {name: getattr(INSTALL, name).is_file()
                             for name in ("qucs_s", "qucsator_rf", "ngspice")},
        "max_job_seconds_per_stage": INSTALL.max_timeout_seconds,
        "max_dataset_bytes": INSTALL.max_dataset_bytes,
        "max_parallel_jobs": 2,
    }


@mcp.tool(structured_output=True)
def list_projects() -> dict[str, Any]:
    """List managed Qucs-S projects in the RF Engineering workspace."""
    return {"projects": sorted(folder.name[:-4] for folder in PROJECTS.glob("*_prj")
                               if folder.resolve().is_relative_to(PROJECTS) and
                               (folder / "circuit.json").is_file())[:200]}


@mcp.tool(structured_output=True)
def create_project(project: ProjectName, design: Spec) -> dict[str, Any]:
    """Create a native project for a DC divider or 50-ohm 800–1000 MHz matching circuit."""
    folder = project_path(project)
    sch, backend = design_schematic(project, design)
    folder.mkdir(exist_ok=False)
    try:
        path = sch.save(folder / f"{project}.sch")
        (folder / "circuit.json").write_text(Manifest(design=design).model_dump_json(indent=2), encoding="utf-8")
    except Exception:
        if folder.parent == PROJECTS:
            shutil.rmtree(folder)
        raise
    return {"schematic": path.relative_to(ROOT).as_posix(), "backend": backend}


@mcp.tool(structured_output=True)
def inspect_schematic(project: ProjectName) -> dict[str, Any]:
    """List component records and wire segments in a managed native schematic."""
    manifest(project)
    return inspect(contained_path(project_path(project), project + ".sch"))


@mcp.tool(structured_output=True)
def generate_netlist(project: ProjectName, timeout_seconds: Timeout = 30) -> dict[str, Any]:
    """Generate a simulator netlist from the managed circuit specification with Qucs-S."""
    run_id, folder, backend, source = prepare_run(project)
    filename = "circuit.cir" if backend == "ngspice" else "circuit.net"
    write_netlist(source, folder / filename, backend, INSTALL, timeout_seconds)
    return {"run_id": run_id, "backend": backend, "netlist": (folder / filename).relative_to(ROOT).as_posix()}


@mcp.tool(structured_output=True)
def run_simulation(project: ProjectName, timeout_seconds: Timeout = 30) -> dict[str, Any]:
    """Run a local DC or S-parameter simulation from the managed circuit specification."""
    if not slots.acquire(blocking=False):
        raise RuntimeError("Two simulations are already running. Retry when a slot is available.")
    try:
        run_id, folder, backend, source = prepare_run(project)
        try:
            dataset = run(source, folder, backend, INSTALL, timeout_seconds)
        except Exception as exc:
            (folder / "error.json").write_text(json.dumps({"error": str(exc)}, indent=2))
            raise RuntimeError(f"{run_id} failed: {exc}") from exc
        return {"run_id": run_id, "backend": backend,
                "dataset": (folder / "result.dat").relative_to(ROOT).as_posix(),
                "series": list(dataset.axes) + list(dataset.values)}
    finally:
        slots.release()


@mcp.tool(structured_output=True)
def get_simulation_status(run_id: RunId) -> dict[str, Any]:
    """Return the state of a job previously created by this server."""
    folder = contained_path(RUNS, run_id)
    if not (folder / "job.json").is_file():
        raise ValueError("Unknown run ID")
    for filename, status in (("run.json", "completed"), ("error.json", "failed")):
        path = contained_path(folder, filename)
        if path.is_file():
            return {"state": status, **json.loads(path.read_text(encoding="utf-8"))}
    state = "netlisted" if any(folder.glob("circuit.*")) else "prepared"
    return {"state": state}


@mcp.tool(structured_output=True)
def get_simulation_results(run_id: RunId, max_points: Annotated[int, Field(ge=1, le=100)] = 20) -> dict[str, Any]:
    """Read the first samples of each dataset vector with complex values preserved."""
    path = contained_path(RUNS, Path(run_id) / "result.dat")
    if not path.is_file():
        raise ValueError("Run has no completed dataset")
    data = read_dataset(path, INSTALL.max_dataset_bytes)
    vectors = {}
    for name, array in {**data.axes, **data.values}.items():
        vectors[name] = {"point_count": len(array),
                         "samples": [{"real": float(x.real), "imag": float(x.imag)} for x in array[:max_points]]}
    return {"vectors": vectors, "dependencies": data.dependencies}


@mcp.tool(structured_output=True)
def get_s_parameters(run_id: RunId, at_hz: Annotated[float, Field(gt=0, allow_inf_nan=False)]) -> dict[str, Any]:
    """Return the complex S matrix and S magnitudes in dB at the nearest sampled frequency."""
    network = read_dataset(contained_path(RUNS, Path(run_id) / "result.dat"),
                           INSTALL.max_dataset_bytes).network()
    if not network.f[0] <= at_hz <= network.f[-1]:
        raise ValueError("Frequency falls outside the simulated sweep")
    i = int(abs(network.f - at_hz).argmin())
    matrix = network.s[i]
    return {"frequency_hz": float(network.f[i]), "reference_ohm": 50,
            "s_real": matrix.real.tolist(), "s_imag": matrix.imag.tolist(), "s_db": db(matrix).tolist(),
            "z_real_ohm": network.z[i].real.tolist(), "z_imag_ohm": network.z[i].imag.tolist()}


@mcp.tool(structured_output=True)
def export_simulated_touchstone(run_id: RunId) -> dict[str, Any]:
    """Export the completed QucsatorRF project result as a project-local Touchstone file."""
    folder = contained_path(RUNS, run_id)
    network = read_dataset(contained_path(folder, "result.dat"), INSTALL.max_dataset_bytes).network()
    path = contained_path(folder, f"result.s{network.nports}p")
    if not path.exists():
        export_touchstone(network, path)
    return {"touchstone": path.relative_to(ROOT).as_posix(), "ports": network.nports}


@mcp.tool(structured_output=True)
def inspect_touchstone(relative_file: str) -> dict[str, Any]:
    """Check frequency coverage, passivity and reciprocity for a local library .sNp file."""
    path = contained_path(ROOT, Path("libraries") / "touchstone")
    network = import_touchstone(contained_path(path, relative_file), INSTALL.max_dataset_bytes)
    return {"ports": network.nports, "points": len(network.f),
            "min_hz": float(network.f[0]), "max_hz": float(network.f[-1]), **network_quality(network)}


@mcp.tool(structured_output=True)
def open_in_qucs(project: ProjectName) -> dict[str, Any]:
    """Open an unmodified managed schematic in the graphical Qucs-S editor."""
    spec = manifest(project)
    schematic = contained_path(project_path(project), project + ".sch")
    expected, _ = design_schematic(project, spec)
    if schematic.stat().st_size > 100_000 or schematic.read_text(encoding="utf-8") != expected.render():
        raise ValueError("The schematic was edited outside this tool. Open it directly in Qucs-S.")
    process = subprocess.Popen([INSTALL.qucs_s, schematic], cwd=schematic.parent)
    return {"process_id": process.pid, "schematic": schematic.relative_to(ROOT).as_posix()}


if __name__ == "__main__":
    mcp.run(transport="stdio")
