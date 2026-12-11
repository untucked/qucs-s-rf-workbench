"""Write static, local engineering plots and numerical CSV."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .rf import db, vswr


def smith(network, path: Path):
    fig, axis = plt.subplots(figsize=(6.5, 6.5), layout="constrained")
    network.plot_s_smith(m=0, n=0, ax=axis, label="S11")
    axis.set_title("Input reflection, S11")
    fig.savefig(path, dpi=160)
    plt.close(fig)


def frequency_plot(path: Path, frequency_hz, curves: dict, ylabel: str, title: str):
    fig, axis = plt.subplots(figsize=(8.5, 4.7), layout="constrained")
    for label, values in curves.items():
        axis.plot(frequency_hz / 1e9, values, label=label)
    axis.set(xlabel="Frequency (GHz)", ylabel=ylabel, title=title)
    axis.grid(True, alpha=0.25)
    if len(curves) > 1:
        axis.legend()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_matching(folder: Path, ideal, practical):
    traces = {"Ideal": ideal, "Lossy, standard values": practical}
    smith(ideal, folder / "smith.png")
    frequency_plot(folder / "s11.png", ideal.f, {k: db(v.s[:, 0, 0]) for k, v in traces.items()},
                   "S11 magnitude (dB)", "915 MHz antenna matching")
    frequency_plot(folder / "vswr.png", ideal.f, {k: vswr(v.s[:, 0, 0]) for k, v in traces.items()},
                   "VSWR", "915 MHz antenna matching")
    impedance = {}
    for key, network in traces.items():
        z = network.z[:, 0, 0]
        impedance[key + " R"] = z.real
        impedance[key + " X"] = z.imag
    frequency_plot(folder / "impedance.png", ideal.f, impedance, "Impedance (Ω)", "Input resistance and reactance")


def numerical_csv(path: Path, network):
    with path.open("w", encoding="ascii", newline="") as file:
        csvfile = csv.writer(file)
        labels = [f"S{i+1}{j+1}_{part}" for i in range(network.nports) for j in range(network.nports)
                  for part in ("real", "imag")]
        csvfile.writerow(["frequency_hz", *labels])
        for frequency, matrix in zip(network.f, network.s, strict=True):
            csvfile.writerow([frequency, *(p for value in matrix.flat for p in (value.real, value.imag))])
