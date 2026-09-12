"""Offline PPG-DaLiA pulse-quality experiment. Run on the official UCI archive."""

import argparse
import json
import pickle
import tempfile
from pathlib import Path
from shutil import copyfileobj
from zipfile import ZipFile

import numpy as np
import pandas as pd
from scipy.signal import butter, find_peaks, sosfilt, sosfilt_zi
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = [
    "interval_variation",
    "band_concentration",
    "motion",
    "peak_count",
    "amplitude",
]
ERROR_LIMIT = 10  # Experiment label in BPM, not a medical threshold.
BP = butter(3, [0.6, 3.5], btype="bandpass", fs=64, output="sos")


def subject_windows(record, subject):
    wrist = record["signal"]["wrist"]
    raw = np.asarray(wrist["BVP"], dtype=float).ravel()
    acc = np.asarray(wrist["ACC"], dtype=float)
    activity = np.ravel(record["activity"])
    pulse, _ = sosfilt(BP, raw, zi=sosfilt_zi(BP) * raw[0])
    labels = np.ravel(record["label"])
    rows = []
    # Original ECG labels are 8 s long with a 2 s stride. Every fourth
    # label gives non-overlapping 8 s windows with the identical time origin.
    taper = np.hanning(512)
    for i in range(0, len(labels), 4):
        t = 2 * i
        signal = pulse[t * 64 : (t + 8) * 64]
        movement = acc[t * 32 : (t + 8) * 32]
        state = activity[t * 4 : (t + 8) * 4]
        if len(signal) != 512 or len(movement) != 256 or not np.isfinite(labels[i]):
            continue
        peaks, _ = find_peaks(signal, distance=17, prominence=0.35 * np.std(signal))
        gaps = np.diff(peaks)
        estimate = 60 * 64 / np.median(gaps) if len(gaps) >= 2 else np.nan
        variation = np.std(gaps) / np.mean(gaps) if len(gaps) >= 2 else np.nan
        power = abs(np.fft.rfft((signal - signal.mean()) * taper)) ** 2
        band = power[5:29]  # FFT resolution 0.125 Hz
        concentration = band.max() / max(band.sum(), 1e-12)
        motion = np.sqrt(np.var(movement, axis=0).sum())
        rows.append(
            {
                "subject": subject,
                "seconds": t,
                "activity": int(state[0])
                if len(state) and np.all(state == state[0])
                else 0,
                "reference": labels[i],
                "estimate": estimate,
                "interval_variation": variation,
                "band_concentration": concentration,
                "motion": np.log1p(motion),
                "peak_count": len(peaks),
                "amplitude": np.log1p(np.std(signal)),
            }
        )
    return rows


def load_windows(archive):
    rows = []
    with ZipFile(archive) as outer, tempfile.TemporaryFile(dir=archive.parent) as inner:
        with outer.open("data.zip") as source:
            copyfileobj(source, inner, length=1024 * 1024)
        with ZipFile(inner) as data:
            for number in range(1, 16):
                subject = f"S{number}"
                # The original authors distribute synchronized arrays as Python 2 pickles.
                with data.open(f"PPG_FieldStudy/{subject}/{subject}.pkl") as f:
                    rows.extend(
                        subject_windows(pickle.load(f, encoding="latin1"), subject)
                    )
                print(subject, flush=True)
    return pd.DataFrame(rows)


def summarize(group):
    result = {"windows": len(group)}
    for name, mask in [
        ("baseline", group.estimate.notna()),
        ("quality_gate", group.accept),
        ("low_motion_comparison", group.low_motion),
    ]:
        kept = group.loc[mask]
        result[name] = {
            "kept": len(kept),
            "coverage": round(len(kept) / len(group), 4),
            "mae_bpm": round(float(kept.error.mean()), 2) if len(kept) else None,
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument(
        "--out", type=Path, default=Path(__file__).resolve().parent / "results"
    )
    args = parser.parse_args()
    frame = load_windows(args.archive)
    frame["error"] = abs(frame.estimate - frame.reference)
    valid = np.isfinite(frame[FEATURES]).all(axis=1) & frame.estimate.notna()
    frame["accept"] = False
    frame["low_motion"] = False
    for subject in frame.subject.unique():
        train = valid & (frame.subject != subject)
        test = valid & (frame.subject == subject)
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500))
        model.fit(frame.loc[train, FEATURES], frame.loc[train, "error"] <= ERROR_LIMIT)
        frame.loc[test, "accept"] = (
            model.predict_proba(frame.loc[test, FEATURES])[:, 1] >= 0.80
        )
        # Retrospective comparator: at the same coverage for this person,
        # would keeping only the stillest windows do just as well?
        keep_count = int(frame.loc[test, "accept"].sum())
        stillest = frame.loc[test, "motion"].nsmallest(keep_count).index
        frame.loc[stillest, "low_motion"] = True
    summary = {
        "subjects": frame.subject.nunique(),
        "all": summarize(frame),
        "sitting_baseline": summarize(frame[frame.activity == 1]),
        "walking": summarize(frame[frame.activity == 7]),
        "by_subject": {s: summarize(g) for s, g in frame.groupby("subject")},
    }
    # Two illustrative S1 windows for explaining what is accepted or withheld.
    examples = frame[frame.subject == "S1"]
    columns = ["seconds", "reference", "estimate", "accept"]
    summary["examples"] = {}
    for label, condition in [
        ("sitting_retained", (examples.activity == 1) & examples.accept),
        (
            "walking_inaccurate_withheld",
            (examples.activity == 7)
            & ~examples.accept
            & (examples.error > ERROR_LIMIT),
        ),
    ]:
        selected = examples.loc[condition, columns].head(1)
        summary["examples"][label] = selected.to_dict(orient="records")
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "by_subject"}, indent=2))


if __name__ == "__main__":
    main()
