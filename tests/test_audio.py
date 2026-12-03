import sys
import time
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import audio  # noqa: E402

SR = audio.SR
RNG = np.random.default_rng(1)


def tone(midi, dur=0.5, amp=0.3, noise=0.003, decay=0.0, start=0.0):
    t = np.arange(int(SR * dur)) / SR
    f = audio.midi_hz(midi)
    y = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 6)) * amp * np.exp(-decay * t)
    y = np.where(t >= start, y, 0.0)
    return y + RNG.normal(0, noise, len(t))


def chord(midis):
    return sum(tone(m, 0.4, 0.12, 0.001) for m in midis)


def run(sig):
    tr, ev, t = audio.NoteTracker(), [], 0.0
    for i in range(0, len(sig) - audio.WIN + 1, audio.HOP):
        w = sig[i:i + audio.WIN]
        f0, c = audio.yin(w)
        t += audio.HOP / SR
        e = tr.push(f0, c, audio.rms_of(w[-audio.HOP:]), t)
        if e:
            ev.append((t, e))
    return ev


class Pitch(unittest.TestCase):
    def test_every_semitone_e2_to_e6(self):
        for m in range(40, 89):
            f0, c = audio.yin(tone(m, 0.1)[:audio.WIN])
            midi, cents = audio.note_of(f0)
            self.assertEqual(midi, m, m)
            self.assertLess(abs(cents), 3, m)
            self.assertGreater(c, 0.8)

    def test_silence_and_noise_floor(self):
        self.assertEqual(audio.yin(np.zeros(audio.WIN)), (0.0, 0.0))

    def test_hop_time(self):
        w = tone(40, 0.1)[:audio.WIN]
        t0 = time.perf_counter()
        for _ in range(50):
            audio.yin(w)
        self.assertLess((time.perf_counter() - t0) / 50, 0.005)


class Events(unittest.TestCase):
    def test_onset_and_single_event(self):
        sig = np.concatenate((RNG.normal(0, 0.001, SR // 2), tone(45, 1.5, decay=1.5)))
        ev = run(sig)
        self.assertEqual(len(ev), 1)  # held/decaying tone = one event
        self.assertEqual(ev[0][1][0], 45)
        self.assertLess(abs(ev[0][0] - 0.5 - 0.1), 0.2)  # reported within the stability delay of the pluck

    def test_onset_time(self):
        o, hits = audio.Onset(), []
        sig = np.concatenate((RNG.normal(0, 0.001, SR // 2), tone(50, 0.5)))
        for i in range(0, len(sig) - audio.HOP, audio.HOP):
            if o.push(audio.rms_of(sig[i:i + audio.HOP]), (i + audio.HOP / 2) / SR):
                hits.append((i + audio.HOP / 2) / SR)
        self.assertEqual(len(hits), 1)
        self.assertLess(abs(hits[0] - 0.5), 0.025)

    def test_ringing_pitch_drift_does_not_refire(self):
        # the string keeps ringing and its detected pitch jumps (octave slip / sympathetic note) with no new pluck
        a = tone(45, 0.6, decay=1.0)
        b = tone(57, 0.6, amp=0.3 * np.exp(-0.6), decay=1.0)
        self.assertEqual([e[1][0] for e in run(np.concatenate((RNG.normal(0, 0.001, SR // 4), a, b)))], [45])

    def test_two_plucks_same_note(self):
        gap = RNG.normal(0, 0.001, SR // 4)
        sig = np.concatenate((tone(52, 0.6, decay=6), gap, tone(52, 0.6, decay=6)))
        self.assertEqual([e[1][0] for e in run(sig)], [52, 52])


class Chords(unittest.TestCase):
    CH = {"Am": (0, "m", (45, 52, 57, 60, 64)), "C": (0, "", (48, 52, 55, 60, 64)), "E": (4, "", (40, 47, 52, 56, 59, 64)),
          "G7": (7, "7", (43, 47, 50, 55, 59, 65))}
    CH["Am"] = (9, "m", CH["Am"][2])
    WRONG = {"Am": (0, ""), "C": (9, "m"), "E": (4, "m"), "G7": (7, "")}

    def test_asked_chord_wins(self):
        for name, (root, q, notes) in self.CH.items():
            ch = audio.chroma(chord(notes))
            good = audio.chord_match(ch, root, q)
            wr, wq = self.WRONG[name]
            self.assertGreater(good - audio.chord_match(ch, wr, wq), 0.15, name)
            others = [audio.chord_match(ch, r, qq) for r in range(12) for qq in ("", "m", "7") if (r, qq) != (root, q)]
            self.assertGreater(good, max(others), name)

    def test_silence(self):
        self.assertEqual(audio.chord_match(np.zeros(12), 0, ""), 0.0)


class ListenerQt(unittest.TestCase):
    def test_feed_and_error(self):
        import os
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtGui import QGuiApplication
        app = QGuiApplication.instance() or QGuiApplication([])
        L = audio.Listener(check=False)
        frames, played = [], []
        L.frame.connect(lambda *a: frames.append(a))
        L.played.connect(lambda *a: played.append(a))
        L.feed(np.concatenate((RNG.normal(0, 0.001, SR // 4), tone(40, 0.8, decay=2))))
        self.assertGreater(len(frames), 10)
        self.assertEqual([p[0] for p in played], [40])
        bad = audio.Listener(program="/nonexistent/pw-record", check=False)
        states = []
        bad.stateChanged.connect(states.append)
        bad.start()
        for _ in range(20):
            app.processEvents()
            time.sleep(0.01)
        self.assertEqual(bad.state, "error")
        bad.stop()
        self.assertEqual(bad.state, "off")


if __name__ == "__main__":
    unittest.main()
