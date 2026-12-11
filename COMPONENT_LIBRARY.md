# Component models and EM data

Use the library folders for capacitor, inductor, resistor, semiconductor, substrate, Touchstone, and SPICE models. Git ignores local files in these folders by default. The [synthetic antenna file](libraries/touchstone/synthetic_antenna.s1p) is a reproducible 50 Ω one-port example. Keep vendor and measured models local unless their redistribution rights are known.

## Official suppliers

| Source | Coverage |
| --- | --- |
| [Murata SimSurfing](https://ds.murata.com/simsurfing/index.html?lcid=en-us) | RF inductor and capacitor data. Select an exact part number and fixture. |
| [Coilcraft model catalog](https://www.coilcraft.com/en-us/models/spice/) | SPICE and Touchstone for chip inductors. A 915 MHz candidate is [0402HP-10NXJRW](https://www.coilcraft.com/en-us/products/rf/ceramic-core-chip-inductors/0402-(1005)/0402hp/0402hp-10n/), 10 nH, 5%, 0402 (1005 metric), typical Q 62 at 900 MHz and typical SRF 4.7 GHz in the vendor's fixture. The file revision and usable frequency range depend on the download. |
| [TDK component model library](https://product.tdk.com/en/technicalsupport/tvcl/general/mlcc.html) | S-parameters and simulator-specific MLCC models. |
| [KYOCERA AVX Accu-P](https://www.kyocera-avx.com/products/rfmicrowave/capacitors/accu-p/) | Touchstone archives organized by RF capacitor package. |
| [Vishay CHEP design tools](https://www.vishay.com/en/product/53090/tab/designtools-ppg/) | High-frequency resistor S-parameters. |
| [Infineon RF diode model page](https://www.infineon.com/document-promo/bat15-04w-spice_8f981bc1-e5e8-4236-a8dd-f437e40d4b58) | Manufacturer SPICE model resources for a Schottky diode. Obtain models for switches, amplifiers and connectors on the corresponding exact-part product pages. |

The local installation attempted the linked Coilcraft 0402HP and KYOCERA AVX Accu-P 0402 downloads, which returned HTTP 403 and 406. No vendor numerical parameters were substituted for those files. For permitted files already in your possession, use the registration flow below. Qucs-S ships its own libraries and tested sample semiconductor models.

## Intake

For each model, fill in manufacturer, part number, nominal value, tolerance, package, model revision, source URL, any usage or redistribution conditions, and the published frequency range. Record Q and its test frequency, SRF, and model reference planes when known. Mark missing manufacturer metadata as unknown.

`rf_engineering.models.import_model` accepts a file, the local libraries directory, an identifier, and a `ModelProvenance` object. It copies Touchstone and self-contained SPICE model cards or subcircuits and writes a metadata sidecar with a SHA-256 fingerprint. It validates frequency points and detects model definitions. The importer rejects nested includes and SPICE control blocks. Inspect any vendor model for its intended dialect and terminal order before using it. To simulate a trusted SPICE model, use Qucs-S's SPICE model or subcircuit component with ngspice and then check the netlist. For a two-port series fixture, `compare_series_impedance` compares measured or provided S21 with a specified ideal series impedance on a common grid.

## Hertzon, EMerge and VNA workflow

1. In Hertzon, finish an adaptive run and export the structure at the relevant reference plane as S1P for an antenna, S2P for a component, or S-NP for a coupled or multiport structure. Document bias, port order, normalization and de-embedding. [Hertzon project](https://github.com/c8501024/Hertzon).
2. Inspect the file with the local MCP tool or `import_touchstone`, then use `network_on_grid` to align and renormalize real or simulated data. Passivity checks use the largest singular value of S for real common port references. Treat VNA calibration drift, poor fixture removal, or model interpolation as possible causes of discrepancies.
3. In Qucs-S, place an S-parameter file component of the appropriate port count, link the file with a project-relative path, and connect its reference node and numbered ports. For a one-port radiator, the tested `fit-antenna` CLI performs these steps and saves a simulated native circuit. For multiport analysis, preserve port ordering when using scikit-rf to cascade two-ports or connect larger networks.
4. Compare measured and simulated complex S-parameters on their common frequency span. Check the reference plane and impedance before comparison. Preserve both inputs, termination conditions and any interpolation choices. Use the resulting data with realistic parts, tolerances and a separate efficiency or pattern measurement when required.
