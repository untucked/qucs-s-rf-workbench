"""Convert the ngspice text outputs emitted by Qucs-S control scripts."""
from pathlib import Path
import re


def convert_raw_files(folder: Path, output: Path, max_bytes: int) -> None:
    from .simulator import SimulationError

    content = ["<Qucs Dataset 26.2.0>"]
    op_files = sorted(folder.glob("spice4qucs.*.ngspice.dc.print"))
    for file in op_files:
        if file.stat().st_size > max_bytes:
            raise SimulationError("ngspice operating point exceeded the byte limit")
        for line in file.read_text(encoding="utf-8").splitlines():
            if match := re.fullmatch(r"\s*((?:v|i)\([^)]+\))\s*=\s*([-+0-9.eE]+)\s*", line):
                name, value = match.groups()
                content.extend([f"<indep ngspice/{name} 1>", value, "</indep>"])
    plot_files = sorted([*folder.glob("spice4qucs.*.plot"), *folder.glob("spice4qucs.*.raw")])
    for file in plot_files:
        if file.stat().st_size > max_bytes:
            raise SimulationError("ngspice plot exceeded the byte limit")
        data = file.read_text(encoding="utf-8")
        blocks = re.split(r"(?m)(?=^Title: )", data)
        for block_index, block in enumerate(filter(str.strip, blocks)):
            variable_match = re.search(r"No\. Variables:\s+(\d+)\s+No\. Points:\s+(\d+)", block)
            if not variable_match or "\nValues:\n" not in block:
                raise SimulationError(f"Expected ASCII ngspice plot in {file.name}")
            count, points = map(int, variable_match.groups())
            headers, body = block.split("\nValues:\n", 1)
            variable_rows = headers.split("Variables:\n")[-1].splitlines()
            variables = [fields[1] for line in variable_rows
                         if len(fields := line.split()) >= 3 and fields[0].isdigit()]
            tokens = body.split()
            if len(variables) != count or len(tokens) != (count + 1) * points:
                raise SimulationError(f"Invalid ASCII ngspice plot in {file.name}")
            prefix = file.name.split(".")[1] + (f"_{block_index}" if block_index else "")
            axis = f"{prefix}/{variables[0]}"
            for col, variable in enumerate(variables):
                heading = f"indep {axis} {points}" if col == 0 else f"dep {prefix}/{variable} {axis}"
                content.append("<" + heading + ">")
                for index in range(points):
                    sample = tokens[index * (count + 1) + col + 1]
                    if "," in sample:
                        real, imag = map(float, sample.split(","))
                        if col == 0 and imag == 0:
                            sample = f"{real:.17g}"
                        else:
                            sample = f"{real:.17g}{'+' if imag >= 0 else '-'}j{abs(imag):.17g}"
                    content.append(sample)
                content.append("</indep>" if col == 0 else "</dep>")
    if len(content) == 1:
        raise SimulationError("No supported ngspice result vectors were emitted by Qucs-S")
    output.write_text("\n".join(content) + "\n", encoding="utf-8")
