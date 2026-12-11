"""Use a local EM or VNA one-port file in a native matching project."""
import json
from pathlib import Path

import numpy as np

from .designs import antenna_match
from .environment import Installation, validate_name
from .plots import frequency_plot, numerical_csv, smith
from .rf import (db, export_touchstone, import_touchstone, input_shunt_lc,
                 network_on_grid, network_quality, optimize_match)
from .simulator import run


def fit_antenna(source: Path, project: Path, band_hz, installation: Installation) -> dict:
    """Fit input-shunt C plus series L over a band covered by a measured or EM S1P."""
    source = source.resolve()
    project = project.resolve()
    low_hz, high_hz = map(float, band_hz)
    if not 0 < low_hz < high_hz or not np.isfinite(high_hz):
        raise ValueError("Optimization frequencies must be positive, finite, and increasing")
    antenna = import_touchstone(source)
    if source.suffix.lower() != ".s1p" or antenna.nports != 1:
        raise ValueError("The antenna must be a one-port S1P")
    band = np.linspace(low_hz, high_hz, 201)
    z_load = network_on_grid(antenna, band).z[:, 0, 0]
    # Results apply to this selected topology and these component search bounds.
    if np.any(z_load.real <= 0):
        raise ValueError("The antenna load must have positive resistance within the optimization band")
    parts, score = optimize_match(z_load, band, [(0.1e-9, 100e-9), (0.05e-12, 100e-12)])
    name = validate_name(project.name.removesuffix("_prj"))
    project.mkdir(parents=True, exist_ok=False)
    normalized = antenna.copy()
    normalized.renormalize(50)
    export_touchstone(normalized, project / "antenna_50ohm.s1p")
    start = float(antenna.f[0])
    stop = float(antenna.f[-1])
    drawing = antenna_match(name, *parts, None, touchstone_s1p="antenna_50ohm.s1p",
                            start_hz=start, stop_hz=stop, points=801)
    schematic = drawing.save(project / f"{name}.sch")
    folder = project / "simulation"
    data = run(schematic, folder, "qucsator_rf", installation)
    network = data.network()
    sample_grid = np.clip(network.f, start, stop)
    matched_z = input_shunt_lc(network_on_grid(normalized, sample_grid).z[:, 0, 0], sample_grid, *parts)
    expected = (matched_z - 50) / (matched_z + 50)
    error = float(np.max(abs(network.s[:, 0, 0] - expected)))
    if error > 1e-5:
        raise RuntimeError(f"Independent S1P comparison failed: max complex S11 error {error:g}")
    (project / f"{name}.dat").write_bytes((folder / "result.dat").read_bytes())
    export_touchstone(network, folder / "matched.s1p")
    numerical_csv(folder / "s_parameters.csv", network)
    smith(network, folder / "smith.png")
    frequency_plot(folder / "s11.png", network.f, {"Matched": db(network.s[:, 0, 0])},
                   "S11 magnitude (dB)", "Touchstone antenna matching")
    report = {"input_file": str(source), "schematic": str(schematic),
              "band_hz": [low_hz, high_hz], "reference_ohm": 50,
              "series_l_h": float(parts[0]), "shunt_c_f": float(parts[1]),
              "analytical_worst_band_s11_db": float(db(score)),
              "simulator_max_complex_s11_error": error, "input_network_quality": network_quality(antenna)}
    (folder / "fit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
