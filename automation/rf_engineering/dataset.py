"""Read Qucs text datasets without dropping complex data."""
from dataclasses import dataclass
from pathlib import Path
import re

import numpy as np
import skrf as rf

_BLOCK = re.compile(r"<(indep|dep) (\S+)(?: ([^>]+))?>\s*(.*?)\s*</\1>", re.S)
_S = re.compile(r"S\[(\d+),(\d+)\]", re.I)


def parse_number(text: str) -> complex | float:
    if "j" not in text.lower():
        return float(text)
    return complex(re.sub(r"([+-])j(\S+)", r"\1\2j", text.lower()))


@dataclass
class Dataset:
    axes: dict[str, np.ndarray]
    values: dict[str, np.ndarray]
    dependencies: dict[str, list[str]]

    def network(self, z0_ohm: float = 50) -> rf.Network:
        entries = {tuple(map(int, m.groups())): values for key, values in self.values.items()
                   if (m := _S.fullmatch(key))}
        if not entries:
            raise ValueError("Dataset does not contain QucsatorRF S-parameters")
        nports = max(max(pair) for pair in entries)
        frequency = self.axes["frequency"]
        matrix = np.empty((len(frequency), nports, nports), dtype=complex)
        for i in range(nports):
            for j in range(nports):
                matrix[:, i, j] = entries[i + 1, j + 1]
        return rf.Network(f=frequency, s=matrix, z0=z0_ohm, f_unit="Hz")


def read_dataset(path: Path, max_bytes: int = 16_000_000) -> Dataset:
    if path.stat().st_size > max_bytes:
        raise ValueError("Dataset exceeds the byte limit")
    content = path.read_text(encoding="utf-8-sig", errors="strict")
    if not re.match(r"<Qucs Dataset ", content):
        raise ValueError("Expected a Qucs text dataset")
    result = Dataset({}, {}, {})
    for kind, name, metadata, body in _BLOCK.findall(content):
        data = np.array([parse_number(line.strip()) for line in body.splitlines() if line.strip()])
        if not len(data) or not np.isfinite(data).all():
            raise ValueError(f"Empty or nonfinite series {name}")
        if kind == "indep":
            if metadata and len(data) != int(metadata):
                raise ValueError(f"Incorrect point count for {name}")
            result.axes[name] = data
        else:
            result.values[name] = data
            result.dependencies[name] = metadata.split()
    if not (result.axes or result.values):
        raise ValueError("No Qucs dataset blocks found")
    for name, axes in result.dependencies.items():
        expected = np.prod([len(result.axes[axis]) for axis in axes], dtype=int)
        if len(result.values[name]) != expected:
            raise ValueError(f"Unexpected point count for {name}")
    return result
