import os
import random
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import trainer as T  # noqa: E402
from chat import ChatStore  # noqa: E402
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtGui import QGuiApplication  # noqa: E402

APP = None


def setUpModule():  # not at import: a live QGuiApplication changes PNG bytes in test_textures when discovery imports this first
    global APP
    APP = QGuiApplication.instance() or QGuiApplication([])


def mk(**kw):
    d = tempfile.mkdtemp()
    t = T.Trainer(ChatStore(Path(d) / "t.json"), rng=random.Random(3), clock=lambda: kw.get("now", [0])[0])
    return t, d


class Pure(unittest.TestCase):
    def test_note_at(self):
        self.assertEqual(T.note_at(6, 0), 40)
        self.assertEqual(T.note_at(1, 24), 88)  # E6
        self.assertEqual(T.note_at(3, 12), 67)

    def test_lesson_pct(self):
        pos = {f"1:{i}": {"hit": 4, "miss": 0} for i in range(15)}
        pos["2:0"], pos["2:1"] = {"hit": 2, "miss": 0}, {"hit": 3, "miss": 2}  # too few tries / too many misses
        boxes = {f"pmin:{k}": {"clean": 1} for k in range(1, 7)}
        boxes["pmin:7"] = {"clean": 0}
        self.assertEqual(T.lesson_pct({"pos": pos, "scales": {"box": boxes}}), {"neck": 10, "scales": 8})
        self.assertEqual(T.lesson_pct({"pos": {}}), {"neck": 0, "scales": 0})

    def test_last_lesson_persists(self):
        t, d = mk()
        t.setLesson("neck")
        self.assertEqual(T.Trainer(ChatStore(Path(d) / "t.json")).lesson, "neck")

    def test_positions(self):
        self.assertEqual(len(T.positions(12)), 78)
        self.assertEqual(len(T.positions(24)), 150)
        self.assertTrue(all(T.note_at(s, f) % 12 in T.NATURAL for s, f in T.positions(12, True)))
        self.assertLess(len(T.positions(12, True)), 78)

    def test_names(self):
        self.assertEqual(T.note_name(40), ("Mi", "E", 2))
        self.assertEqual(T.note_name(45), ("La", "A", 2))
        self.assertEqual(T.note_name(54), ("Fa#", "F#", 3))
        self.assertEqual(T.note_name(54, True), ("Solb", "Gb", 3))

    def test_judge_string(self):
        self.assertEqual(T.judge_string(3, 7, 55, 12), ("hit", 0))
        self.assertEqual(T.judge_string(3, 7, 67, 12), ("hit", 12))
        self.assertEqual(T.judge_string(3, 7, 67, 5), ("octave", None))  # G4 beyond the zone
        self.assertEqual(T.judge_string(3, 7, 43, 12), ("octave", None))  # G2 is not on string 3
        self.assertEqual(T.judge_string(3, 7, 57, 12), ("wrong", None))

    def test_judge_every_and_dot(self):
        self.assertEqual(T.judge_every(3, 7, 55, 12, set()), ("hit", 0))
        self.assertEqual(T.judge_every(3, 7, 55, 12, {0}), ("again", 0))
        self.assertEqual(T.judge_dot(5, 7, 52), "hit")
        self.assertEqual(T.judge_dot(5, 7, 53), "wrong")
        self.assertEqual(T.judge_dot(5, 7, 52 + 0), "hit")
        self.assertEqual(T.judge_dot(4, 2, T.note_at(5, 7)), "hit")  # same pitch on another string counts

    def test_pick_weighting_and_no_repeat(self):
        c = [(1, 1), (1, 2), (1, 3)]
        st = {"1:1": {"hit": 5, "miss": 5, "ms": 5000}, "1:2": {"hit": 10, "miss": 0, "ms": 1000}, "1:3": {"hit": 10, "miss": 0, "ms": 5000}}
        rng, n, last = random.Random(1), Counter(), None
        for _ in range(2000):
            n[T.pick(c, st, None, rng)] += 1  # independent draws: the no-repeat rule is tested below
        self.assertGreaterEqual(n[(1, 1)], 2 * n[(1, 2)] * 0.9)
        self.assertEqual(T.pick([(1, 1)], {}, (1, 1), rng), (1, 1))
        for _ in range(100):
            x = T.pick(c, st, last, rng)
            self.assertNotEqual(x, last)
            last = x


class Flow(unittest.TestCase):
    def setUp(self):
        self.now = [0]
        self.t, self.d = mk(now=self.now)

    def play(self, midi):
        self.now[0] += 400
        self.t.on_played(midi, 0.0)

    def test_spelling_random(self):
        c = Counter()
        for i in range(100):
            self.t.exercise, self.t.zone, self.t.notes = 1, 12, "all"
            self.t.running = True
            self.t.last = None
            self.t._next()
            q = self.t.q
            if q["pc"] not in T.NATURAL:
                c[q["flat"]] += 1
        self.assertGreaterEqual(min(c.values()), 0.3 * sum(c.values()))

    def test_exercise1_hit_wrong_and_enharmonic(self):
        self.t.choose(1)
        self.t.start()
        q = self.t.q
        s, pc = q["s"], q["pc"]
        right = next(T.note_at(s, f) for f in range(13) if T.note_at(s, f) % 12 == pc)
        self.now[0] += 50
        self.t.on_played(right)  # inside the ignore window (previous note still ringing)
        self.assertEqual(self.t.hits, 0)
        self.play((pc + 1) % 12 + 60)
        self.play((pc + 2) % 12 + 60)
        self.assertEqual((self.t.misses, self.t.hits), (1, 0))  # only the first wrong counts
        self.play(right)
        self.assertEqual((self.t.hits, self.t.streak), (0, 0))  # answered after a miss: no hit
        self.assertTrue(self.t.q["wait"])

    def test_exercise1_clean_hit_counts(self):
        self.t.choose(1)
        self.t.start()
        q = self.t.q
        self.play(next(T.note_at(q["s"], f) for f in range(13) if T.note_at(q["s"], f) % 12 == q["pc"]))
        self.assertEqual((self.t.hits, self.t.streak, self.t.best), (1, 1, 1))
        st = self.t.stats[T.key(*self.t.last)]
        self.assertEqual(st["hit"], 1)
        self.assertEqual(ChatStore(Path(self.d) / "t.json").load()["pos"], self.t.stats)

    def test_exercise2_all_strings(self):
        self.t.choose(2)
        self.t.zone, self.t.notes = 12, "nat"
        self.t.start()
        pc = self.t.q["pc"]
        for s in range(6, 0, -1):
            self.assertEqual(self.t.q["s"], s)
            for f in range(13):
                if T.note_at(s, f) % 12 == pc:
                    self.play(T.note_at(s, f))
        self.assertFalse(self.t.running)
        self.assertIn("Todas las", self.t.summary)
        self.assertEqual(self.t.hits, sum(len([f for f in range(13) if T.note_at(s, f) % 12 == pc]) for s in range(1, 7)))

    def test_string_selection(self):
        for s in (1, 2, 3, 4):  # keep strings 5 and 6
            self.t.toggleString(s)
        self.assertEqual(self.t.strings, [5, 6])
        self.assertTrue(all(s in (5, 6) for s, _ in self.t.cands()))
        self.t.toggleString(5)
        self.t.toggleString(6)  # last one stays
        self.assertEqual(self.t.strings, [6])
        self.t.toggleString(4)
        self.t.choose(2)
        self.t.start()
        pc = self.t.q["pc"]
        for s in (6, 4):  # walks only the selected strings, low to high
            self.assertEqual(self.t.q["s"], s)
            for f in range(13):
                if T.note_at(s, f) % 12 == pc:
                    self.play(T.note_at(s, f))
        self.assertFalse(self.t.running)
        self.assertTrue(all(s in (4, 6) for s, _ in self.t.done_found))
        t2 = T.Trainer(self.t.store)  # persisted
        self.assertEqual(t2.strings, [4, 6])

    def test_exercise3_and_practice(self):
        self.t.practice(5, 7)
        self.assertEqual((self.t.q["s"], self.t.q["f"], self.t.exercise), (5, 7, 3))
        self.play(T.note_at(4, 2))  # same pitch, other string
        self.assertEqual(self.t.hits, 1)

    def test_store_corrupt(self):
        p = Path(self.d) / "bad.json"
        p.write_text("{not json")
        t = T.Trainer(ChatStore(p))
        self.assertEqual(t.stats, {})
        self.assertTrue(p.with_name("bad.json.bad").exists())

    def test_malformed_json_goes_to_bad(self):
        p = Path(self.d) / "m.json"
        p.write_text('{"pos": {"x": {"hit": 1, "miss": 1}}, "meta": {}}')
        t = T.Trainer(ChatStore(p))
        self.assertEqual(t.stats, {})
        self.assertTrue(p.with_name("m.json.bad").exists())

    def test_exercise2_wrong_counts_once(self):
        self.t.choose(2)
        self.t.start()
        pc = self.t.q["pc"]
        self.play((pc + 1) % 12 + 60)
        self.play((pc + 2) % 12 + 60)
        self.assertEqual((self.t.misses, self.t.hits), (1, 0))
        self.play(next(T.note_at(6, f) for f in range(13) if T.note_at(6, f) % 12 == pc))
        self.assertEqual((self.t.misses, self.t.hits), (1, 0))  # the late hit is not a first-try hit and not a second miss
        self.assertEqual(sum(v["miss"] for v in self.t.stats.values()), 1)

    def test_weakest_text(self):
        self.t.stats["2:6"] = {"hit": 1, "miss": 3, "ms": 0, "last": ""}
        self.assertEqual(self.t.weakest()[0]["text"], "Fa en la 2ª, traste 6: 1 de 4")


if __name__ == "__main__":
    unittest.main()
