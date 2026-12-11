"""Exercise additional supported analyses and the coplanar schematic component."""
import json
from pathlib import Path
from uuid import uuid4

import numpy as np

from .designs import rf_plots
from .environment import Installation, WORKSPACE
from .rf import db, network_quality
from .schematic import Schematic
from .simulator import run


def coplanar() -> Schematic:
    sch = Schematic("coplanar_line")
    sch.port(1, 50, 100)
    sch.port(2, 460, 100)
    sch.component("CLIN", "Line1", 250, 100, [
        ("Board", True), ("1.65 mm", True), ("0.22 mm", True), ("16 mm", True),
        ("Metal", False), ("yes", False),
    ])
    sch.component("SUBST", "Board", 400, 250,
                  [(x, True) for x in ("3.48", "0.762 mm", "0.035 mm", "0.0037", "1.72e-8", "0")])
    sch.wire((50, 100), (220, 100))
    sch.wire((280, 100), (460, 100))
    sch.sp(1e9, 4e9, 601)
    rf_plots(sch, 2, 600)
    return sch


def verify_backends(workspace: Path = WORKSPACE) -> Path:
    suite = workspace / "results/backend_checks"
    if suite.exists():
        suite = suite.with_name("backend_checks_" + uuid4().hex[:8])
    suite.mkdir(parents=True)
    installation = Installation.load(workspace)
    examples = workspace / "software/qucs-s-source/examples"
    target = workspace / "benchmarks/microstrip/microstrip_prj/coplanar_line.sch"
    schematic = coplanar()
    if not target.exists():
        schematic.save(target)
    elif target.read_text(encoding="utf-8") != schematic.render():
        raise FileExistsError("Preserved edited coplanar schematic")

    cases = [
        ("bjt_ac", examples / "ngspice/RF/Amplifiers/Q2N2222A/BJT.sch", "ngspice"),
        ("bjt_noise", examples / "ngspice/RF/Amplifiers/Q2N2222A/BJT-noise.sch", "ngspice"),
        ("bjt_sweep", examples / "ngspice/RF/Amplifiers/Q2N2222A/BJT-swp.sch", "ngspice"),
        ("nonlinear_transient", examples / "ngspice/RF/Power Detector/VoltageDoubler.sch", "ngspice"),
        ("coupled_microstrip", examples / "qucsator/RF/Couplers/mscoupler.sch", "qucsator_rf"),
        ("selective_amplifier", examples / "qucsator/RF/Amplifiers/selective_amp.sch", "qucsator_rf"),
        ("coplanar", target, "qucsator_rf"),
    ]
    data = {}
    for name, path, backend in cases:
        try:
            dataset = run(path, suite / name, backend, installation)
            evidence = {"source": str(path), "backend": backend,
                        "axes": {k: len(v) for k, v in dataset.axes.items()},
                        "vectors": {k: len(v) for k, v in dataset.values.items()}}
            if backend == "qucsator_rf" and "frequency" in dataset.axes:
                network = dataset.network()
                index = int(np.argmin(abs(network.f - 2.45e9)))
                evidence.update({"ports": network.nports, "nearest_frequency_hz": float(network.f[index]),
                                 "s_db_matrix": db(network.s[index]).tolist(), **network_quality(network)})
            data[name] = evidence
            if name == "coplanar" and not target.with_suffix(".dat").exists():
                target.with_suffix(".dat").write_bytes((suite / name / "result.dat").read_bytes())
        except Exception as exc:
            data[name] = {"source": str(path), "backend": backend, "error": str(exc)}
    report = suite / "summary.json"
    report.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    print(verify_backends())
