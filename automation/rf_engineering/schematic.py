"""Native Qucs-S schematic building and targeted property edits."""
from dataclasses import dataclass, field
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from .environment import validate_name

_VALUE = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?(?: ?[a-zA-Z]+)?")


def atom(value: str) -> str:
    if any(c in value for c in ['"', "\r", "\n", "<", ">"]):
        raise ValueError(f"Unsupported schematic property {value!r}")
    return value


@dataclass
class Schematic:
    name: str
    components: list[str] = field(default_factory=list)
    wires: list[str] = field(default_factory=list)
    diagrams: list[str] = field(default_factory=list)

    def __post_init__(self):
        validate_name(self.name)

    def component(self, kind: str, name: str, x: int, y: int, properties=(), *,
                  vertical: bool = False, offset=None) -> None:
        if name != "*":
            validate_name(name)
        if not re.fullmatch(r"\.?[A-Za-z_][A-Za-z_0-9]*", kind):
            raise ValueError("Invalid component type")
        dx, dy = offset or ((15, -26) if vertical else (-26, 16))
        props = "".join(f' "{atom(str(value))}" {int(show)}' for value, show in properties)
        self.components.append(f"<{kind} {name} 1 {x} {y} {dx} {dy} 0 {int(vertical)}{props}>")

    def wire(self, a: tuple[int, int], b: tuple[int, int], label: str = "") -> None:
        if a == b:
            return
        if a[0] != b[0] and a[1] != b[1]:
            raise ValueError("Qucs wires must be horizontal or vertical")
        a, b = sorted((a, b))
        dx, dy = (a[0] + 10, a[1] - 24) if label else (0, 0)
        if label:
            validate_name(label)
        self.wires.append(f'<{a[0]} {a[1]} {b[0]} {b[1]} "{label}" {dx} {dy} 0 "">')

    def ground(self, x: int, y: int) -> None:
        self.component("GND", "*", x, y, offset=(0, 0))

    def lumped(self, name: str, x: int, y: int, value_si: float, vertical=False) -> None:
        kind = name[0]
        if kind not in "RLC":
            raise ValueError("Lumped component name must start with R, L or C")
        options = {"R": [("26.85", False), ("0", False), ("0", False), ("26.85", False),
                         ("european", False)],
                   "L": [("", False)], "C": [("", False), ("neutral", False)]}
        if kind == "R":
            value = f"{value_si:.9g} Ohm"
        elif kind == "L":
            value = f"{value_si * 1e9:.9g} nH"
        else:
            value = f"{value_si * 1e12:.9g} pF"
        self.component(kind, name, x, y, [(value, True), *options[kind]], vertical=vertical)

    def port(self, index: int, x: int, pin_y: int, z0: float = 50) -> None:
        self.component("Pac", f"P{index}", x, pin_y + 30,
                       [(str(index), True), (f"{z0:g} Ohm", True), ("0 dBm", False),
                        ("1 GHz", False), ("26.85", False), ("true", False)], vertical=True)
        self.ground(x, pin_y + 60)

    def sp(self, start_hz: float, stop_hz: float, points: int, y=380) -> None:
        self.component(".SP", "SP1", 60, y,
                       [("lin", True), (f"{start_hz:.12g} Hz", True),
                        (f"{stop_hz:.12g} Hz", True), (points, True), ("no", False),
                        ("1", False), ("2", False), ("no", False), ("no", False)], offset=(0, 61))

    def equation(self, name: str, x: int, y: int, equations: list[str]) -> None:
        self.component("Eqn", name, x, y, [(eq, True) for eq in equations] + [("yes", False)])

    def smith(self, x: int, y: int, variable: str = "S[1,1]") -> None:
        self.diagrams.extend([
            f'<Smith {x} {y} 240 240 3 #c0c0c0 1 00 1 0 1 1 1 0 4 1 1 0 1 1 315 0 225 "" "" "">',
            f'<"{atom(variable)}" #005bcc 0 3 0 0 0>', "</Smith>",
        ])

    def cartesian(self, x: int, y: int, variables: list[str], *, scale_db: bool = True) -> None:
        axis = "0 -60 10 5" if scale_db else "1 0 1 10"
        self.diagrams.append(f'<Rect {x} {y} 380 240 3 #c0c0c0 1 00 1 0 1 1 {axis} 1 0 1 1 315 0 225 1 0 0 "" "" "">')
        for name, color in zip(variables, ("#005bcc", "#cb342b", "#0c7f57"), strict=False):
            self.diagrams.append(f'<"{atom(name)}" {color} 1 3 0 0 0>')
        self.diagrams.append("</Rect>")

    def render(self) -> str:
        sections = {
            "Properties": [
                "<View=-40,-80,1330,780,0.8,0,0>", "<Grid=10,10,1>",
                f"<DataSet={self.name}.dat>", f"<DataDisplay={self.name}.dpl>",
                "<OpenDisplay=0>", f"<Script={self.name}.m>", "<RunScript=0>", "<showFrame=0>",
            ],
            "Symbol": [], "Components": self.components, "Wires": self.wires,
            "Diagrams": self.diagrams, "Paintings": [],
        }
        content = ["<Qucs Schematic 26.2.0>"]
        for tag, rows in sections.items():
            content.extend([f"<{tag}>", *(f"  {row}" for row in rows), f"</{tag}>"])
        return "\n".join(content) + "\n"

    def save(self, path: Path) -> Path:
        if path.name != self.name + ".sch":
            raise ValueError("Schematic basename must match the dataset basename")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8", newline="\n") as file:
            file.write(self.render())
        return path


def inspect(path: Path) -> dict:
    if path.stat().st_size > 2_000_000:
        raise ValueError("Schematic exceeds the byte limit")
    source = path.read_text(encoding="utf-8-sig")
    if not source.startswith("<Qucs Schematic "):
        raise ValueError("Expected a native Qucs Schematic")
    components = re.search(r"<Components>(.*?)</Components>", source, re.S)
    wires = re.search(r"<Wires>(.*?)</Wires>", source, re.S)
    if not components or not wires:
        raise ValueError("Missing schematic sections")
    rows = re.findall(r'(?m)^\s*<(\S+) (\S+) ([^\n]*)>\s*$', components[1])
    return {
        "format": source.splitlines()[0],
        "components": [{"kind": kind, "name": name, "properties": re.findall(r'"([^"]*)"', rest)}
                       for kind, name, rest in rows],
        "wires": [line.strip() for line in wires[1].splitlines() if line.strip()],
    }


def set_lumped_value(path: Path, name: str, value: str) -> None:
    """Change the first property of one native R, L or C record in place."""
    validate_name(name)
    if not _VALUE.fullmatch(value):
        raise ValueError("Expected a number with an optional unit")
    with path.open(encoding="utf-8", newline="") as file:
        original = file.read()
    match = re.search(r"<Components>(.*?)</Components>", original, re.S)
    if match is None:
        raise ValueError("Missing Components section")
    pattern = re.compile(rf'(^[ \t]*<[RLC] {re.escape(name)} [^"\r\n]*")[^"\r\n]*(")', re.M)
    edited, count = pattern.subn(lambda m: m[1] + value + m[2], match[1])
    if count != 1:
        raise ValueError(f"Expected exactly one R/L/C component named {name}")
    with NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8", newline="") as tmp:
        tmp.write(original[:match.start(1)] + edited + original[match.end(1):])
    replacement = Path(tmp.name)
    try:
        replacement.replace(path)
    finally:
        replacement.unlink(missing_ok=True)


def voltage_divider(name="voltage_divider", input_v=10.0, series_ohm=1000.0,
                    shunt_ohm=1000.0) -> Schematic:
    sch = Schematic(name)
    sch.component("Vdc", "V1", 60, 140, [(f"{input_v:.12g} V", True)], vertical=True)
    sch.lumped("R1", 160, 110, series_ohm)
    sch.lumped("R2", 260, 160, shunt_ohm, vertical=True)
    sch.wire((60, 110), (130, 110), "vin")
    sch.wire((190, 110), (260, 110), "vout")
    sch.wire((260, 110), (260, 130))
    sch.ground(60, 170)
    sch.ground(260, 190)
    sch.component(".DC", "DC1", 60, 280,
                  [(v, False) for v in ("26.85", "0.001", "1 pA", "1 uV", "no", 150,
                                         "no", "none", "CroutLU")], offset=(0, 36))
    return sch
