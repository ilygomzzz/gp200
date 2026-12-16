import sys
import time
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import audio  # noqa: E402
import synth  # noqa: E402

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

    def test_event_carries_onset_time(self):
        ev = run(np.concatenate((RNG.normal(0, 0.001, SR // 2), tone(50, 0.8, decay=2))))
        self.assertLess(abs(ev[0][1][3] - 0.5), 0.025)
        self.assertGreater(ev[0][1][2], ev[0][1][3])

    def test_ringing_pitch_drift_does_not_refire(self):
        # the string keeps ringing and its detected pitch jumps (octave slip / sympathetic note) with no new pluck
        a = tone(45, 0.6, decay=1.0)
        b = tone(57, 0.6, amp=0.3 * np.exp(-0.6), decay=1.0)
        self.assertEqual([e[1][0] for e in run(np.concatenate((RNG.normal(0, 0.001, SR // 4), a, b)))], [45])

    def test_two_plucks_same_note(self):
        gap = RNG.normal(0, 0.001, SR // 4)
        sig = np.concatenate((tone(52, 0.6, decay=6), gap, tone(52, 0.6, decay=6)))
        self.assertEqual([e[1][0] for e in run(sig)], [52, 52])

    def test_brushed_strings_are_not_notes(self):
        gap = RNG.normal(0, 0.001, SR // 4)
        brush, pluck = lambda m: tone(m, 0.3, 0.03, 0.001, 6), lambda m: tone(m, 0.5, 0.15, decay=3)  # noqa: E731
        sig = np.concatenate((gap, brush(57), gap, pluck(45), gap, brush(50), gap, brush(59), gap, pluck(52)))
        self.assertEqual([e[1][0] for e in run(sig)], [45, 52])
        thud = np.concatenate((gap, tone(57, 0.5, 0.15, decay=60)))  # loud but choked at once
        self.assertEqual(run(thud), [])

    def test_brush_just_before_the_pluck_does_not_hide_it(self):
        sig = np.concatenate((RNG.normal(0, 0.001, SR // 4), tone(57, 0.06, 0.02, 0.001), tone(45, 0.6, 0.15, decay=3)))
        self.assertEqual([e[1][0] for e in run(sig)], [45])

    def test_a_quieter_preset_is_followed(self):
        gap = RNG.normal(0, 0.0005, SR // 4)
        sig = np.concatenate([x for _ in range(8) for x in (gap, tone(45, 0.5, 0.02, 0.0005, 3))])
        self.assertGreaterEqual(len(run(sig)), 4)

    def test_strums_over_a_ringing_driven_chord_are_all_heard(self):
        n, step = 12, 0.5
        x = synth.render([e for i in range(n) for e in synth.strum([45, 52, 57, 60, 64], 0.5 + i * step, 1.5)])
        for drive in (1, 10):
            ls, hits, looks = audio.Listener(check=False), [], []
            ls.want_chords = True
            ls.struck.connect(lambda: hits.append(ls.t))
            ls.chord.connect(lambda st, lag: looks.append(st))
            ls.feed(0.3 * np.tanh(drive * x))
            self.assertEqual((len(hits), len(looks)), (n, n), drive)
            late = [t - 0.5 - i * step for i, t in enumerate(hits)]
            self.assertLess(max(late) - min(late), 0.06)

    def test_a_brush_is_not_a_strum(self):
        gap, out = RNG.normal(0, 0.001, SR // 4), []
        ls = audio.Listener(check=False)
        ls.want_chords = True
        ls.chord.connect(lambda st, lag: out.append(st))
        ls.feed(np.concatenate((gap, 0.1 * chord((45, 52, 57)), gap)))
        self.assertEqual(len(out), 0)
        ls.feed(np.concatenate((chord((45, 52, 57)), gap)))
        self.assertEqual(len(out), 1)


class Readout(unittest.TestCase):
    HOP = audio.HOP / SR

    def feed(self, f, frames, t0=0.0):
        """frames = [(f0, conf, rms)] one per hop -> list of (t, output)."""
        out = []
        for i, (f0, c, r) in enumerate(frames):
            o = f.push(f0, c, r, t0 + i * self.HOP)
            if o is not None:
                out.append((t0 + i * self.HOP, o))
        return out

    def test_alternating_neighbours_never_flip(self):
        e, f = audio.midi_hz(40), audio.midi_hz(41)
        out = self.feed(audio.ReadoutFilter(), [(e if i % 2 else f, 0.95, 0.2) for i in range(60)])
        self.assertEqual(out, [])
        flt = audio.ReadoutFilter()  # E established first, then E/F alternation: still E
        self.feed(flt, [(e, 0.95, 0.2)] * 10)
        out = self.feed(flt, [(e if i % 2 else f, 0.95, 0.2) for i in range(60)], 10 * self.HOP)
        self.assertTrue(all(o.get("midi") == 40 for _, o in out))

    def test_name_never_sticks_past_the_nearest_note(self):
        f = audio.ReadoutFilter()
        self.feed(f, [(audio.midi_hz(40), 0.95, 0.2)] * 10)
        out = self.feed(f, [(audio.midi_hz(40) * 2 ** (60 / 1200), 0.95, 0.2)] * 30, 10 * self.HOP)  # +60 c = 41 at -40 c
        self.assertEqual([o for _, o in out if o][-1]["midi"], 41)
        self.assertTrue(all(abs(o["cents"]) < 50 for _, o in out if o and o["midi"] == 41))

    def test_step_switches_within_100ms(self):
        f, e, fa = audio.ReadoutFilter(), audio.midi_hz(40), audio.midi_hz(41)
        out = self.feed(f, [(e, 0.95, 0.2)] * 20 + [(fa, 0.95, 0.2)] * 20)
        self.assertEqual([o["midi"] for _, o in out if o], [40, 41])
        self.assertEqual(out[0][0], 3 * self.HOP)  # 4th hop: first note shown after ~64 ms
        dt = out[1][0] - 20 * self.HOP
        self.assertTrue(0.06 <= dt <= 0.11, dt)

    def test_noisy_pitch_is_steady_and_unbiased(self):
        f, rng, base = audio.ReadoutFilter(), np.random.default_rng(3), audio.midi_hz(45)
        frames = [(base * 2 ** (rng.uniform(-8, 8) / 1200), 0.95, 0.2) for _ in range(200)]
        out = [o["cents"] for _, o in self.feed(f, frames) if o][10:]
        self.assertLessEqual(float(np.std(out)), 2.0)
        self.assertLessEqual(abs(float(np.mean(out))), 1.0)

    def test_hold_pins_the_judged_note(self):
        f, e = audio.ReadoutFilter(), audio.midi_hz(40)
        self.feed(f, [(e, 0.95, 0.2)] * 10)
        o = f.hold(52, 1.0)
        self.assertEqual((o["midi"], o["held"]), (52, True))
        out = self.feed(f, [(e, 0.95, 0.2)] * 20, 1.0)  # 0.43 s of another pitch
        self.assertTrue(all(o.get("midi") == 52 for _, o in out))
        out = self.feed(f, [(e, 0.95, 0.2)] * 10, 1.6)
        self.assertEqual([o["midi"] for _, o in out if o][-1], 40)
        self.assertFalse(out[0][1]["held"])
        g = audio.ReadoutFilter()  # boundary: still held just before 0.5 s, released at 0.5 s
        self.feed(g, [(e, 0.95, 0.2)] * 10)
        g.hold(52, 1.0)
        self.assertTrue(all(o.get("held", True) for _, o in self.feed(g, [(e, 0.95, 0.2)] * 40, 1.0) if o and o["midi"] == 52 and _ < 1.5))
        self.assertTrue(all(not o["held"] for _, o in self.feed(g, [(e, 0.95, 0.2)] * 5, 1.5) if o))

    def test_silence_clears_after_250ms(self):
        f, e = audio.ReadoutFilter(), audio.midi_hz(40)
        self.feed(f, [(e, 0.95, 0.2)] * 10)
        out = self.feed(f, [(0.0, 0.0, 0.0)] * 20, 10 * self.HOP)
        self.assertEqual(out, [(out[0][0], {})])
        self.assertTrue(0.24 <= out[0][0] - 10 * self.HOP + self.HOP <= 0.3)


class Chords(unittest.TestCase):
    CH = {"Am": (0, "m", (45, 52, 57, 60, 64)), "C": (0, "", (48, 52, 55, 60, 64)), "E": (4, "", (40, 47, 52, 56, 59, 64)),
          "G7": (7, "7", (43, 47, 50, 55, 59, 65))}
    CH["Am"] = (9, "m", CH["Am"][2])
    WRONG = {"Am": (0, ""), "C": (9, "m"), "E": (4, "m"), "G7": (7, "")}

    def test_asked_chord_passes_and_wrong_one_fails(self):
        for name, (root, q, notes) in self.CH.items():
            st = audio.strengths(chord(notes)[4000:])
            pcs = {n % 12 for n in notes}
            self.assertTrue(audio.chord_check(st, pcs)[0], name)
            wr, wq = self.WRONG[name]
            if not {(wr + i) % 12 for i in {"": (0, 4, 7), "m": (0, 3, 7)}[wq]} < pcs:
                self.assertFalse(audio.chord_check(st, {(wr + i) % 12 for i in {"": (0, 4, 7), "m": (0, 3, 7)}[wq]})[0], name)

    def test_says_what_is_missing(self):
        st = audio.strengths(chord((48, 55, 60))[4000:])  # Do without its third
        ok, miss, _ = audio.chord_check(st, {0, 4, 7})
        self.assertEqual((ok, miss), (False, 4))

    def test_silence(self):
        self.assertEqual(audio.strengths(np.zeros(9000)).max(), 0.0)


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
        L, strums, hits = audio.Listener(check=False), [], []
        L.want_chords = True
        L.chord.connect(lambda st, lag: strums.append((st, lag)))
        L.struck.connect(lambda: hits.append(1))
        L.feed(np.concatenate((np.zeros(SR // 4), synth.render(synth.strum([48, 52, 55, 60, 64]), 1.0))))
        self.assertEqual((len(strums), len(hits)), (1, 1))
        self.assertTrue(audio.chord_check(strums[0][0], {0, 4, 7})[0])
        self.assertTrue(0.2 < strums[0][1] < 0.35)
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
