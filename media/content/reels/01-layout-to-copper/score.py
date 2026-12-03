"""Original sparse piano cue for Layout to Copper."""

import argparse
from pathlib import Path
import wave

import numpy as np

RATE = 48000

# Small, loosely timed phrases in D major. Each entry is a voicing,
# rolled from the bass, with its own dynamic.
PHRASES = (
    (0.30, (50, 57, 66), .52),
    (1.36, (69,), .35),
    (4.36, (66,), .28),
    (5.71, (47, 57, 64), .47),
    (7.62, (69,), .29),
    (9.05, (43, 62, 71), .49),
    (11.60, (67,), .27),
    (12.82, (45, 61), .43),
    (16.23, (50, 57, 66), .50),
)


def piano(note, t, softness=0):
    frequency = 440 * 2 ** ((note - 69) / 12)
    tone = np.zeros_like(t)
    # Two softly detuned strings per note and a muted hammer attack.
    # The lower partials sustain while the upper ones fall away quickly.
    for harmonic, amplitude, decay in (
        (1, 1.0, .92), (2, .22, .49), (3, .071, .23),
        (4, .022, .12), (5, .008, .071),
    ):
        phase = 2 * np.pi * frequency * harmonic * (1 + .00011 * harmonic**2) * t
        strings = .58 * np.sin(phase) + .42 * np.sin(phase * 1.00145 + .29)
        damping = 1 / (1 + softness * (harmonic - 1))
        tone += amplitude * damping * strings * np.exp(-t / decay)
    soundboard = (.055 * np.sin(2 * np.pi * 127 * t)
                  + .027 * np.sin(2 * np.pi * 219 * t))
    tone += soundboard * np.exp(-t / .108)
    return tone * (1 - np.exp(-t / (.021 + .014 * softness)))


def audio(path, seconds, phrases=None, *, softness=0, room=1, peak=.285):
    stereo = np.zeros((round(seconds * RATE), 2))
    clock = np.arange(len(stereo)) / RATE
    time_scale = seconds / 21.8 if phrases is None else 1
    for at, notes, velocity in PHRASES if phrases is None else phrases:
        for index, note in enumerate(notes):
            start = round((at + .037 * index) * time_scale * RATE)
            pan = (note - 60) / 75
            voice = piano(note, clock[:len(stereo) - start], softness)
            stereo[start:] += velocity * voice[:, None] * np.sqrt((1 - pan, 1 + pan))

    dry = stereo.copy()
    for delay, gain in ((.023, .075), (.038, .055), (.061, .035), (.094, .017)):
        offset = round(delay * RATE)
        stereo[offset:] += room * gain * dry[:-offset, ::-1]

    # Let the last voicing ring. Taper only the
    # residual tail so the audio reaches digital silence at the cut.
    taper = np.clip((seconds - .15 - clock) / .32, 0, 1)
    stereo *= taper[:, None] * (peak / np.max(np.abs(stereo)))
    with wave.open(str(path), "wb") as output:
        output.setparams((2, 2, RATE, len(stereo), "NONE", "not compressed"))
        output.writeframes((stereo * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seconds", required=True, type=float)
    args = parser.parse_args()
    audio(args.output, args.seconds)
