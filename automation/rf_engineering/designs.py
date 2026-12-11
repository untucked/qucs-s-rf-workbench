"""Native layouts for RF reference circuits."""
from math import sqrt
from scipy.constants import c

from .schematic import Schematic


def rf_plots(sch: Schematic, ports: int, x: int, y: int = 320) -> None:
    entries = ["S11_dB=dB(S[1,1])"]
    traces = ["S11_dB"]
    if ports > 1:
        entries.append("S21_dB=dB(S[2,1])")
        traces.append("S21_dB")
    if ports == 3:
        entries.append("S31_dB=dB(S[3,1])")
        traces.append("S31_dB")
    sch.equation("Eqn1", 330, 393, entries)
    sch.cartesian(x, y, traces)
    sch.smith(x, y + 300)


def antenna_match(name: str, l_h: float, c_f: float, load_c_f: float | None, *,
                  load_r_ohm=25.0, l_esr=0.0, c_esr=0.0, start_hz=800e6,
                  stop_hz=1000e6, points=401, touchstone_s1p: str | None = None) -> Schematic:
    sch = Schematic(name)
    sch.port(1, 50, 100)
    sch.wire((50, 100), (160, 100))
    sch.lumped("C1", 160, 180, c_f, vertical=True)
    sch.wire((160, 100), (160, 150))
    if c_esr:
        sch.wire((160, 210), (160, 220))
        sch.lumped("R3", 160, 250, c_esr, vertical=True)
        sch.ground(160, 280)
    else:
        sch.ground(160, 210)
    sch.lumped("L1", 260, 100, l_h)
    sch.wire((160, 100), (230, 100))
    last = (290, 100)
    if l_esr:
        sch.lumped("R2", 360, 100, l_esr)
        sch.wire(last, (330, 100))
        last = (390, 100)
    if touchstone_s1p is None:
        if load_c_f is None:
            raise ValueError("Supply a load capacitance or a local S1P filename")
        sch.lumped("Rload", 460, 100, load_r_ohm)
        sch.wire(last, (430, 100))
        sch.lumped("Cload", 560, 100, load_c_f)
        sch.wire((490, 100), (530, 100))
        sch.wire((590, 100), (620, 100))
        sch.ground(620, 100)
    else:
        sch.component("SPfile", "Antenna", 480, 100,
                      [(touchstone_s1p, True), ("rectangular", False), ("linear", False),
                       ("open", False), ("1", False)], offset=(-25, -46))
        sch.wire(last, (450, 100))
        sch.ground(480, 130)
    sch.sp(start_hz, stop_hz, points)
    rf_plots(sch, 1, 740)
    return sch


def ladder(name: str, stages: list[tuple], start_hz: float, stop_hz: float, points: int) -> Schematic:
    """Stages are series chains or grounded branches of (named R/L/C, SI value) pairs."""
    sch = Schematic(name)
    y = 100
    x = 40
    sch.port(1, x, y)
    for topology, branches in stages:
        if topology == "series":
            for component, value in branches[0]:
                sch.lumped(component, x + 80, y, value)
                sch.wire((x, y), (x + 50, y))
                x += 110
        elif topology == "shunt":
            for branch in branches:
                junction = x + 70
                sch.wire((x, y), (junction, y))
                last = y
                for component, value in branch:
                    sch.lumped(component, junction, last + 70, value, vertical=True)
                    sch.wire((junction, last), (junction, last + 40))
                    last += 100
                sch.ground(junction, last)
                x = junction
        else:
            raise ValueError(f"Unknown ladder stage {topology}")
    sch.wire((x, y), (x + 110, y))
    sch.port(2, x + 110, y)
    sch.sp(start_hz, stop_hz, points, y=440)
    rf_plots(sch, 2, x + 225)
    return sch


def wilkinson(name: str, center_hz=2.45e9, *, width_m=None, length_m=None, er=3.48, height_m=0.000762,
              copper_m=35e-6, tan_delta=0.0037, resistivity_ohm_m=1.72e-8, discontinuity=False) -> Schematic:
    sch = Schematic(name)
    sch.port(1, 50, 150)
    sch.port(2, 560, 80)
    sch.port(3, 560, 220)
    physical = width_m is not None and length_m is not None
    if physical:
        sch.component("SUBST", "Board", 360, 335, [(value, True) for value in
                      (er, f"{height_m * 1e3:.9g} mm", f"{copper_m * 1e3:.9g} mm",
                       tan_delta, resistivity_ohm_m, 0)])
    junction_x = 220
    if discontinuity:
        if not physical:
            raise ValueError("A microstrip tee model needs a substrate and dimensions")
        sch.component("MTEE", "Tee", junction_x, 150, [("Board", True), (f"{width_m * 1e3:.9g} mm", True),
                      (f"{width_m * 1e3:.9g} mm", True), (f"{1450 * width_m:.9g} mm", True),
                      ("Hammerstad", False), ("Kirschning", False), ("26.85", False),
                      ("showNumbers", False)], vertical=True)
        # Rotation 1 maps the stem to the right. Rotate 3 to route it to the left.
        sch.components[-1] = sch.components[-1].replace("15 -26 0 1", "15 -26 0 3", 1)
        sch.wire((50, 150), (junction_x - 30, 150))
        sch.wire((junction_x, 80), (junction_x, 120))
        sch.wire((junction_x, 180), (junction_x, 220))
    else:
        sch.wire((50, 150), (junction_x, 150))
        sch.wire((junction_x, 80), (junction_x, 150))
        sch.wire((junction_x, 150), (junction_x, 220))
    for index, y in enumerate((80, 220), 1):
        if physical:
            sch.component("MLIN", f"Line{index}", 330, y, [
                ("Board", True), (f"{width_m * 1e3:.9g} mm", True), (f"{length_m * 1e3:.9g} mm", True),
                ("Hammerstad", False), ("Kirschning", False), ("26.85", False),
            ])
        else:
            sch.component("TLIN", f"Line{index}", 330, y, [
                (f"{50 * sqrt(2):.10g} Ohm", True), (f"{1e3 * c / (4 * center_hz):.10g} mm", True),
                ("0 dB", False), ("26.85", False),
            ])
        sch.wire((junction_x, y), (300, y))
        sch.wire((360, y), (460, y))
        sch.wire((460, y), (560, y))
    sch.lumped("R1", 460, 150, 100, vertical=True)
    sch.wire((460, 80), (460, 120))
    sch.wire((460, 180), (460, 220))
    sch.sp(1.8e9, 3.1e9, 521, y=370)
    rf_plots(sch, 3, 730)
    return sch
