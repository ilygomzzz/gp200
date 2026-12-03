"""Audio layer (spec 006): pure numpy DSP (YIN pitch, onsets, note tracker, chroma, chord match) + `Listener`, which reads the pedal's
PipeWire source `gp200_stereo_clean` through `pw-record` in a QProcess. Audio is never written to disk; nothing here talks MIDI."""
import math

import numpy as np

SR, HOP, WIN = 48000, 1024, 2048
SOURCE = "gp200_stereo_clean"
# --raw: the default stdout container is a big-endian .snd (AU) stream; raw gives plain little-endian f32 (spike, notes.md)
ARGS = ["--raw", "--target", SOURCE, "--format", "f32", "--rate", str(SR), "--channels", "2", "--latency", "21ms", "-"]
SOLFEGE = ("Do", "Do#", "Re", "Re#", "Mi", "Fa", "Fa#", "Sol", "Sol#", "La", "La#", "Si")


# ---------- pure DSP ----------
def yin(x, sr=SR, fmin=70.0, fmax=1400.0, thresh=0.15):
    """Pitch of one window -> (f0 Hz, confidence 0..1); (0.0, 0.0) for silence/unvoiced. FFT-based difference function."""
    x = np.asarray(x, dtype=np.float64)
    tmax, tmin = int(sr / fmin), max(2, int(sr / fmax))
    w = len(x) - tmax
    if w < 2 * tmin or float(np.dot(x, x)) < 1e-9 * len(x):
        return 0.0, 0.0
    n = 1 << (len(x) + tmax - 1).bit_length()
    corr = np.fft.irfft(np.conj(np.fft.rfft(x[:w], n)) * np.fft.rfft(x, n), n)[: tmax + 1]
    cs = np.concatenate(([0.0], np.cumsum(x * x)))
    tau = np.arange(tmax + 1)
    d = cs[w] + (cs[w + tau] - cs[tau]) - 2 * corr  # d(tau) = sum (x[j]-x[j+tau])^2, j<w
    d[0] = 0.0
    cm = np.ones_like(d)
    cm[1:] = d[1:] * tau[1:] / np.maximum(np.cumsum(d[1:]), 1e-12)
    below = np.nonzero(cm[tmin:] < thresh)[0]
    if len(below):
        t = tmin + int(below[0])
        while t + 1 <= tmax and cm[t + 1] < cm[t]:
            t += 1
    else:
        t = tmin + int(np.argmin(cm[tmin:]))
    conf = float(max(0.0, 1.0 - cm[t]))
    if 0 < t < tmax:  # parabolic interpolation of the dip
        a, b, c = cm[t - 1], cm[t], cm[t + 1]
        den = a - 2 * b + c
        if den > 1e-12:
            t = t + 0.5 * (a - c) / den
    return float(sr / t), conf


def note_of(f0):
    """f0 Hz -> (midi int, cents -50..50)."""
    m = 69 + 12 * math.log2(f0 / 440.0)
    r = round(m)
    return int(r), 100.0 * (m - r)


def midi_hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def rms_of(x):
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0


class Onset:
    """Energy rise >= 6 dB over the last 100 ms of hop RMS values; refractory 80 ms. `push(rms, t)` -> bool."""

    def __init__(self, hop_s=HOP / SR, floor=0.004):
        self.n, self.floor, self.hist, self.last = max(1, round(0.1 / hop_s)), floor, [0.0], -1e9  # starts from silence

    def push(self, rms, t):
        hit = (rms > self.floor and bool(self.hist) and rms >= 2 * max(min(self.hist), 1e-4) and t - self.last >= 0.08)
        self.hist = (self.hist + [rms])[-self.n:]
        if hit:
            self.last, self.hist = t, [rms]  # the attack is the new baseline
        return hit


class NoteTracker:
    """Frames -> one event per plucked note: after an onset the pitch must stay within +-40 c of itself for 3 hops;
    then `push` returns (midi, cents, t, t_onset) once. A ringing string never re-fires, even if its pitch drifts: only a new
    pluck (onset) does."""

    def __init__(self, hop_s=HOP / SR):
        self.onset, self.armed, self.cand, self.cnt, self.hop_s = Onset(hop_s), False, None, 0, hop_s
        self.since, self.t_onset = 0, 0.0

    def push(self, f0, conf, rms, t):
        if self.onset.push(rms, t):
            self.armed, self.cand, self.cnt, self.since, self.t_onset = True, None, 0, 0, t
        if conf < 0.8 or f0 <= 0 or rms < self.onset.floor:
            self.cand, self.cnt = None, 0
            self.since += 1
            self.armed = self.armed and self.since < 20
            return None
        midi, cents = note_of(f0)
        c = midi + cents / 100.0
        if self.cand is not None and abs(c - self.cand) <= 0.4:
            self.cnt += 1
        else:
            self.cand, self.cnt = c, 1
        self.since += 1
        if self.cnt >= 3 and self.armed:
            self.armed = False
            return midi, cents, t, self.t_onset
        return None


class ReadoutFilter:
    """Steadies the tuner readout (spec 007). `push(f0, conf, rms, t)` per hop and `hold(midi, t)` -> dict | None (None = unchanged):
    {} nothing shown, else {midi, cents (int), hz, held}. The note name changes only after 4 hops (~64 ms) of a new candidate;
    cents = median of the last 5 hops of the shown note, then EMA; silence clears after 250 ms; `hold` pins a judged note for 500 ms."""
    STABLE_HOPS, SILENCE_S, HOLD_S, ALPHA, MED = 4, 0.25, 0.5, 0.35, 5

    def __init__(self):
        self.shown = self.cand = self.ema = None
        self.n, self.hist, self.last_voiced, self.hold_until, self.sent = 0, [], -1e9, -1e9, (None, 0, False)

    def _set(self, midi):
        self.shown, self.hist, self.ema = midi, [], None

    def hold(self, midi, t):
        self.hold_until, self.cand, self.n = t + self.HOLD_S, None, 0
        if self.shown != midi:
            self._set(midi)
        return self._out(t)

    def push(self, f0, conf, rms, t):
        held = t < self.hold_until
        if conf >= 0.8 and f0 > 0 and rms >= 0.004:
            self.last_voiced = t
            midi, cents = note_of(f0)
            exact = midi + cents / 100.0
            if self.shown is not None and abs(exact - self.shown) < 0.55:  # hysteresis: a note near a boundary stays put (margin within the +-50 c clamp)
                self.cand, self.n = None, 0
                self.hist = (self.hist + [(100.0 * (exact - self.shown), f0)])[-self.MED:]
                c = float(np.median([h[0] for h in self.hist]))
                self.ema = c if self.ema is None else self.ema + self.ALPHA * (c - self.ema)
            elif not held:
                self.n = self.n + 1 if midi == self.cand else 1
                self.cand = midi
                if self.n >= self.STABLE_HOPS:
                    self._set(midi)
                    self.cand, self.n = None, 0
                    self.hist, self.ema = [(cents, f0)], cents
        else:
            self.cand, self.n = None, 0
            if not held and self.shown is not None and t - self.last_voiced >= self.SILENCE_S:
                self._set(None)
        return self._out(t)

    def _out(self, t):
        held = t < self.hold_until
        cents = 0 if self.ema is None else int(round(max(-50.0, min(50.0, self.ema))))
        key = (self.shown, cents, held and self.shown is not None)
        if key == self.sent:
            return None
        self.sent = key
        if self.shown is None:
            return {}
        hz = float(np.median([h[1] for h in self.hist])) if self.hist else midi_hz(self.shown)
        return {"midi": self.shown, "cents": cents, "hz": round(hz, 1), "held": key[2]}


def chroma(x, sr=SR):
    """12 pitch-class energies (C..B), log magnitude of a Hann FFT (8192) in 70-1400 Hz, normalised to max 1."""
    x = np.asarray(x, dtype=np.float64)[-8192:]
    n = 8192
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)), n))
    f = np.fft.rfftfreq(n, 1 / sr)
    ok = (f >= 70) & (f <= 1400)
    pc = np.round(12 * np.log2(f[ok] / 440.0) + 69).astype(int) % 12
    out = np.zeros(12)
    np.add.at(out, pc, np.log1p(sp[ok] / (sp[ok].max() + 1e-12) * 30))
    m = out.max()
    return out / m if m > 0 else out


_QUAL = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10)}


def chord_match(ch, root, quality=""):
    """How well a chroma fits the chord (root 0..11, quality '', 'm', '7') -> 0..1: cosine with the chord template minus the out-of-chord share (weight 1)."""
    t = np.zeros(12)
    t[[(root + i) % 12 for i in _QUAL[quality]]] = 1
    ch = np.asarray(ch, dtype=np.float64) ** 2
    tot = ch.sum()
    if tot <= 0:
        return 0.0
    cos = float(ch @ t / (np.linalg.norm(ch) * np.linalg.norm(t)))
    return max(0.0, min(1.0, cos - float(ch[t == 0].sum() / tot)))


# ---------- Qt side ----------
try:
    from PyQt6.QtCore import QObject, QProcess, QTimer, pyqtProperty, pyqtSignal, pyqtSlot
except ImportError:  # pure part stays importable without Qt
    QObject = None

if QObject is not None:
    class Listener(QObject):
        """Owns pw-record. Signals: frame(f0, conf, rms, cents, midi) every hop, played(midi, cents, lag) once per plucked note (lag = seconds since the onset),
        stateChanged('off'|'on'|'error'). `feed()` pushes samples without a process (tests/shots)."""
        frame = pyqtSignal(float, float, float, float, int)
        played = pyqtSignal(int, float, float)
        stateChanged = pyqtSignal(str)

        def __init__(self, program="pw-record", check=True, parent=None):
            super().__init__(parent)
            self.program, self.check, self.state = program, check, "off"
            self.proc = self.pre = None
            self.buf, self.ring, self.t, self.tracker = b"", np.zeros(0), 0.0, NoteTracker()
            self.dog = QTimer(self)
            self.dog.setSingleShot(True)
            self.dog.setInterval(2000)
            self.dog.timeout.connect(lambda: self._fail("sin datos"))

        def _set(self, s):
            if s != self.state:
                self.state = s
                self.stateChanged.emit(s)

        def _fail(self, why=""):
            self.error_text = why
            self._kill()
            self._set("error")

        @pyqtSlot()
        def start(self):
            if self.proc or self.pre:
                return
            self.buf, self.ring, self.t, self.tracker = b"", np.zeros(0), 0.0, NoteTracker()
            self._set("on")
            if self.check:  # a missing --target silently falls back to the default source (the mic): verify it exists first
                self.pre = QProcess(self)
                self.pre.finished.connect(self._checked)
                self.pre.errorOccurred.connect(lambda *_: self.pre and self._fail("pactl"))
                self.pre.start("pactl", ["list", "short", "sources"])
                self.dog.start()  # pactl must not hang forever either
            else:
                self._launch()

        def _checked(self, *_):
            if not self.pre:
                return
            out = bytes(self.pre.readAllStandardOutput()).decode(errors="replace")
            self.pre.deleteLater()
            self.pre = None
            if any(len(c := ln.split("\t")) > 1 and c[1] == SOURCE for ln in out.splitlines()):
                self._launch()
            else:
                self._fail("fuente no encontrada")

        def _launch(self):
            self.proc = QProcess(self)
            self.proc.readyReadStandardOutput.connect(self._read)
            self.proc.errorOccurred.connect(lambda *_: self.proc and self._fail("pw-record"))
            self.proc.finished.connect(lambda *_: self.proc and self._fail("pw-record terminó"))
            self.proc.start(self.program, ARGS)
            self.dog.start()

        def _kill(self):
            self.dog.stop()
            for name in ("pre", "proc"):
                p = getattr(self, name)
                setattr(self, name, None)
                if p:  # never wait on the UI thread: SIGKILL now, free the object when the OS reports it gone
                    if p.state() == QProcess.ProcessState.NotRunning:
                        p.deleteLater()
                    else:
                        p.finished.connect(p.deleteLater)
                        p.kill()

        @pyqtSlot()
        def stop(self):
            self._kill()
            self._set("off")

        def _read(self):
            if not self.proc:  # late readyRead after stop()
                return
            self.dog.start()
            self.buf += bytes(self.proc.readAllStandardOutput())
            n = len(self.buf) // 8 * 8
            if n:
                a = np.frombuffer(self.buf[:n], dtype="<f4").reshape(-1, 2).mean(axis=1)
                self.buf = self.buf[n:]
                self.feed(a)

        def feed(self, samples):
            """Mono float samples (any length); runs the DSP for every full hop."""
            self.ring = np.concatenate((self.ring, np.asarray(samples, dtype=np.float64)))
            while len(self.ring) >= WIN:
                w = self.ring[:WIN]
                f0, conf = yin(w)
                rms = rms_of(w[-HOP:])
                self.t += HOP / SR
                midi, cents = note_of(f0) if f0 > 0 else (0, 0.0)
                self.frame.emit(f0, conf, rms, cents, midi)
                ev = self.tracker.push(f0, conf, rms, self.t)
                if ev:
                    self.played.emit(ev[0], ev[1], ev[2] - ev[3])
                self.ring = self.ring[HOP:]
