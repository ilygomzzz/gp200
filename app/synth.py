"""Sound the trainer makes itself (spec 008): an additive plucked string rendered with numpy (exact tuning) + `Player`, which plays it from memory."""
import time

import numpy as np
from PyQt6.QtCore import QBuffer, QObject

SR = 48000


def pluck(midi, dur=1.5, sr=SR, vel=1.0):
    """One plucked string: harmonics with a pluck-position comb, the higher ones fading faster."""
    f0 = 440.0 * 2 ** ((midi - 69) / 12)
    t = np.arange(int(dur * sr)) / sr
    step = np.exp((-0.55 + 2j * np.pi * f0) * t)  # one harmonic up = one multiplication
    z, out = np.exp(-1.2 * t).astype(complex), np.zeros(len(t))
    for k in range(1, min(15, int(sr / 2.5 / f0)) + 1):
        z *= step
        out += np.sin(np.pi * k * 0.21) / k ** 1.3 * z.imag
    n, m = min(len(t), int(0.002 * sr)), min(len(t), int(0.03 * sr))
    out[:n] *= np.linspace(0, 1, n)
    out[len(out) - m:] *= np.linspace(1, 0, m)  # no click when the note is cut
    return vel * out


def render(events, total=None, sr=SR):
    """[(t, midi, dur, vel)] -> mono float samples, peak <= 0.8."""
    end = max((t + d for t, _, d, _ in events), default=0.0) if total is None else total
    out = np.zeros(int(end * sr) + 1)
    for t, midi, dur, vel in events:
        i = int(t * sr)
        x = pluck(midi, dur, sr, vel)[: max(0, len(out) - i)]
        out[i:i + len(x)] += x
    peak = float(np.abs(out).max()) if len(out) else 0.0
    return out * (0.8 / peak) if peak > 0.8 else out


def strum(midis, t=0.0, dur=2.0, vel=0.5, spread=0.012):
    return [(t + i * spread, m, dur, vel) for i, m in enumerate(sorted(midis))]


class Player(QObject):
    """Plays mono float samples on the default output, one sound at a time. `play=False` never opens a device (tests, shots)."""

    def __init__(self, play=True, clock=time.monotonic):
        super().__init__()
        self.on, self.clock, self.until, self.sink, self.buf, self.last = play, clock, 0.0, None, None, None

    @property
    def sounding(self):
        return self.clock() < self.until

    def play(self, samples):
        self.stop()
        self.last, self.until = samples, self.clock() + len(samples) / SR
        if not self.on:
            return
        from PyQt6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices
        f = QAudioFormat()
        f.setSampleRate(SR)
        f.setChannelCount(1)
        f.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        self.buf = QBuffer(self)
        self.buf.setData((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
        self.buf.open(QBuffer.OpenModeFlag.ReadOnly)
        self.sink = QAudioSink(QMediaDevices.defaultAudioOutput(), f, self)
        self.sink.start(self.buf)

    def stop(self):
        self.until = 0.0
        if self.sink:
            self.sink.stop()
            self.sink.deleteLater()
            self.buf.deleteLater()
            self.sink = self.buf = None
