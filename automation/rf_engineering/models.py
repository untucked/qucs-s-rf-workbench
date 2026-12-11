"""Local component-model registration and imported S2P comparison."""
import hashlib
import json
from pathlib import Path
import re
import shutil

import numpy as np
from pydantic import BaseModel, ConfigDict, HttpUrl

from .environment import contained_path, validate_name
from .rf import import_touchstone, network_on_grid


class ModelProvenance(BaseModel):
    model_config = ConfigDict(extra="forbid")
    manufacturer: str
    part_number: str
    nominal_value: str
    tolerance: str
    package: str
    source_url: HttpUrl
    revision: str
    license_or_restrictions: str
    frequency_range_hz: tuple[float, float] | None = None
    q_note: str | None = None
    srf_hz: float | None = None


def import_model(source: Path, library: Path, key: str, provenance: ModelProvenance) -> Path:
    if source.stat().st_size > 16_000_000:
        raise ValueError("Model exceeds the byte limit")
    key = validate_name(key)
    suffix = source.suffix.lower()
    metadata = provenance.model_dump(mode="json")
    if suffix in {".lib", ".mod", ".cir", ".sub", ".sp"}:
        raw = source.read_bytes()
        text = raw.decode("utf-8-sig", errors="replace")
        models = re.findall(r"(?im)^\s*\.(model|subckt)\s+(\S+)", text)
        if not models:
            raise ValueError("The file has no SPICE .MODEL or .SUBCKT declaration")
        if re.search(r"(?im)^\s*\.(?:control|include|inc|lib)\b", text):
            raise ValueError("Register a self-contained model file without commands or nested includes")
        metadata.update(model_type="spice", definitions=models)
        category = "spice_models"
    else:
        network = import_touchstone(source)
        metadata.update(model_type="touchstone", ports=network.nports,
                        observed_frequency_range_hz=[float(network.f[0]), float(network.f[-1])])
        category = "touchstone"
    metadata["file_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    models_dir = contained_path(library, category)
    folder = contained_path(models_dir, key)
    folder.mkdir(parents=True, exist_ok=False)
    model = folder / (key + suffix)
    shutil.copyfile(source, model)
    (folder / "provenance.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return model


def compare_series_impedance(model: Path, frequency_hz, ideal_impedance, *, z0_ohm=50):
    """Compare full series-fixture S2P data against a lumped series impedance."""
    network = network_on_grid(import_touchstone(model), frequency_hz, z0_ohm)
    if network.nports != 2:
        raise ValueError("Use a two-port series fixture model")
    impedance = np.broadcast_to(np.asarray(ideal_impedance, dtype=complex), network.f.shape)
    analytical_s21 = 2 * z0_ohm / (2 * z0_ohm + impedance)
    return {"frequency_hz": network.f, "model_s21": network.s[:, 1, 0],
            "ideal_s21": analytical_s21, "complex_s21_error": network.s[:, 1, 0] - analytical_s21}
