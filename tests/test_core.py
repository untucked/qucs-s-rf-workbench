import numpy as np
import pytest
import skrf

from rf_engineering.environment import Installation, contained_path
from rf_engineering.rf import (db, export_touchstone, import_touchstone, input_shunt_lc,
                               ladder_transfer, lowpass_elements, matching_solutions, optimize_match,
                               analyze_two_port)
from rf_engineering.simulator import SimulationError, invoke, run
from rf_engineering.schematic import inspect, set_lumped_value, voltage_divider


def test_divider_netlist_and_simulation(tmp_path):
    schematic = voltage_divider().save(tmp_path / "voltage_divider.sch")
    result = run(schematic, tmp_path / "first", "ngspice", Installation.load())
    assert result.axes["ngspice/v(vout)"][0] == pytest.approx(5)
    netlist = (tmp_path / "first/circuit.cir").read_text()
    assert "V1 vin 0 DC 10" in netlist
    assert "R1 vin vout  1000" in netlist
    assert "R2 0 vout  1000" in netlist
    before = schematic.read_text()
    set_lumped_value(schematic, "R2", "2 kOhm")
    assert schematic.read_text() == before.replace('R2 1 260 160 15 -26 0 1 "1000 Ohm"',
                                                  'R2 1 260 160 15 -26 0 1 "2 kOhm"')
    assert len(inspect(schematic)["wires"]) == 3
    result = run(schematic, tmp_path / "second", "ngspice", Installation.load())
    assert result.axes["ngspice/v(vout)"][0] == pytest.approx(20/3, rel=1e-6)


def test_touchstone_and_rf_parameters(tmp_path):
    network = skrf.Network(f=[1e9, 2e9], s=[[[0, .5], [.5, 0]]] * 2, z0=50, f_unit="Hz")
    file = export_touchstone(network, tmp_path / "attenuator.s2p")
    restored = import_touchstone(file)
    metrics = analyze_two_port(restored)
    np.testing.assert_allclose(network.s, restored.s)
    np.testing.assert_allclose(metrics["Z_ohm"], [[[250/3, 200/3], [200/3, 250/3]]] * 2)
    np.testing.assert_allclose(metrics["matched_transducer_gain_linear"], [.25, .25])


def test_matching_synthesis_and_optimization():
    frequency = 915e6
    solutions = matching_solutions(25-30j, 50)
    main = next(s for s in solutions if s["shunt"] == "input" and s["shunt_B_siemens"] > 0)
    l_h = main["series_X_ohm"] / (2 * np.pi * frequency)
    c_f = main["shunt_B_siemens"] / (2 * np.pi * frequency)
    assert input_shunt_lc(25-30j, frequency, l_h, c_f) == pytest.approx(50)
    l_c, best = optimize_match(25-30j, [frequency], [(7e-9, 12e-9), (2e-12, 5e-12)])
    assert best < 1e-8
    np.testing.assert_allclose(l_c, [l_h, c_f], rtol=1e-6, atol=0)


def test_fifth_order_butterworth_at_cutoff():
    cutoff = 915e6
    scaled = lowpass_elements(5, cutoff, 50)
    stages = [(i % 2 == 0, 2j * np.pi * cutoff * value) for i, value in enumerate(scaled)]
    s21, s11 = ladder_transfer(stages)
    assert db(s21) == pytest.approx(-3.0102999566)
    assert abs(s21)**2 + abs(s11)**2 == pytest.approx(1.0)


def test_error_and_path_restrictions(tmp_path):
    with pytest.raises(ValueError):
        contained_path(tmp_path, "../escape.sch")
    with pytest.raises(ValueError):
        contained_path(tmp_path, "C:/outside.sch")
    with pytest.raises(ValueError):
        contained_path(tmp_path, "project:alternate.sch")
    installation = Installation.load()
    assert all(path.is_file() for path in (installation.qucs_s, installation.qucsator_rf, installation.ngspice))
    bad_netlist = tmp_path / "invalid.net"
    bad_netlist.write_text('UNKNOWN:bad n1 n2\n')
    with pytest.raises(SimulationError):
        invoke([installation.qucsator_rf, "-i", bad_netlist],
               tmp_path, tmp_path / "failed.log", 5)
    assert "Exit code:" in (tmp_path / "failed.log").read_text()
