"""Audio layer (spec 006): pure numpy DSP (YIN pitch, onsets, note tracker, chord check) + `Listener`, which reads the pedal's
PipeWire source `gp200_stereo_clean` through `pw-record` in a QProcess. Audio is never written to disk; nothing here talks MIDI."""
import math
from functools import lru_cache

import numpy as np

from synth import pluck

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
        if t - self.last < 0.08:
            self.hist = [max(self.hist + [rms])]  # a strum keeps growing for a while: its peak is the baseline, so it counts once
        else:
            self.hist = (self.hist + [rms])[-self.n:]
        if hit:
            self.last, self.hist = t, [rms]  # the attack is the new baseline
        return hit


class Attack:
    """Pluck or strum by change of timbre: the share of the spectrum that is new against two hops ago. Unlike `Onset` it needs no rise in level,
    so it hears attacks over ringing strings and through a compressed or distorted preset. `push(window, rms, t)` -> bool; refractory 100 ms."""
    # Synthetic strums and notes at 60-120 hits a minute, clean to heavy drive: 19-20 of 20 heard (`Onset`: 1 with drive), none invented in a ringing chord.
    # shortcut: a wide vibrato also counts, harmless for rhythm and chords; don't arm single notes with it as it is.
    # On the user's guitar (2026-12-16) an attack is 0.5-0.8 new, a ringing string 0-0.05; letting go of the strings 0.1-0.25, but quiet: hence `floor`.
    NEW, GAP = 0.15, 0.1

    def __init__(self):
        self.prev, self.last, self.han = [None, None], -1e9, np.hanning(WIN)

    def push(self, w, rms, t, floor=0.004, sure=False):
        """`sure`: the level already says it is an attack; nothing under `floor` counts."""
        m = np.sqrt(np.abs(np.fft.rfft(w * self.han))[3:340])  # 70 Hz to 8 kHz
        old, self.prev = self.prev[0], [self.prev[1], m]
        new = 0.0
        if old is not None:  # each bin against its neighbours too: a bend is not an attack
            wide = np.maximum(old, np.maximum(np.append(old[1:], 0), np.insert(old[:-1], 0, 0)))
            new = float(np.maximum(0, m - wide).sum() / (m.sum() + 1e-9))
        if t - self.last < self.GAP or rms < floor or not (sure or new > self.NEW):
            return False
        self.last = t
        return True


class NoteTracker:
    """Frames -> one event per plucked note: after an onset the pitch must stay within +-40 c of itself for 3 hops;
    then `push` returns (midi, cents, t, t_onset) once. A ringing string never re-fires, even if its pitch drifts: only a new
    pluck (onset) does. A string that is only brushed doesn't count: the attack must reach LOUD of `ref` (how hard this player
    usually plucks) and still ring at RING of its own peak."""
    # Measured on the user's guitar (2026-12-16): plucked notes peak at 0.08-0.2 RMS, handling noise between phrases at 0.02-0.055.
    LOUD, RING, REF = 0.35, 0.3, 0.1

    def __init__(self, hop_s=HOP / SR, ref=REF):
        self.onset, self.armed, self.cand, self.cnt, self.hop_s = Onset(hop_s), False, None, 0, hop_s
        self.since, self.t_onset, self.hit = 0, 0.0, False
        self.ref, self.peak, self.soft = ref, 0.0, False

    def push(self, f0, conf, rms, t):
        self.hit = self.onset.push(rms, t)  # this hop is a pluck
        if self.hit:
            self.armed, self.cand, self.cnt, self.since, self.t_onset, self.peak, self.soft = True, None, 0, 0, t, 0.0, False
        if self.peak < self.LOUD * self.ref <= rms:  # the pluck itself after a brush: what was heard so far was the brush
            self.cand, self.cnt = None, 0
        self.peak = max(self.peak, rms)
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
            if self.peak < self.LOUD * self.ref:
                if not self.soft:  # once per attack
                    self.soft = True
                    self.quieter()
                self.armed = self.since < 20
            elif rms >= self.RING * self.peak:
                self.armed = False
                self.learn(self.peak)
                return midi, cents, t, self.t_onset
        return None

    def learn(self, peak): self.ref += 0.3 * (peak - self.ref)

    def quieter(self): self.ref *= 0.85  # a quieter preset or a softer hand is followed after a few notes

    def strum(self, peak):
        """Was an attack this loud a real strum, not a brush?"""
        if peak < self.LOUD * self.ref:
            self.quieter()
            return False
        self.learn(0.6 * peak)  # `ref` is about single notes; a chord is louder
        return True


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


CHORD_N, NOTES = 8192, range(40, 89)  # samples per chord look; E2..E6
_EDGES = np.searchsorted(np.fft.rfftfreq(2 * CHORD_N, 1 / SR), 440 * 2 ** ((np.arange(38, 104) - 69.5) / 12))


def _semitones(x):
    """Peak magnitude per semitone band (Hann, zero-padded), compressed, max 1."""
    m = np.abs(np.fft.rfft(x[-CHORD_N:] * np.hanning(CHORD_N), 2 * CHORD_N))
    v = np.array([m[a:max(b, a + 1)].max() for a, b in zip(_EDGES[:-1], _EDGES[1:])])
    return (v / (v.max() + 1e-12)) ** 0.6


@lru_cache(maxsize=1)
def atoms():
    """Semitone spectrum of every single note (columns = NOTES). ~0.1 s the first time: call it off the UI thread beforehand."""
    return np.array([_semitones(pluck(m, 0.3)[int(0.08 * SR):]) for m in NOTES]).T


def strengths(x):
    """How loud each pitch class (C..B) rings in a strum, 0..1: the spectrum split into notes (NMF with fixed atoms), so overtones don't count as notes."""
    x = np.asarray(x, dtype=np.float64)
    if len(x) < CHORD_N or rms_of(x[-CHORD_N:]) < 1e-3:
        return np.zeros(12)
    w = atoms()
    g, b, h = w.T @ w, w.T @ _semitones(x), np.full(w.shape[1], 0.1)
    for _ in range(150):
        h *= b / (g @ h + 0.02)
    out = np.zeros(12)
    np.maximum.at(out, np.array(NOTES) % 12, h)
    return out / (out.max() + 1e-12)


def chord_check(st, pcs):
    """Strum strengths against the asked pitch classes -> (ok, missing pc | None, foreign pc | None).
    Tuned on synthetic strums only (numbers in spec 008 notes.md); an added 7th (Do / Domaj7) is the usual false accept."""
    pcs = set(pcs)
    low = min(pcs, key=lambda p: st[p])
    other = max(set(range(12)) - pcs, key=lambda p: st[p])
    if st[low] >= 0.25 and st[low] >= st[other]:
        return True, None, None
    return False, (low if st[low] < 0.35 else None), (other if st[other] >= 0.35 else None)


# ---------- Qt side ----------
try:
    from PyQt6.QtCore import QObject, QProcess, QTimer, pyqtProperty, pyqtSignal, pyqtSlot
except ImportError:  # pure part stays importable without Qt
    QObject = None

if QObject is not None:
    class Listener(QObject):
        """Owns pw-record. Signals: frame(f0, conf, rms, cents, midi) every hop, played(midi, cents, lag) once per plucked note (lag = seconds since the onset),
        struck() at every pluck or strum, chord(strengths, lag) 250 ms after it when `want_chords`, stateChanged('off'|'on'|'error'). `feed()` pushes samples without a process (tests/shots)."""
        frame = pyqtSignal(float, float, float, float, int)
        played = pyqtSignal(int, float, float)
        struck = pyqtSignal()
        chord = pyqtSignal(object, float)
        stateChanged = pyqtSignal(str)

        def __init__(self, program="pw-record", check=True, parent=None):
            super().__init__(parent)
            self.program, self.check, self.state = program, check, "off"
            self.proc = self.pre = None
            self.want_chords, self.tail, self.chord_at = False, np.zeros(0), None
            self.buf, self.ring, self.t, self.tracker = b"", np.zeros(0), 0.0, NoteTracker()
            self.attack, self.loud = Attack(), 0.0  # loud: peak level since the last attack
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
            self.buf, self.ring, self.t, self.tracker = b"", np.zeros(0), 0.0, NoteTracker(ref=self.tracker.ref)
            self.attack = Attack()
            self.tail, self.chord_at = np.zeros(0), None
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
                hit = self.attack.push(w, rms, self.t, max(0.004, 0.15 * self.tracker.ref), self.tracker.hit)
                self.loud = rms if hit else max(self.loud, rms)
                if hit:
                    self.struck.emit()
                if self.want_chords:
                    self._chord(w[-HOP:], hit)
                self.ring = self.ring[HOP:]

        def _chord(self, hop, hit):
            self.tail = np.concatenate((self.tail, hop))[-CHORD_N:]
            if hit:
                self.chord_at = self.t + 0.25  # the look starts 80 ms after the attack; a new strum restarts the wait
            if self.chord_at is not None and self.t >= self.chord_at and len(self.tail) == CHORD_N:
                at, self.chord_at = self.chord_at, None
                if self.tracker.strum(self.loud):
                    self.chord.emit(strengths(self.tail), self.t - at + 0.25)
