import pytest
import numpy as np

from rf_engineering.backend_checks import coplanar
from rf_engineering.designs import wilkinson
from rf_engineering.environment import Installation, WORKSPACE
from rf_engineering.models import ModelProvenance, import_model
from rf_engineering.rf import db
from rf_engineering.simulator import run
from rf_engineering.touchstone_workflow import fit_antenna


def test_wilkinson_quarter_wavelength_and_ports(tmp_path):
    path = wilkinson("wilkinson_ideal").save(tmp_path / "wilkinson_ideal.sch")
    network = run(path, tmp_path / "results", "qucsator_rf", Installation.load()).network()
    i = abs(network.f - 2.45e9).argmin()
    assert db(network.s[i, 0, 0]) < -100
    assert db(network.s[i, 2, 1]) < -100
    np.testing.assert_allclose(db(network.s[i, 1:, 0]), [-3.01029995664, -3.01029995664], atol=1e-5)


def test_coplanar_twoport(tmp_path):
    schematic = coplanar().save(tmp_path / "coplanar_line.sch")
    network = run(schematic, tmp_path / "results", "qucsator_rf", Installation.load()).network()
    assert network.nports == 2
    assert abs(network.s[:, 1, 0]).min() > 0.5
    assert network.is_passive()


def test_native_touchstone_exercises_real_solver(tmp_path):
    report = fit_antenna(WORKSPACE / "libraries/touchstone/synthetic_antenna.s1p",
                         tmp_path / "antenna_example_prj", (902e6, 928e6), Installation.load())
    assert report["analytical_worst_band_s11_db"] < -28
    assert report["simulator_max_complex_s11_error"] < 1e-7


def test_model_registration_is_local_and_validates_definitions(tmp_path):
    library = tmp_path / "libraries"
    model = tmp_path / "model.mod"
    model.write_text(".MODEL DTEST D(IS=1e-14)\n")
    provenance = ModelProvenance(manufacturer="Laboratory example", part_number="DTEST",
                                 nominal_value="diode", tolerance="unspecified", package="abstract",
                                 source_url="https://example.org/model", revision="test",
                                 license_or_restrictions="test fixture")
    path = import_model(model, library, "DTEST", provenance)
    assert path.read_bytes() == model.read_bytes()
    assert path.with_name("provenance.json").is_file()
    model.write_text(".include other.cir\n.MODEL DTEST D(IS=1e-14)\n")
    with pytest.raises(ValueError):
        import_model(model, library, "DTEST2", provenance)
