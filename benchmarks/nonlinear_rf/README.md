# Nonlinear RF reference

The benchmark uses official examples from the Qucs-S 26.2.0 source. The QucsatorRF diode schematic is copied to each run directory under `results/reference/nonlinear_rf/qucsator_official` and configured for 8, 16 and 32 harmonics. The native Xyce source schematic is `software/qucs-s-source/examples/xyce/hb-test.sch`. The Xyce netlist, coefficient tables, time-domain output and log are in `results/reference/nonlinear_rf/xyce_official`. See the [benchmark report](../../BENCHMARK_REPORT.md).
