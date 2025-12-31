# Optical pulse sensing

December 2025 · ENSEIRB-MATMECA

An optical fingertip monitor turns small changes in reflected light into a visible flash on each detected beat. The circuit was tested on a breadboard and then assembled on a printed circuit board.

![Assembled pulse monitor with its fingertip sensor](figures/pcb.png)

## From reflected light to a beat

The SFH7070 shines light into a fingertip. Its photodiode measures the reflection. Each heartbeat produces a small variation on top of a much larger steady signal. A transimpedance amplifier converts the photodiode current into a voltage. Filtering and amplification bring out the pulse. A differentiator emphasizes its rising edge, and an adjustable comparator drives an LED on each detected beat.

![Proteus schematic of the analog pulse detector](figures/schematic.png)

## On the bench

| Experiment | What happened |
| --- | --- |
| [Breadboard test](figures/breadboard.png) | The photodiode stage showed a small pulsating signal. Farther along, excessive gain drove the amplifier into saturation and obscured the pulse. |
| [Clipped trace](figures/clipping.png) and [adjusted gain](figures/conditioned.png) | Reducing the gain brought the waveform back into the amplifier’s linear range and made the rising edge of each pulse visible. |
| [PCB layout](figures/layout.png) and [PCB traces](figures/pcb-traces.png) | After solder repairs, the oscilloscope showed distinct peaks and the LED blinked with the pulse. The PCB traces were noisier than the breadboard traces. |
