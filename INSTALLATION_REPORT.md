# Installation report

Verified on Windows 11 x64 with Python 3.12 and the Codex desktop app. The reference setup used Git and 7-Zip and ran the installed binaries under a standard user account.

| Component | Version | Local executable | License / source |
| --- | --- | --- | --- |
| Qucs-S portable x64 | 26.2.0, c0edcb0 | `software/bin/qucs-s.exe` | [GPL-2.0 repository](https://github.com/ra3xdh/qucs_s/releases/tag/26.2.0) |
| QucsatorRF, bundled | 1.0.8 as reported by the binary | `software/bin/qucsator_rf.exe` | [GPL-2.0 repository](https://github.com/ra3xdh/qucsator_rf) |
| ngspice, bundled | 47, August 11, 2026 | `software/bin/ngspice_con.exe` | [Modified BSD with component exceptions](https://ngspice.sourceforge.io/devel.html) |
| XyceNF Windows serial | 7.10.0 | `software/xyce-7.10/bin/Xyce.exe` | [GPL-3.0 distribution](https://xyce.sandia.gov/downloads/executables/) |
| Python virtual environment | Python 3.12.0 | `.venv/Scripts/python.exe` | [Dependency lock](requirements.txt), including scikit-rf 2.3.0 and MCP SDK 2.3.0 |

Qucs-S 26.2.0 was stable at installation. The Windows archive matched the GitHub release SHA-256 `f86044be4a99b0f3d216cd6df91fdb4943ce3adcc67127275cda60cffaa16479`. The bundle reports QucsatorRF 1.0.8, and the separately published QucsatorRF GitHub “Latest” tag was 1.0.7. The bundled binary was retained and tested. [Qucs-S Windows installation](https://qucs-s-help.readthedocs.io/en/latest/installation/installing-qucs-s.html), [standalone QucsatorRF releases](https://github.com/ra3xdh/qucsator_rf/releases).

The portable archive includes 248 native example schematics, component and SPICE libraries, symbol assets, and viewer documentation. The complete [Qucs-S user manual](https://qucs-s-help.readthedocs.io/en/latest/) is online. The tagged source checkout used for format verification is `software/qucs-s-source` at revision `c0edcb025a4e32269c1203b81f0839996b4fda81`.

Xyce was extracted from Sandia's serial installer archive using the existing 7-Zip, then executed locally with its runtime DLLs. The local archive's inventory SHA-256 is `E3073B6335A43ECC732F56944806005C99B1A378C7D21E293779AE05453B955A`. The Qucs-S simulator paths were verified in the GUI, including the newly configured Xyce path. Qucsator was selected and persisted as the GUI default. Automation selects its backend explicitly.

The first CLI probe requested Qt's unavailable offscreen platform. The corrected Windows probe uses `qwindows.dll` from the official package. The GUI opened and ran an official Smith chart project with QucsatorRF and displayed the generated 915 MHz design with populated Smith and Cartesian plots. Command, simulation, and download logs are in `logs/` and `results/`.

## Capability matrix

| Capability | Status and verification |
| --- | --- |
| GUI, libraries, examples and native projects | Installed and tested. Generated RF project opened with its plots. GUI part placement and wiring on a scratch project remain unverified. |
| Native batch operation | Tested with Qucs-S netlisting, QucsatorRF and ngspice execution, result parsing, and targeted R/L/C editing. Generic placement and wiring use the Python API. |
| RF networks, filters and power division | Tested with one-, two-, three- and four-port examples, analytical synthesis, and ideal and lossy models. |
| Microstrip, CPW, coupled lines | Tested with substrates, ideal lines, microstrip, a tee, coupled microstrip and a native conductively backed CPW. A physical stripline-specific circuit remains unverified. |
| DC, AC, transient and noise | Installed and exercised with the native divider and official BJT and transient examples. Consult the additional backend check log (`logs/backend-checks.txt`) for parsing evidence. |
| Amplifier analysis | Official BJT and selective-amplifier circuits run locally. Python covers two-port S/Z/Y/ABCD, gains, delay, stability metrics and circles. A production amplifier design remains outside the reference validation. |
| Harmonic balance | Tested with QucsatorRF and Xyce diode examples. The Python CLI exposes the ngspice and QucsatorRF flows, with a separate Xyce HB reference workflow. |
| Optimization and statistics | Tested with SciPy, discrete values, seeded Monte Carlo, sensitivity and tolerance corners. Generic native-schematic optimization and multi-objective Pareto selection are partial. |
| Touchstone and Hertzon/EMerge | Native synthetic S1P round trip tested. S2P and multiport numerical analysis, renormalization, interpolation and passivity are available. Full-wave and VNA correlation await project data. |
| Manufacturer models | Local intake and comparison provided. Direct Coilcraft and KYOCERA AVX downloads returned HTTP 403 and 406, respectively. No vendor part file is included or described as simulated. |
| Codex MCP | Installed and tested in a new local Codex app-server. Discovered 12 tools and confirmed 5 V in ngspice. Python SDK tests also exercised QucsatorRF over stdio. |
