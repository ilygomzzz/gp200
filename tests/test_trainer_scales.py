import os
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import scales as S  # noqa: E402
import trainer as T  # noqa: E402
from chat import ChatStore  # noqa: E402
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QObject, pyqtSignal  # noqa: E402
from PyQt6.QtGui import QGuiApplication  # noqa: E402

APP = None


def setUpModule():
    global APP
    APP = QGuiApplication.instance() or QGuiApplication([])


class FakeMetro(QObject):
    beat, light, soundError = pyqtSignal(int), pyqtSignal(int), pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.lat_ms, self.started, self.stopped = 0, None, 0

    def start(self, bpm):
        self.started = bpm
        return 100.0

    def stop(self):
        self.stopped += 1


def mk(data=None, **meta):
    path = Path(tempfile.mkdtemp()) / "t.json"
    store = ChatStore(path)
    if data is not None:
        store.save(data)
    t = T.Trainer(store, rng=random.Random(3))
    m = FakeMetro()
    s = S.Scales(t, m, device=lambda: "dev1", clock=lambda: 1000.0, rng=random.Random(1))
    s.meta.update(meta)
    return s, m, path


def midi(pos):
    return T.note_at(*pos)


class Pure(unittest.TestCase):
    def test_pitch_classes_a_and_c(self):
        want = {"maj": [0, 2, 4, 5, 7, 9, 11], "min": [0, 2, 3, 5, 7, 8, 10], "pmaj": [0, 2, 4, 7, 9], "pmin": [0, 3, 5, 7, 10],
                "blues": [0, 3, 5, 6, 7, 10], "dor": [0, 2, 3, 5, 7, 9, 10], "phr": [0, 1, 3, 5, 7, 8, 10], "lyd": [0, 2, 4, 6, 7, 9, 11],
                "mix": [0, 2, 4, 5, 7, 9, 10], "loc": [0, 1, 3, 5, 6, 8, 10], "hmin": [0, 2, 3, 5, 7, 8, 11]}
        self.assertEqual(len(S.SCALES), 11)
        for sc, iv in want.items():
            self.assertEqual(S.pcs(0, sc), iv)
            self.assertEqual(S.pcs(9, sc), [(9 + i) % 12 for i in iv])

    def names(self, root, flat, sc):
        return [n for n, _ in S.spell(root, flat, sc)]

    def test_spelling(self):
        self.assertEqual(self.names(9, False, "min"), ["La", "Si", "Do", "Re", "Mi", "Fa", "Sol"])
        self.assertIn("Sib", self.names(5, False, "maj"))
        self.assertEqual(self.names(6, False, "maj"), ["Fa#", "Sol#", "La#", "Si", "Do#", "Re#", "Mi#"])
        self.assertEqual(self.names(6, True, "maj"), ["Solb", "Lab", "Sib", "Dob", "Reb", "Mib", "Fa"])
        self.assertEqual(S.pcs(6, "maj"), S.pcs(6, "maj"))
        self.assertEqual(self.names(9, False, "pmin"), ["La", "Do", "Re", "Mi", "Sol"])
        self.assertEqual(self.names(9, False, "blues"), ["La", "Do", "Re", "Mib", "Mi", "Sol"])  # b5 of the minor key
        self.assertEqual(S.spell(9, False, "min")[0], ("La", "A"))
        self.assertEqual(self.names(10, True, "hmin")[:3], ["Sib", "Do", "Reb"])
        self.assertTrue(any("bb" in n or "##" in n for k in range(12) for f in (True, False) for n in self.names(k, f, "hmin")))

    def test_am_pentatonic_boxes(self):
        want = {1: [5, 8, 5, 7, 5, 7, 5, 7, 5, 8, 5, 8], 2: [8, 10, 7, 10, 7, 10, 7, 9, 8, 10, 8, 10], 3: [10, 12, 10, 12, 10, 12, 9, 12, 10, 13, 10, 12],
                4: [12, 15, 12, 15, 12, 14, 12, 14, 13, 15, 12, 15], 5: [15, 17, 15, 17, 14, 17, 14, 17, 15, 17, 15, 17]}
        for k, frets in want.items():
            b = S.box(9, "pmin", k)
            self.assertEqual([f for _, f in b], frets, k)
            self.assertEqual([s for s, _ in b], [6, 6, 5, 5, 4, 4, 3, 3, 2, 2, 1, 1])

    def test_c_major_box_1(self):
        self.assertEqual(S.box(0, "maj", 1), [(6, 8), (6, 10), (6, 12), (5, 8), (5, 10), (5, 12), (4, 9), (4, 10), (4, 12),
                                              (3, 9), (3, 10), (3, 12), (2, 10), (2, 12), (2, 13), (1, 10), (1, 12), (1, 13)])

    def test_every_box_is_ascending_and_on_the_neck(self):
        for sc in S.SCALES:
            self.assertEqual(S.box_count(sc), 5 if len(S.SCALES[sc][0]) <= 6 else 7)
            for r in range(12):
                for k in range(1, S.box_count(sc) + 1):
                    b = S.box(r, sc, k)
                    ps = [midi(p) for p in b]
                    self.assertTrue(all(0 <= f <= 24 for _, f in b) and ps == sorted(set(ps)), (sc, r, k))

    def test_consecutive_boxes_share_notes(self):
        for sc in S.SCALES:
            for r in range(12):
                for k in range(1, S.box_count(sc) + 1):
                    k2, nxt = S.partner(r, sc, k)  # includes the wrap from the last box to box 1 an octave up
                    self.assertTrue(S.shared(S.box(r, sc, k), nxt), (sc, r, k, k2))

    def test_blues_box_inserts_the_flat_five(self):
        b = S.box(9, "blues", 1)
        self.assertEqual(len(b), 14)
        self.assertIn((5, 6), b)  # Eb next to D (5, 5)

    def test_shared_notes(self):
        sh = S.shared(S.box(9, "pmin", 2), S.box(9, "pmin", 3))
        self.assertEqual(sh, [(6, 10), (5, 10), (4, 10), (3, 9), (2, 10), (1, 10)])
        self.assertEqual(S.span(S.box(9, "pmin", 1)), (5, 8))

    def test_run_and_connect_sequences(self):
        b = S.box(9, "pmin", 1)
        seq = S.run_seq(b)
        self.assertEqual((len(seq), seq[11], seq[-1]), (23, b[-1], b[0]))
        self.assertEqual(len(S.run_seq(S.box(0, "maj", 1))), 35)
        c = S.connect_seq(9, "pmin", 2)
        self.assertEqual(c[:12], S.box(9, "pmin", 2))
        self.assertEqual(c[12:], list(reversed(S.box(9, "pmin", 3))))
        k, wrap = S.partner(9, "pmin", 5)  # last box wraps to box 1, an octave up when it fits
        self.assertEqual(k, 1)
        self.assertEqual(midi(wrap[0]), midi(S.box(9, "pmin", 1)[0]) + (12 if max(f for _, f in wrap) <= 24 and wrap != S.box(9, "pmin", 1) else 0))
        self.assertTrue(all(0 <= f <= 24 for _, f in wrap))

    def test_judge_seq(self):
        seq = S.run_seq(S.box(9, "pmin", 1))
        self.assertEqual(S.judge_seq(seq, 0, midi(seq[0])), "hit")
        self.assertEqual(S.judge_seq(seq, 1, midi(seq[0])), "repeat")
        self.assertEqual(S.judge_seq(seq, 1, midi(seq[0]) + 1), "wrong")
        self.assertEqual(S.judge_seq(seq, 0, midi(seq[0]) + 12), "wrong")

    def test_timing(self):
        self.assertAlmostEqual(S.timing(10.5, 10.0, 0.5, 1, 0), 0.0)
        self.assertAlmostEqual(S.timing(10.45, 10.0, 0.5, 1, 0), -50.0)
        self.assertAlmostEqual(S.timing(10.68, 10.0, 0.5, 1, 180), 0.0)  # heard 180 ms late
        self.assertTrue(S.on_time(50) and S.on_time(-50) and not S.on_time(51))

    def test_degrees(self):
        self.assertEqual(S.degree_names("min"), ["1", "2", "♭3", "4", "5", "♭6", "♭7"])
        self.assertEqual(S.degree_pcs(9, "min", "♭7"), 7)  # Sol
        self.assertEqual(S.degree_pcs(0, "lyd", "♯4"), 6)
        self.assertEqual(S.degree_names("blues"), ["1", "♭3", "4", "♭5", "5", "♭7"])

    def test_calibrate(self):
        clicks = [10.0 + n for n in range(8)]
        self.assertEqual(S.calibrate([c + 0.18 for c in clicks], clicks), 180)
        self.assertEqual(S.calibrate([c + 0.18 + (0.01 if n % 2 else -0.01) for n, c in enumerate(clicks)], clicks), 180)
        self.assertIsNone(S.calibrate([c + 0.18 for c in clicks[:4]], clicks))  # too few
        self.assertEqual(S.calibrate([c + 0.18 for c in clicks] + [clicks[2] + 0.6, clicks[4] + 0.45], clicks), 180)  # stray hits
        self.assertIsNone(S.calibrate([c + (0.05 if n % 2 else 0.2) for n, c in enumerate(clicks)], clicks))  # spread 150 ms
        self.assertEqual(S.calibrate([c - 0.04 for c in clicks], clicks), -40)  # played early: the model rejects it


class Store(unittest.TestCase):
    GOOD = {"pos": {}, "meta": {}, "scales": {"box": {"pmin:1": {"runs": 5, "clean": 2, "bpm": 80, "last": "2026-12-03"}}, "deg": {"min:♭7": {"hit": 3, "miss": 1, "ms": 4000}},
                                              "meta": {"root": 6, "flat": True, "scale": "maj", "box": 3, "view": "degrees", "bpm": 80, "sub": 2, "lat_ms": 180, "lat_dev": "x", "exercise": 2}}}

    def test_006_file_loads_untouched(self):
        s, _, _ = mk({"pos": {"1:0": {"hit": 3, "miss": 0, "ms": 100}}, "meta": {"zone": 12}})
        self.assertEqual(s.t.stats["1:0"]["hit"], 3)
        self.assertEqual((s.scale, s.root, s.lat_ms), ("pmin", 9, None))

    def test_good_file_round_trips(self):
        s, _, path = mk(self.GOOD)
        self.assertEqual((s.flat, s.lat_ms, s.lat_dev, s.box), (True, 180, "x", 3))
        s.setBpm(90)
        self.assertEqual(ChatStore(path).load()["scales"]["meta"]["bpm"], 90)
        self.assertEqual(ChatStore(path).load()["scales"]["box"]["pmin:1"]["clean"], 2)

    def test_malformed_scales_goes_to_bad(self):
        for bad in ({"box": [], "deg": {}, "meta": {}}, {"box": {}, "deg": {}, "meta": {"lat_ms": 900}}, {"box": {"zzz:1": {}}, "deg": {}, "meta": {}},
                    {"box": {}, "deg": {}, "meta": {"flat": 1}}, "x"):
            s, _, path = mk({"pos": {}, "meta": {}, "scales": bad})
            self.assertTrue(path.with_name("t.json.bad").exists(), bad)
            self.assertEqual(s.t.data.get("scales", {}).get("box", {}), {})


class Run(unittest.TestCase):
    def play(self, s, seq, now=1000.0, lag=0.0):
        for p in seq:
            s.on_played(midi(p), 0.0, lag, now)

    def test_box_run_order_repeat_and_store(self):
        s, m, path = mk(exercise=1)
        s.start()
        seq = list(s.seq)
        self.assertEqual(len(seq), 23)
        s.on_played(midi(seq[0]))
        s.on_played(midi(seq[0]))  # ringing repeat: ignored
        s.on_played(midi(seq[1]) + 1)  # wrong
        self.assertEqual((s.i, s.errors), (1, 1))
        self.assertTrue(s.rings)
        self.play(s, seq[1:])
        self.assertFalse(s.running)
        self.assertEqual((s.summary["done"], s.summary["errors"]), (23, 1))
        b = ChatStore(path).load()["scales"]["box"]["pmin:1"]
        self.assertEqual((b["runs"], b["clean"]), (1, 0))
        self.assertEqual(s.box_mark(1)[0], 1)
        s.start()
        self.play(s, s.seq)
        self.assertEqual(s.box_mark(1), (2, 2, 1))

    def test_other_octave_is_wrong_in_a_box_run(self):
        s, _, _ = mk(exercise=1)
        s.start()
        s.on_played(midi(s.seq[0]) + 12)
        self.assertEqual((s.i, s.errors), (0, 1))

    def test_metronome_needs_calibration_then_judges(self):
        s, m, path = mk(exercise=2, bpm=60)
        self.assertTrue(s.needs_calibration())
        s.start()
        self.assertTrue(s.calibrating)
        s.on_played(60, 0.0, 0.0, 99.0)
        for n in range(8):
            s.on_played(60, 0.0, 0.0, 100.0 + n + 0.2)
        s.onsets.append(1.0)  # junk before the grid: ignored by the window
        s._calib_done()
        self.assertEqual((s.lat_ms, s.lat_dev, s.running), (200, "dev1", False))
        self.assertFalse(s.needs_calibration())
        s.device = lambda: "other"  # default sink changed
        self.assertTrue(s.needs_calibration())
        s.device = lambda: "dev1"
        s.start()
        self.assertEqual((m.started, m.lat_ms), (60, 200))
        t0 = s.t0
        self.assertAlmostEqual(t0, 104.0)
        s.on_played(midi(s.seq[0]), 0.0, 0.0, t0 - 10)  # count-in: ignored
        self.assertEqual(s.i, 0)
        s.on_played(midi(s.seq[0]), 0.0, 0.0, t0 + 0.2 + 0.01)  # 10 ms late after the 200 ms headset delay
        s.on_played(midi(s.seq[1]), 0.0, 0.0, t0 + 1 + 0.2 - 0.15)  # 150 ms early
        s.on_played(midi(s.seq[2]), 0.0, 0.0, t0 + 2 + 0.2 + 0.15)  # 150 ms late
        self.assertEqual([k for _, k in s.done], [None, "early", "late"])
        self.assertAlmostEqual(s.offsets[0], 10.0, places=3)
        self.assertEqual(s.error, "")

    def test_calibration_rejected_keeps_uncalibrated(self):
        s, _, _ = mk(exercise=2)
        s.start()
        s.on_played(60, 0.0, 0.0, 100.2)
        s._calib_done()
        self.assertIsNone(s.lat_ms)
        self.assertEqual(s.calib_msg, "Repite: un golpe por clic, hacen falta 5 seguros")

    def test_negative_calibration_is_rejected(self):
        s, _, _ = mk(exercise=2)
        s.start()
        for n in range(8):
            s.on_played(60, 0.0, 0.0, 100.0 + n - 0.04)
        s._calib_done()
        self.assertIsNone(s.lat_ms)
        self.assertEqual(s.calib_msg, "Repite: tocaste antes del clic")

    def test_degree_any_octave_and_run(self):
        s, _, path = mk(exercise=3, scale="min")
        s.start()
        pc = s.q["pc"]
        s.on_played((pc + 1) % 12 + 60)
        self.assertEqual(s.errors, 1)
        s.on_played(pc + 36)
        self.assertTrue(s.wait)
        self.assertTrue(all(tr_ % 12 == pc for tr_ in (midi(p) for p, _ in s.done)))
        d = ChatStore(path).load()["scales"]["deg"]
        self.assertEqual(list(d.values())[0]["hit"], 1)
        self.assertEqual(list(d.values())[0]["miss"], 1)
        for _ in range(S.DEG_RUN):
            if s.running:
                s.on_played(s.q["pc"] + 48) if not s.wait else None
                s.advance()
        self.assertFalse(s.running)
        self.assertEqual(s.summary["done"], S.DEG_RUN)

    def test_connect_credits_both_boxes(self):
        s, _, _ = mk(exercise=4, box=2)
        s.start()
        self.assertEqual(len(s.seq), 24)
        self.play(s, s.seq)
        self.assertEqual((s.box_mark(2)[0], s.box_mark(3)[0]), (2, 2))

    def test_stop_stops_the_metronome(self):
        s, m, _ = mk(exercise=2)
        s.start()
        s.stop()
        self.assertGreaterEqual(m.stopped, 1)
        self.assertFalse(s.running)


class View(unittest.TestCase):
    def test_marks_box_info_and_lane(self):
        import bridge
        s, _, _ = mk(exercise=1, box=2)
        v = bridge.ScalesView(s, bridge.TrainerView(__import__("audio").Listener(check=False), s.t))
        m = {(x["s"], x["f"]): x for x in v.marks}
        self.assertEqual(m[(6, 10)]["kind"], "scale")
        self.assertTrue(m[(6, 10)]["shared"])
        self.assertEqual(m[(6, 5)]["kind"], "out")
        self.assertEqual(m[(1, 5)]["label"], "")  # out-of-box dots carry no label
        self.assertEqual(m[(3, 7)]["label"], "Re")
        self.assertEqual((v.boxInfo["lo"], v.boxInfo["hi"], v.boxInfo["label"], v.boxInfo["nlabel"]), (7, 10, "Caja 2", "caja 3"))
        s.offsets = [10.0, -80.0, 400.0]
        self.assertEqual([x["kind"] for x in v.lane], ["ok", "early", "late"])
        self.assertEqual(v.lane[2]["ms"], 200)


class Clock:
    def __init__(self):
        self.t = 50.0

    def __call__(self):
        return self.t


class Metro(unittest.TestCase):
    def test_no_drift_over_200_beats(self):
        c, rng = Clock(), random.Random(5)
        m = S.Metronome(play=False, clock=c)
        heard = []
        m.beat.connect(lambda i: heard.append((i, c.t)))
        t0 = m.start(120)
        for _ in range(200):
            c.t = m.next_t + rng.uniform(0, 0.004)  # the timer fires up to 4 ms late
            m._fire()
        self.assertAlmostEqual(m.next_t, t0 + 200 * 0.5, places=9)
        self.assertLess(max(abs(t - (t0 + i * 0.5)) for i, t in heard), 0.0041)
        self.assertGreater(m.timer.interval(), 400)  # re-armed against the grid, not +500 ms of drift
        m.stop()
        self.assertFalse(m.timer.isActive())

    def test_light_follows_the_click_by_lat_ms(self):
        c = Clock()
        m = S.Metronome(play=False, clock=c)
        later, lights, beats = [], [], []
        m._later = lambda ms, fn: later.append((ms, fn))
        m.light.connect(lights.append)
        m.beat.connect(beats.append)
        m.lat_ms = 0
        m.start(60)
        m._fire()
        self.assertEqual((beats, lights, later), ([0], [0], []))  # together
        m.lat_ms = 180
        c.t = m.next_t
        m._fire()
        self.assertEqual((beats, lights, [ms for ms, _ in later]), ([0, 1], [0], [180]))
        later[0][1]()
        self.assertEqual(lights, [0, 1])
        c.t = m.next_t
        m._fire()
        m.stop()
        later[1][1]()  # a light still pending after stop() does nothing
        self.assertEqual(lights, [0, 1])
        self.assertFalse(m.timer.isActive())

    def test_play_false_never_loads_sound(self):
        m = S.Metronome(play=False)
        m.start(100)
        m.stop()
        self.assertIsNone(m.fx)


if __name__ == "__main__":
    unittest.main()
