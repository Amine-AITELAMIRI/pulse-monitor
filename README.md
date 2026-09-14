# Optical pulse sensing

A pulse monitor has two jobs: pick up a heartbeat and decide when the reading is good enough to report. This project follows both questions, from an analog fingertip sensor to an offline experiment on wrist recordings.

![Assembled pulse monitor with the optical sensor connected to the board](figures/pcb.png)

## From reflected light to a beat

The SFH7070 shines light into a fingertip. Its photodiode measures the reflection. Each heartbeat produces a small variation on top of a much larger steady signal. A transimpedance amplifier converts the photodiode current into a voltage. Filtering and amplification bring out the pulse. A differentiator emphasizes its rising edge, and an adjustable comparator drives an LED on each detected beat.

![Proteus schematic of the analog pulse detector](figures/schematic.png)

## On the bench

| Experiment | What happened |
| --- | --- |
| [Breadboard test](figures/breadboard.png) | The photodiode stage showed a small pulsating signal. Farther along, excessive gain drove the amplifier into saturation and obscured the pulse. |
| [Clipped trace](figures/clipping.png) and [adjusted gain](figures/conditioned.png) | Reducing the gain brought the waveform back into the amplifier’s linear range and made the rising edge of each pulse visible. |
| [PCB layout](figures/layout.png) and [PCB traces](figures/pcb-traces.png) | After solder repairs, the oscilloscope showed distinct peaks and the LED blinked with the pulse. The PCB traces were noisier than the breadboard traces. |

## From a waveform to a BPM reading

The board's output was a pulse indicator. The follow-up software uses independently recorded optical and motion signals from [UCI PPG-DaLiA](https://doi.org/10.24432/C53890). The dataset supplies simultaneous ECG-derived heart rates for comparison; it also makes it possible to test on people who were absent during training. These results describe the public wrist dataset. Direct software acquisition from the course board remains untested.

In each eight-second window, Python filters the optical signal, identifies peaks and estimates BPM from the median interval between them. A logistic regression considers the peak spacing, spectral concentration, pulse amplitude, peak count and wrist movement. It decides whether to report the estimate. ECG supplies reference labels for training and scoring; the model only receives wrist features at inference.

![Filtered optical waveforms with detected peaks, showing a sitting example near the ECG rate and a walking example with an incorrect optical rate](figures/pulse-examples.png)

For this held-out participant the sitting estimate was 50 BPM against 48 BPM from ECG. During walking the detector estimated 107 against 79 BPM. The model withheld the second reading.

## What the quality check buys

Tests used 16,181 non-overlapping windows from 15 participants. Each participant was held out in turn. Error is the mean absolute difference from ECG on the readings each method kept.

| Reporting rule | Readings kept | Mean error |
| --- | ---: | ---: |
| All available estimates | 16,179 (99.99%) | 9.37 BPM |
| Least wrist motion, matched count per participant | 7,711 (47.65%) | 5.23 BPM |
| Waveform and motion quality model | 7,711 (47.65%) | 3.29 BPM |

The quality model kept 87% of sitting windows but only 19% of walking windows. The lower error comes with long gaps during movement. Separating step cadence from the pulse is a useful next experiment.

## Reproduce

Download the official UCI archive into `data/ppg-dalia.zip`. Use a Python environment with the packages in requirements.txt. Run from this directory:

```sh
python -m pip install -r requirements.txt
python evaluate.py data/ppg-dalia.zip
python plot_examples.py data/ppg-dalia.zip
```

[Protocol and settings](EXPERIMENT.md) · [Per-person results and example timestamps](results/summary.json)

The plotted wrist signals are derived from PPG-DaLiA by Reiss, Indlekofer and Schmidt (2019), [UCI dataset and license](https://archive.ics.uci.edu/dataset/495/ppg+dalia).
