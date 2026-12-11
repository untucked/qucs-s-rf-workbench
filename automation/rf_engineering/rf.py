"""RF synthesis and analysis using SI units and scikit-rf networks."""
import math
from pathlib import Path
import re

import numpy as np
from scipy.optimize import differential_evolution
import skrf as rf


def db(value, floor_db: float = -300):
    return 20 * np.log10(np.maximum(np.abs(value), 10 ** (floor_db / 20)))


def vswr(gamma):
    magnitude = np.abs(gamma)
    result = np.full(magnitude.shape, np.inf)
    np.divide(1 + magnitude, 1 - magnitude, out=result, where=magnitude < 1)
    return result


def matching_solutions(load_ohm: complex, reference_ohm: float) -> list[dict]:
    """Return L-network series reactance in ohms and shunt susceptance in siemens."""
    if load_ohm.real <= 0 or reference_ohm <= 0:
        raise ValueError("Load resistance and reference impedance must be positive")
    result = []
    if load_ohm.real <= reference_ohm:
        reactance = math.sqrt(load_ohm.real * (reference_ohm - load_ohm.real))
        for value in sorted({reactance, -reactance}, reverse=True):
            result.append({"shunt": "input", "series_X_ohm": value - load_ohm.imag,
                           "shunt_B_siemens": value / (reference_ohm * load_ohm.real)})
    admittance = 1 / load_ohm
    if admittance.real <= 1 / reference_ohm:
        susceptance = math.sqrt(admittance.real * (1 / reference_ohm - admittance.real))
        for value in sorted({susceptance, -susceptance}, reverse=True):
            result.append({"shunt": "load", "series_X_ohm": value * reference_ohm / admittance.real,
                           "shunt_B_siemens": value - admittance.imag})
    return result


def input_shunt_lc(load_z, frequencies_hz, inductance_h, capacitance_f, *, q_l=np.inf, q_c=np.inf):
    omega = 2 * np.pi * np.asarray(frequencies_hz)
    series_l = omega * inductance_h * (1 / q_l + 1j)
    shunt_c = (1 / q_c - 1j) / (omega * capacitance_f)
    return 1 / (1 / (load_z + series_l) + 1 / shunt_c)


def optimize_match(load_z, frequencies_hz, bounds_si, *, z0_ohm=50, q_l=np.inf, q_c=np.inf, seed=915):
    """Minimize the worst reflection magnitude over the supplied frequency grid."""
    bounds_scaled = [(low * scale, high * scale)
                     for (low, high), scale in zip(bounds_si, (1e9, 1e12), strict=True)]

    def objective(values):
        z = input_shunt_lc(load_z, frequencies_hz, values[0] * 1e-9, values[1] * 1e-12, q_l=q_l, q_c=q_c)
        return float(np.max(np.abs((z - z0_ohm) / (z + z0_ohm))))

    solution = differential_evolution(objective, bounds_scaled, rng=seed, tol=1e-8)
    if not solution.success:
        raise RuntimeError(solution.message)
    return np.array(solution.x) * [1e-9, 1e-12], float(solution.fun)


def butterworth_coefficients(order: int) -> np.ndarray:
    if order < 1:
        raise ValueError("Filter order must be positive")
    return 2 * np.sin((2 * np.arange(1, order + 1) - 1) * np.pi / (2 * order))


def chebyshev_coefficients_odd(order: int, ripple_db: float) -> np.ndarray:
    if order < 1 or order % 2 == 0 or ripple_db <= 0:
        raise ValueError("Use positive ripple and an odd order for equal terminations")
    epsilon = math.sqrt(10 ** (ripple_db / 10) - 1)
    gamma = math.sinh(math.asinh(1 / epsilon) / order)
    k = np.arange(1, order + 1)
    a = np.sin((2 * k - 1) * np.pi / (2 * order))
    b = gamma ** 2 + np.sin(k * np.pi / order) ** 2
    g = [2 * a[0] / gamma]
    for index in range(1, order):
        g.append(4 * a[index - 1] * a[index] / (b[index - 1] * g[-1]))
    return np.array(g)


def lowpass_elements(order: int, cutoff_hz: float, z0_ohm: float) -> np.ndarray:
    return butterworth_coefficients(order) * np.array(
        [z0_ohm if k % 2 == 0 else 1 / z0_ohm for k in range(order)]
    ) / (2 * np.pi * cutoff_hz)


def bandpass_elements(low_hz: float, high_hz: float, z0_ohm: float, order=3, ripple_db=0.1):
    """Alternating series LC and shunt parallel LC, returned as (henries, farads)."""
    omega = 2 * np.pi * math.sqrt(low_hz * high_hz)
    bw_rad = 2 * np.pi * (high_hz - low_hz)
    result = []
    for index, coefficient in enumerate(chebyshev_coefficients_odd(order, ripple_db)):
        if index % 2 == 0:
            l = z0_ohm * coefficient / bw_rad
            c = 1 / (omega**2 * l)
        else:
            c = coefficient / (z0_ohm * bw_rad)
            l = 1 / (omega**2 * c)
        result.append((l, c))
    return result


def ladder_transfer(series_and_shunt, z0=50):
    """Calculate complex S21 and S11 for cascaded series Z / shunt Y stages."""
    a, b, c, d = 1, 0, 0, 1
    for series, value in series_and_shunt:
        if series:
            b, d = a * value + b, c * value + d
        else:
            a, c = a + b * value, c + d * value
    den = a + b / z0 + c * z0 + d
    return 2 / den, (a + b / z0 - c * z0 - d) / den


def import_touchstone(path: Path, max_bytes=16_000_000) -> rf.Network:
    if not re.fullmatch(r"\.s([1-9]|1[0-6])p", path.suffix, re.I):
        raise ValueError("Expected a Touchstone .s1p to .s16p file")
    if path.stat().st_size > max_bytes:
        raise ValueError("Touchstone file exceeds the byte limit")
    network = rf.Network(path)
    if len(network.f) < 2 or not np.isfinite(network.s).all() or not np.isfinite(network.z0).all():
        raise ValueError("Touchstone must contain at least two finite samples")
    if not np.all(np.diff(network.f) > 0):
        raise ValueError("Touchstone frequencies must increase strictly")
    return network


def export_touchstone(network: rf.Network, path: Path) -> Path:
    ext = f".s{network.nports}p"
    if path.suffix.lower() != ext:
        raise ValueError(f"Expected {ext} for {network.nports} ports")
    content = network.write_touchstone(filename=path.name, return_string=True, form="ri")
    with path.open("x", encoding="ascii", newline="\n") as file:
        file.write("\n".join(line.rstrip() for line in content.splitlines()) + "\n")
    return path


def network_on_grid(network: rf.Network, frequency_hz, z0_ohm=50) -> rf.Network:
    frequency_hz = np.atleast_1d(frequency_hz)
    if (not len(frequency_hz) or np.any(np.diff(frequency_hz) <= 0) or
            frequency_hz.min() < network.f[0] or frequency_hz.max() > network.f[-1]):
        raise ValueError("Use an increasing grid within the Touchstone frequency span")
    aligned = network.interpolate(rf.Frequency.from_f(frequency_hz, unit="Hz"))
    aligned.renormalize(z0_ohm)
    return aligned


def network_quality(network: rf.Network) -> dict:
    singular = np.linalg.svd(network.s, compute_uv=False)[..., 0]
    return {"max_singular_value": float(singular.max()),
            "passive_at_all_samples": bool(np.all(singular <= 1 + 1e-9)),
            "max_reciprocity_error": float(np.max(np.abs(network.s - network.s.swapaxes(1, 2))))}


def analyze_two_port(network: rf.Network) -> dict:
    if network.nports != 2:
        raise ValueError("Two-port analysis requires an S2P network")
    delta = np.linalg.det(network.s)
    matched_gain = np.abs(network.s[:, 1, 0]) ** 2
    k = network.stability
    return {
        "ABCD": network.a, "Z_ohm": network.z, "Y_siemens": network.y,
        "group_delay_s": network.group_delay[:, 1, 0],
        "input_return_loss_db": -db(network.s[:, 0, 0]),
        "insertion_loss_db": -db(network.s[:, 1, 0]),
        "reverse_isolation_db": -db(network.s[:, 0, 1]),
        "matched_transducer_gain_linear": matched_gain, "rollet_K": k, "abs_delta": np.abs(delta),
        "unconditionally_stable": (k > 1) & (np.abs(delta) < 1),
    }


def stability_circle(network: rf.Network, target_port: int, points: int = 101):
    return network.stability_circle(target_port, npoints=points)


def gains(network: rf.Network, gamma_source=0j, gamma_load=0j):
    """Return operating, available and transducer power gain for passive terminations."""
    if network.nports != 2 or abs(gamma_source) >= 1 or abs(gamma_load) >= 1:
        raise ValueError("Expected a two-port network and terminations inside the unit circle")
    s11, s12, s21, s22 = (network.s[:, i, j] for i, j in ((0, 0), (0, 1), (1, 0), (1, 1)))
    input_reflection = s11 + s12 * s21 * gamma_load / (1 - s22 * gamma_load)
    output_reflection = s22 + s12 * s21 * gamma_source / (1 - s11 * gamma_source)
    operating = np.where(abs(input_reflection) < 1, abs(s21)**2 * (1 - abs(gamma_load)**2) /
                         (abs(1 - s22 * gamma_load)**2 * (1 - abs(input_reflection)**2)), np.nan)
    available = np.where(abs(output_reflection) < 1, abs(s21)**2 * (1 - abs(gamma_source)**2) /
                         (abs(1 - s11 * gamma_source)**2 * (1 - abs(output_reflection)**2)), np.nan)
    transducer = abs(s21)**2 * (1 - abs(gamma_source)**2) * (1 - abs(gamma_load)**2) / (
        abs((1 - s11 * gamma_source) * (1 - s22 * gamma_load) - s12 * s21 * gamma_source * gamma_load)**2)
    return {"operating": operating, "available": available, "transducer": transducer}
