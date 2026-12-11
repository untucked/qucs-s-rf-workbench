"""Build and execute the local RF reference projects."""
from datetime import datetime
import json
from pathlib import Path
import re
import shutil
from uuid import uuid4

import numpy as np
from scipy.optimize import brentq
from skrf import Frequency, Network
from skrf.media import MLine

from .designs import antenna_match, ladder, wilkinson
from .optimization import discrete_search, sensitivity, tolerance_corners, tolerance_samples
from .plots import frequency_plot, numerical_csv, plot_matching
from .rf import (bandpass_elements, db, export_touchstone, import_touchstone, input_shunt_lc,
                 ladder_transfer, lowpass_elements, matching_solutions, network_on_grid,
                 network_quality, optimize_match)
from .schematic import voltage_divider
from .simulator import invoke, run

F_MATCH = 915e6
F_WILKINSON = 2.45e9
Z0 = 50.0


class ReferenceSuite:
    def __init__(self, workspace, installation):
        self.workspace = workspace
        self.installation = installation
        reference = workspace / "results/reference"
        reference_name = f"reference_{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex[:6]}"
        self.output = reference if not reference.exists() else workspace / "results" / reference_name
        self.output.mkdir(parents=True, exist_ok=False)

    def solve(self, benchmark, drawing, backend="qucsator_rf"):
        folder = self.workspace / "benchmarks" / benchmark / (benchmark + "_prj")
        filename = folder / (drawing.name + ".sch")
        if filename.exists():
            if filename.read_text(encoding="utf-8") != drawing.render():
                raise FileExistsError(f"Preserved edited reference schematic: {filename}")
        else:
            drawing.save(filename)
        destination = self.output / benchmark / drawing.name
        dataset = run(filename, destination, backend, self.installation, timeout=30)
        if backend == "ngspice":
            return dataset
        native_dataset = filename.with_suffix(".dat")
        if not native_dataset.exists():
            shutil.copyfile(destination / "result.dat", native_dataset)
        network = dataset.network(Z0)
        numerical_csv(destination / "s_parameters.csv", network)
        export_touchstone(network, destination / f"{drawing.name}.s{network.nports}p")
        return network

    def divider(self):
        result = self.solve("voltage_divider", voltage_divider(), backend="ngspice")
        voltage = float(result.axes["ngspice/v(vout)"][0])
        if not np.isclose(voltage, 5, atol=1e-9):
            raise RuntimeError("Divider voltage disagrees with the analytical result")
        return {"vin_v": float(result.axes["ngspice/v(vin)"][0]), "vout_v": voltage,
                "expected_vout_v": 5.0, "analytical_current_a": 0.005}

    def matching(self):
        base = "rf_matching_915MHz"
        folder = self.output / base
        omega0 = 2 * np.pi * F_MATCH
        load_c = 1 / (omega0 * 30)
        load = lambda f: 25 + 1 / (2j * np.pi * f * load_c)
        solutions = matching_solutions(load(F_MATCH), Z0)
        solution = solutions[0]
        exact = np.array([solution["series_X_ohm"], solution["shunt_B_siemens"]]) / omega0
        frequency = np.linspace(800e6, 1000e6, 401)
        ideal = self.solve(base, antenna_match("matching_ideal", *exact, load_c))
        ideal_z = input_shunt_lc(load(ideal.f), ideal.f, *exact)
        np.testing.assert_allclose(ideal.s[:, 0, 0], (ideal_z - Z0) / (ideal_z + Z0), atol=1e-8)

        band = np.linspace(902e6, 928e6, 105)
        bounds = [(7e-9, 12e-9), (2e-12, 5e-12)]
        optimized, objective = optimize_match(load(band), band, bounds, q_l=45, q_c=250)
        choices = (np.array([8.2, 9.1, 10, 11, 12]) * 1e-9,
                   np.array([2.7, 3.0, 3.3, 3.6, 3.9, 4.3]) * 1e-12)

        def reflection(values, frequencies=band):
            inductance, capacitance = values
            zl = 2j * np.pi * frequencies * inductance + omega0 * inductance / 45
            zc = 1 / (2j * np.pi * frequencies * capacitance) + 1 / (omega0 * capacitance * 250)
            impedance = 1 / (1 / (load(frequencies) + zl) + 1 / zc)
            return (impedance - Z0) / (impedance + Z0)

        def worst(values):
            return float(np.max(db(reflection(values))))

        _, standard = discrete_search(choices, worst)
        l_loss, c_loss = omega0 * standard[0] / 45, 1 / (omega0 * standard[1] * 250)
        practical = self.solve(base, antenna_match("matching_standard_lossy", *standard, load_c,
                                                    l_esr=l_loss, c_esr=c_loss))
        np.testing.assert_allclose(practical.s[:, 0, 0], reflection(standard, frequency), atol=1e-8)
        plot_matching(folder, ideal, practical)

        original = Network(f=frequency, z=load(frequency)[:, None, None], z0=Z0, f_unit="Hz")
        synthetic = self.workspace / "libraries/touchstone/synthetic_antenna.s1p"
        if not synthetic.exists():
            export_touchstone(original, synthetic)
        restored = import_touchstone(synthetic)
        np.testing.assert_allclose(network_on_grid(restored, frequency).z, original.z, atol=1e-8)

        center = np.argmin(abs(ideal.f - F_MATCH))
        synthetic_fit, _ = optimize_match(network_on_grid(restored, band).z[:, 0, 0], band, bounds)
        monte = np.array([worst(x) for x in tolerance_samples(standard, (0.05, 0.05), 2000, 915)])
        np.savetxt(folder / "monte_carlo_worst_band_s11.csv", monte, header="worst_band_s11_db", comments="")
        corner = max(worst(x) for x in tolerance_corners(standard, (0.05, 0.05)))
        match_db = float(db(ideal.s[center, 0, 0]))
        if match_db >= -20:
            raise RuntimeError("Ideal matching target failed")
        return {"analytical_candidates": solutions, "ideal_nh_pf": (exact * [1e9, 1e12]).tolist(),
                "continuous_optimized_nh_pf": (optimized * [1e9, 1e12]).tolist(),
                "continuous_optimized_worst_db": float(db(objective)),
                "standard_nh_pf": (np.asarray(standard) * [1e9, 1e12]).tolist(),
                "ideal_center_s11_db": match_db, "standard_center_s11_db": float(db(practical.s[center, 0, 0])),
                "standard_worst_band_s11_db": worst(standard), "monte_carlo_p95_worst_band_s11_db": float(np.percentile(monte, 95)),
                "worst_corner_s11_db": corner, "synthetic_s1p_fit_nh_pf": (synthetic_fit * [1e9, 1e12]).tolist(),
                "synthetic_s1p_quality": network_quality(restored)}

    def lowpass(self):
        base = "lowpass_filter"
        values = lowpass_elements(5, F_MATCH, Z0)
        standard = np.array([5.6e-9, 5.6e-12, 18e-9, 5.6e-12, 5.6e-9])
        names = ("L1", "C1", "L2", "C2", "L3")
        omega0 = 2 * np.pi * F_MATCH
        ideal_stages, practical_stages = [], []
        for i, (name, nominal, picked) in enumerate(zip(names, values, standard, strict=True)):
            is_series = i % 2 == 0
            topology = "series" if is_series else "shunt"
            ideal_stages.append((topology, [[(name, nominal)]]))
            esr = omega0 * picked / 50 if is_series else 1 / (omega0 * picked * 250)
            parasitic = [] if is_series else [(f"Lpkg{i}", 0.22e-9)]
            practical_stages.append((topology, [[(name, picked), (f"Rloss{i}", esr), *parasitic]]))
        args = (100e6, 3e9, 581)
        ideal = self.solve(base, ladder("lowpass_ideal", ideal_stages, *args))
        practical = self.solve(base, ladder("lowpass_standard_lossy", practical_stages, *args))
        theory = -10 * np.log10(1 + (ideal.f / F_MATCH) ** 10)
        discrepancy = float(np.max(abs(db(ideal.s[:, 1, 0]) - theory)))
        if discrepancy > 1e-5:
            raise RuntimeError(f"Butterworth simulation disagrees by {discrepancy:g} dB")

        omega = 2 * np.pi * ideal.f
        idx = int(np.argmin(abs(ideal.f - F_MATCH)))

        def tolerance_response(parts):
            stages = []
            for i, val in enumerate(parts):
                if i % 2 == 0:
                    z = 1j * omega * val + omega0 * val / 50
                    # Sensitivity-only winding capacitance, excluded from the native lossy case.
                    z = 1 / (1 / z + 1j * omega * 0.10e-12)
                    stages.append((True, z))
                else:
                    z = 1 / (1j * omega * val) + 1 / (omega0 * val * 250) + 1j * omega * 0.22e-9
                    stages.append((False, 1 / z))
            return ladder_transfer(stages)[0]

        draws = tolerance_samples(standard, 0.05, 1000, 916)
        cutoff_samples = [float(db(tolerance_response(values)[idx])) for values in draws]
        np.savetxt(self.output / base / "monte_carlo_cutoff_s21.csv", cutoff_samples,
                   header="s21_at_915MHz_db", comments="")
        for index, title in ((1, "Transmission"), (0, "Input reflection")):
            curves = {"Ideal simulation": db(ideal.s[:, index, 0]),
                      "Lossy, standard values": db(practical.s[:, index, 0])}
            if index == 1:
                curves["Butterworth theory"] = theory
            frequency_plot(self.output / base / (title.split()[0].lower() + ".png"),
                           ideal.f, curves, "Magnitude (dB)", "915 MHz low-pass: " + title)
        stop = int(np.argmin(abs(ideal.f - 2e9)))
        return {"ideal_lc_si": values.tolist(), "standard_lc_si": standard.tolist(),
                "cutoff_s21_db": float(db(ideal.s[idx, 1, 0])), "max_ideal_vs_theory_db": discrepancy,
                "standard_cutoff_s21_db": float(db(practical.s[idx, 1, 0])),
                "ideal_s21_at_2GHz_db": float(db(ideal.s[stop, 1, 0])),
                "standard_s21_at_2GHz_db": float(db(practical.s[stop, 1, 0])),
                "tolerance_cutoff_s21_p05_p95_db": np.percentile(cutoff_samples, [5, 95]).tolist()}

    def bandpass(self):
        base = "bandpass_filter_2450MHz"
        low, high = 2.40e9, 2.50e9
        elements = bandpass_elements(low, high, Z0)
        values = np.asarray(elements).ravel()
        # Compare a compact lumped feasibility case with the same values at finite Q.
        q_l, q_c = 40, 200
        omega0 = 2 * np.pi * np.sqrt(low * high)
        native = []
        for lossy in (False, True):
            stages = []
            for index, (l, c) in enumerate(elements, 1):
                ind = [(f"L{index}", l)]
                cap = [(f"C{index}", c)]
                if lossy:
                    ind += [(f"RL{index}", omega0 * l / q_l)]
                    cap += [(f"RC{index}", 1 / (omega0 * c * q_c))]
                    cap += [(f"LESL{index}", 0.15e-9)]
                stages.append(("series", [ind + cap]) if index % 2 else ("shunt", [ind, cap]))
            name = "bandpass_lossy" if lossy else "bandpass_ideal"
            native.append(self.solve(base, ladder(name, stages, 2.1e9, 2.8e9, 1401)))
        ideal, practical = native
        band = (ideal.f >= low) & (ideal.f <= high)
        if np.max(-db(ideal.s[band, 1, 0])) > 2 or np.max(db(ideal.s[band, 0, 0])) > -15:
            raise RuntimeError("Ideal bandpass failed flatness or match targets")

        def realized(parts, f):
            omega = 2 * np.pi * f
            stages = []
            for i, (inductor, capacitor) in enumerate(np.reshape(parts, (-1, 2))):
                zl = 1j * omega * inductor + omega0 * inductor / q_l
                zc = 1 / (1j * omega * capacitor) + 1 / (omega0 * capacitor * q_c) + 1j * omega * 0.15e-9
                stages.append((i % 2 == 0, zl + zc if i % 2 == 0 else 1 / zl + 1 / zc))
            return ladder_transfer(stages)

        real_s21, _ = realized(values, ideal.f)
        np.testing.assert_allclose(practical.s[:, 1, 0], real_s21, atol=2e-6)

        def worst_loss(parts):
            return float(np.max(-db(realized(parts, ideal.f[band])[0])))

        draws = tolerance_samples(values, 0.02, 1500, 2450)
        monte = [worst_loss(x) for x in draws]
        np.savetxt(self.output / base / "monte_carlo_passband_insertion_loss.csv", monte,
                   header="worst_passband_insertion_loss_db", comments="")
        for ix, label in ((1, "S21"), (0, "S11")):
            frequency_plot(self.output / base / f"{label.lower()}.png", ideal.f,
                           {"Ideal": db(ideal.s[:, ix, 0]), "Lossy": db(practical.s[:, ix, 0])},
                           "Magnitude (dB)", "2.45 GHz band-pass: " + label)
        frequency_plot(self.output / base / "group_delay.png", ideal.f,
                       {"Ideal": ideal.group_delay[:, 1, 0].real * 1e9,
                        "Lossy": practical.group_delay[:, 1, 0].real * 1e9}, "Group delay (ns)", "2.45 GHz band-pass")

        def metrics(network):
            s21 = db(network.s[:, 1, 0])
            guards = [int(np.argmin(abs(network.f - x))) for x in (2.30e9, 2.60e9)]
            return {"worst_passband_insertion_loss_db": float(-s21[band].min()),
                    "passband_ripple_db": float(np.ptp(s21[band])),
                    "worst_passband_s11_db": float(db(network.s[band, 0, 0]).max()),
                    "stopband_s21_at_2300_2600MHz_db": s21[guards].tolist(),
                    "passband_group_delay_range_ns": (np.array([min(network.group_delay[band, 1, 0].real),
                                                               max(network.group_delay[band, 1, 0].real)]) * 1e9).tolist()}

        return {"ideal_resonators_l_h_c_f": values.reshape(-1, 2).tolist(), "ideal": metrics(ideal),
                "lossy": metrics(practical), "manufacturing_tolerance_p95_worst_loss_db": float(np.percentile(monte, 95)),
                "loss_sensitivity_db_per_fractional_delta": sensitivity(values, worst_loss)}

    def wilkinson(self):
        base = "wilkinson_divider"
        ideal = self.solve(base, wilkinson("wilkinson_ideal"))
        center = int(np.argmin(abs(ideal.f - F_WILKINSON)))
        settings = dict(er=3.48, height_m=0.000762, copper_m=35e-6, tan_delta=0.0037)
        frequency = Frequency.from_f([F_WILKINSON], unit="Hz")

        def line(width):
            return MLine(frequency=frequency, w=width, h=settings["height_m"], ep_r=settings["er"],
                         t=settings["copper_m"], tand=settings["tan_delta"], rho=1.72e-8, diel="frequencyinvariant",
                         compatibility_mode="qucs")

        width = brentq(lambda w: line(w).z0[0].real - 50*np.sqrt(2), 0.1e-3, 2e-3)
        length = float(np.pi / (2 * line(width).gamma[0].imag))
        physical = self.solve(base, wilkinson("wilkinson_microstrip", width_m=width, length_m=length, **settings))
        cases = {"physical": physical}
        for name, variant in {
                "er_high": {"er": settings["er"] + 0.10},
                "substrate_thick": {"height_m": settings["height_m"] * 1.1},
                "copper_thin": {"copper_m": 18e-6},
                "dielectric_lossless": {"tan_delta": 0},
                "lower_conductor_resistivity": {"resistivity_ohm_m": 0.86e-8},
                "trace_etched_narrow": {"width_m": width - 40e-6},
                "length_long": {"length_m": length + 60e-6},
                "microstrip_tee": {"discontinuity": True},
        }.items():
            args = {"width_m": width, "length_m": length, **settings, **variant}
            cases[name] = self.solve(base, wilkinson("wilkinson_" + name, **args))

        def readings(network):
            s = network.s[center]
            return {"s11_db": float(db(s[0, 0])), "s22_db": float(db(s[1, 1])),
                    "s33_db": float(db(s[2, 2])), "s21_db": float(db(s[1, 0])),
                    "s31_db": float(db(s[2, 0])), "s32_db": float(db(s[2, 1])),
                    "relative_phase_deg": float(np.angle(s[1, 0] / s[2, 0], deg=True)),
                    "sum_outgoing_power_port_1": float(np.sum(abs(s[:, 0]) ** 2)), **network_quality(network)}

        values = readings(ideal)
        assert values["s11_db"] < -65 and values["s32_db"] < -65
        assert abs(values["s21_db"] + 3.0103) < 1e-3 and abs(values["relative_phase_deg"]) < 1e-4
        fever = cases["microstrip_tee"]
        if abs(fever.s[center, 1, 0]) < 0.3 or abs(fever.s[center, 2, 0]) < 0.3:
            raise RuntimeError("The tee schematic likely has an unconnected branch")
        frequency_plot(self.output / base / "wilkinson.png", ideal.f,
                       {"Ideal S21": db(ideal.s[:, 1, 0]), "Physical S21": db(physical.s[:, 1, 0]),
                        "Ideal S32": db(ideal.s[:, 2, 1]), "Physical S32": db(physical.s[:, 2, 1])},
                       "Magnitude (dB)", "2.45 GHz Wilkinson divider")
        return {"width_mm": width * 1e3, "length_mm": length * 1e3, "substrate": settings,
                "ideal": values, "variants": {name: readings(data) for name, data in cases.items()}}

    def nonlinear(self):
        base = "nonlinear_rf"
        source = self.workspace / "software/qucs-s-source/examples"
        upstream_sch = source / "qucsator/RF/Miscellaneous/diode_hb.sch"
        official = self.output / base / "qucsator_official"
        official.mkdir(parents=True, exist_ok=True)
        summary = {}
        for harmonics in (8, 16, 32):
            folder = official / str(harmonics)
            folder.mkdir()
            drawing = folder / "diode_hb.sch"
            content = upstream_sch.read_text()
            old = re.compile(r'("1 GHz" 1 )"8"( 1)')
            if not old.search(content):
                raise ValueError("Could not identify official HB harmonic count")
            drawing.write_text(old.sub(r'\g<1>"' + str(harmonics) + r'"\2', content, count=1), encoding="utf-8")
            result = run(drawing, folder / "results", "qucsator_rf", self.installation, timeout=30)
            t = result.axes["time"]
            transient = result.values["Node3.Vt"]
            h = result.values["Node3.Vb"]
            harmonics_hz = np.array([1e9, 2e9, 3e9])
            s = (t >= 1e-9) & (t <= 4e-9)
            tt, vv = t[s], transient[s]
            # Compare amplitudes over coherent periods using interpolation at exact boundaries.
            uniform_t = np.linspace(1e-9, 4e-9, 768, endpoint=False)
            uniform_v = np.interp(uniform_t, np.r_[t[:1], tt, t[-1:]], np.r_[transient[:1], vv, transient[-1:]])
            fft = 2 * np.abs(np.fft.rfft(uniform_v)) / len(uniform_v)
            peaks = []
            for harmonic_hz in harmonics_hz:
                h_index = int(np.argmin(abs(result.axes["hbfrequency"] - harmonic_hz)))
                peaks.append(float(abs(h[h_index])))
            summary[str(harmonics)] = {"harmonics_v_abs_dataset": peaks, "transient_fft_v_peak": fft[[3, 6, 9]].tolist()}

        xyce = self.workspace / "software/xyce-7.10/bin/Xyce.exe"
        if xyce.is_file():
            folder = self.output / base / "xyce_official"
            folder.mkdir()
            drawing = source / "xyce/hb-test.sch"
            netlist = folder / "diode.cir"
            invoke([self.installation.qucs_s, "-n", "--xyce", "-i", drawing, "-o", netlist],
                   folder, folder / "netlist.log", 30)
            invoke([xyce, netlist], folder, folder / "simulation.log", 30)
            fd = folder / "diode.cir.HB.FD.prn"
            if not fd.is_file():
                raise RuntimeError("Xyce harmonic balance output missing")
            with fd.open() as raw:
                rows = [row.split() for row in raw if re.match(r"^\s*\d", row)]
            samples = {float(row[1]): abs(complex(float(row[6]), float(row[7]))) for row in rows}
            summary["xyce"] = {"fundamental_hz": 1e6, "positive_harmonics_node3_v_abs_coefficient":
                               [samples[k * 1e6] for k in (1, 2, 3)]}
        return summary


def execute(workspace, installation):
    suite = ReferenceSuite(workspace, installation)
    results = {}
    for name in ("divider", "matching", "lowpass", "bandpass", "wilkinson", "nonlinear"):
        try:
            results[name] = getattr(suite, name)()
        except Exception as exc:
            results[name] = {"error": str(exc)}
            import traceback
            traceback.print_exc()
        (suite.output / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    latest = workspace / "results/latest_reference.txt"
    latest.write_text(suite.output.relative_to(workspace).as_posix() + "\n", encoding="utf-8")
    if any("error" in section for section in results.values()):
        raise RuntimeError(f"Review incomplete benchmark runs in {suite.output / 'summary.json'}")
    return suite.output
