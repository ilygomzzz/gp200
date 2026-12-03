"""Synthesises the metronome clicks (spec 007): `app/assets/tick.wav` (1.5 kHz) and `tock.wav` (2 kHz accent).
48 kHz mono 16-bit, ~15 ms decaying sine burst. stdlib only, deterministic: re-running rewrites identical bytes."""
import math
import struct
import wave
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "app" / "assets"
SR, MS = 48000, 15


def burst(hz):
    n = SR * MS // 1000
    return b"".join(struct.pack("<h", round(28000 * math.exp(-6 * i / n) * math.sin(2 * math.pi * hz * i / SR))) for i in range(n))


def main():
    for name, hz in (("tick", 1500), ("tock", 2000)):
        with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(burst(hz))


if __name__ == "__main__":
    main()
