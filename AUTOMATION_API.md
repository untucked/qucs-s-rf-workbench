# Automation API

The source is under `automation/rf_engineering`. Use `PYTHONPATH=automation` from the workspace or install the local package into `.venv`.

| Module | Entry points |
| --- | --- |
| `schematic`, `designs` | `Schematic.component`, `wire`, `ground`, `port`, `lumped`, `sp`, `equation`, plots and `save`. Voltage divider, ladder, matching and Wilkinson builders. `inspect` and `set_lumped_value` for targeted existing-file edits. |
| `simulator`, `spice_raw`, `dataset` | `generate_netlist`, `run`, `read_dataset` and `Dataset.network`. Timeouts, captured logs, selected ngspice ASCII files, and complex datasets. |
| `rf` | L-network solutions, LC prototype synthesis, ABCD ladder response, VSWR, return and insertion losses, gains, stability, and Touchstone processing. Scikit-rf networks provide additional conversions and cascades. |
| `optimization` | Discrete candidate search, sensitivity, uniform seeded samples, and exact corners for a small number of components. A scalar objective may combine explicit weighted terms. |
| `plots` | Smith charts, Cartesian engineering plots, and CSV export with real and imaginary columns. |
| `models`, `touchstone_workflow` | Local model intake and provenance, ideal-series versus model comparison, and native matching for an EM or VNA S1P. |

## Native formats and command lines

A Qucs-S 26.2.0 `.sch` file has Properties, Symbol, Components, Wires, Diagrams and Paintings sections. Component records store type, instance name, state, canvas position, label offset, orientation, then quoted properties and visibility flags. The released C++ files under `qucs/components/` define property order and pin placement. A reusable subcircuit is a separate `.sch` with named port records and an optional custom symbol. Source and built-in component libraries include native `.lib` and SPICE forms.

Controller records configure each analysis, and Properties names its dataset and optional `.dpl` display. `<Diagrams>` references vector names and graph geometry. A text `.dat` records independent and dependent vectors, including complex entries in `real+jimag` or `real-jimag` form. Qucs-S may write backend-specific dataset suffixes. The adapter preserves the raw ngspice output and normalizes supported ASCII analysis blocks, including repeats. A companion `.cir.res` file maps sweep values to raw blocks.

| Program | Batch commands verified |
| --- | --- |
| Qucs-S | `qucs-s -n -i source.sch -o netlist.net` for QucsatorRF. Add `--ngspice` or `--xyce` to select the corresponding netlist format. The installed help describes `--run` for ngspice/Xyce and `-p -i source.sch -o output.png` for printing. |
| QucsatorRF | `qucsator_rf -i netlist.net -o result.dat`. The tool lists `-h`, `-v` and `-c`. |
| ngspice | `ngspice_con -n -b circuit.cir`. `-n` keeps the run independent of local and user spiceinit files. |
| Xyce | `Xyce.exe diode.cir` and `Xyce.exe -v`. Official HB outputs include `.HB.FD.prn` and `.HB.TD.prn`. |

Use `Schematic.wire` for explicit orthogonal connections and confirm the emitted connectivity in the netlist. Generator operations cover the demonstrated models and low-level native records. General autorouting and backend-independent schematic conversion are outside the implemented interface. Use only trusted native files when invoking the CLI directly, since user models and schematics can contain scripts and include files. Proprietary models and raw design files belong in local project storage.

[Qucs-S tagged source](https://github.com/ra3xdh/qucs_s/tree/26.2.0) · [Qucs-S documentation](https://qucs-s-help.readthedocs.io/en/latest/) · [scikit-rf documentation](https://scikit-rf.readthedocs.io/en/latest/)
