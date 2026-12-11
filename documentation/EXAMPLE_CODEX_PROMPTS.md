# Example Codex prompts

- Use the local Qucs-S workspace and `qucs_rf` to build and simulate a voltage divider and open its native schematic. Return the expected and simulated voltage and the netlist path.
- Match this local measured antenna S1P at 915 MHz. Sweep within the supplied data. Preserve the original S1P, generate a native Qucs-S project, and plot S11, VSWR and impedance. Report mismatch separately from radiation efficiency.
- Compare this match with commercially available Murata capacitors and Coilcraft inductors. Check the exact parts and model frequency limits. Use the supplied vendor files and keep raw data local.
- Design a 2.45 GHz band-pass spanning 2.40–2.50 GHz. Compare ideal and lossy models, report which targets pass, and quantify group delay, tolerance and frequency resolution.
- Design a 2.45 GHz Wilkinson for my specified PCB stackup. Run ideal lines and microstrip variants. Check return loss, isolation, power balance and phase at center. Save both native schematics.
- Analyze this amplifier S2P for input and output match, transducer gain at the given terminations, K, |Δ| and stability circles. Preserve reference impedance and port order.
- Compare measured and simulated S-parameters over their overlapping range. Record renormalization and interpolation and report complex residuals.
- Run a reproducible Monte Carlo study of my filter using the specified tolerance distributions and seed. Report worst-band percentiles and retain the baseline.
- Compare loss and parasitics across these candidate topologies. Return the source models, validation results, uncertainties and native schematics for inspection.
