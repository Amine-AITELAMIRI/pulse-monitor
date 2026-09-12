"""Plot the two held-out S1 windows identified by evaluate.py."""

import argparse
import json
import pickle
from pathlib import Path
from zipfile import ZipFile

import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import find_peaks, sosfilt, sosfilt_zi

from evaluate import BP

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    examples = json.loads((ROOT / "results/summary.json").read_text())["examples"]
    with ZipFile(args.archive) as outer, outer.open("data.zip") as nested:
        with (
            ZipFile(nested) as archive,
            archive.open("PPG_FieldStudy/S1/S1.pkl") as stream,
        ):
            raw = np.ravel(
                pickle.load(stream, encoding="latin1")["signal"]["wrist"]["BVP"]
            )
    signal, _ = sosfilt(BP, raw, zi=sosfilt_zi(BP) * raw[0])
    fig, axes = plt.subplots(2, 1, figsize=(9, 5.2), constrained_layout=True)
    for ax, (key, title) in zip(
        axes,
        [
            ("sitting_retained", "Sitting · reading retained"),
            ("walking_inaccurate_withheld", "Walking · reading withheld"),
        ],
    ):
        row = examples[key][0]
        start = row["seconds"] * 64
        wave = signal[start : start + 512]
        t = np.arange(len(wave)) / 64
        peaks, _ = find_peaks(wave, distance=17, prominence=0.35 * wave.std())
        measured = 60 * 64 / np.median(np.diff(peaks))
        assert np.isclose(measured, row["estimate"])
        ax.plot(t, wave, color="#1e526c", lw=1.6)
        ax.scatter(
            t[peaks],
            wave[peaks],
            s=19,
            color="#a23c19",
            zorder=2,
            label="Detected peaks",
        )
        ax.set_title(title, loc="left", weight="bold")
        ax.set_title(
            f"Optical {measured:.0f}  /  ECG {row['reference']:.0f} BPM",
            loc="right",
            fontsize=10,
        )
        ax.set_ylabel("Filtered PPG (a.u.)")
        ax.grid(axis="x", alpha=0.18)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_xlim(0, 8)
    axes[1].set_xlabel("Time within window (seconds)")
    fig.savefig(ROOT / "figures/pulse-examples.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
