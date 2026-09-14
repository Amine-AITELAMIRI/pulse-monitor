# When can a wrist pulse reading be trusted?

An offline software experiment extending the question raised by an optical pulse monitor. All evaluation signals here come from other people's wrist sensors in a public study. The experiment does not measure the original circuit.

## Reproduce

Use Python with NumPy, pandas, SciPy and scikit-learn. Download the official [UCI PPG-DaLiA archive](https://archive.ics.uci.edu/dataset/495/ppg+dalia) into the ignored data directory. Run the following command from this project directory. Allow space for one temporary copy of the nested archive. Load only the trusted original archive, as it uses Python pickles.

```sh
python evaluate.py data/ppg-dalia.zip
```

## What gets measured

1. **Pulse estimate.** Filter the wrist optical waveform with a causal 0.6–3.5 Hz band-pass. Detect peaks and convert the median interval between peaks into beats per minute. Use non-overlapping eight-second windows aligned to every fourth published ECG-based reference label. Require at least three peaks for an estimate.
2. **Quality target.** For training, label a reading acceptable if its absolute error is at most 10 BPM. This is an experimental tolerance. A logistic regression sees pulse timing variability, concentration of energy in the pulse band, amplitude, peak count and accelerometer movement. It has no access to chest ECG, activity labels, subject ID or the reference rate as inputs.
3. **Evaluation.** Hold out one entire person at a time, training the model and feature scaler on the other 14. Retain a reading if the classifier gives the acceptable class a score of at least 0.80. Both thresholds were fixed before the first data evaluation. Scores are not independently calibrated.
4. **Interpretation.** Mean absolute error averages errors only when an estimate is reported. Coverage is the fraction of all evaluated time windows with an estimate. The quality check can withhold an existing estimate but cannot correct it. Results pool windows across participants; results/summary.json also shows each individual. The sitting and walking summaries include only windows labeled entirely as that activity.

Dataset credit: A. Reiss, I. Indlekofer and P. Schmidt (2019), [PPG-DaLiA](https://doi.org/10.24432/C53890).

A retrospective comparison keeps the least-moving windows for each person, with exactly the same total number of readings as the quality model for that person. It uses no ECG at selection time. This comparison matches overall coverage, not coverage within each activity, and is not a streaming decision rule.

## First run on September 13, 2026

Across 15 held-out participants and 16,181 windows, the detector reported 16,179 readings with a mean absolute error of 9.37 BPM. The quality model retained 7,711 readings (47.65% coverage), averaging 3.29 BPM error. Keeping the 7,711 stillest windows, matched per person, averaged 5.23 BPM error. On sitting windows the model kept 87.0% at 1.57 BPM error; on walking windows it kept 19.0% at 5.32 BPM error. This demonstrates useful filtering on this dataset, with poor availability during walking. A next experiment would use motion cadence to correct some rejected readings and compare methods at matched walking coverage on separate validation subjects.

Tested with NumPy 2.5.3, pandas 2.3.3, SciPy 1.18.1 and scikit-learn 1.9.1.
