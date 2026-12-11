"""Resolve workspace-relative files and installed executables."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re

NAME_PATTERN = r"[A-Za-z][A-Za-z0-9_]{0,47}"
WORKSPACE = Path(os.environ.get("RF_ENGINEERING_ROOT", Path(__file__).resolve().parents[2]))


def validate_name(name: str) -> str:
    if not re.fullmatch(NAME_PATTERN, name) or name.upper() in {
        "CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))
    }:
        raise ValueError(f"Invalid name: {name!r}")
    return name


def contained_path(root: Path, relative: str | Path) -> Path:
    root = root.resolve()
    candidate = Path(relative)
    if candidate.anchor or ".." in candidate.parts or any(":" in part for part in candidate.parts):
        raise ValueError("Use a relative path within the supplied directory")
    resolved = (root / candidate).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("Path resolves outside the supplied directory")
    return resolved


@dataclass(frozen=True)
class Installation:
    qucs_s: Path
    qucsator_rf: Path
    ngspice: Path
    max_timeout_seconds: int
    max_dataset_bytes: int

    @classmethod
    def load(cls, workspace: Path = WORKSPACE):
        settings = json.loads((workspace / "configuration/tools.json").read_text(encoding="utf-8"))
        return cls(
            *(contained_path(workspace, settings[key]) for key in ("qucs_s", "qucsator_rf", "ngspice")),
            int(settings["max_timeout_seconds"]),
            int(settings["max_dataset_bytes"]),
        )
