"""spec 014: the control at the end of each route stage: questions without help, and advice on a free take."""
import random
import unittest

from test_drills import lesson, run_todo, setUpModule, strum_of, tearDownModule  # noqa: F401
from test_path import app

import build
import checkpoint as cp
import path
import scales as sc

AM = [build.pcs_of(9, "m")] * 2 + [build.pcs_of(2, "m"), build.pcs_of(9, "m")]
PENTA = set(sc.pcs(9, "pmin"))
BEAT = 0.75


def name(pc): return cp.NAMES[pc]
def failed(found): return {f[0] for f in found if not f[1]}


# question, silence, the same question with another ending, up the neck: nothing to correct
GOOD = [(b + x, m + up) for b, up in ((0, 0), (4, 0), (8, 12), (12, 12)) for x, m in ((0, 57), (0.5, 60), (1, 57), (2, 64), (2.5, 57))]


class Solo(unittest.TestCase):
    def judge(self, notes): return cp.solo(notes, AM, PENTA, BEAT, name)

    def test_a_good_take_has_nothing_to_change(self):
        self.assertEqual(failed(self.judge(GOOD)), set())
        title, text, bad = cp.advice(self.judge(GOOD), "breath", {"breath"})
        self.assertEqual((title, bad), ("Muy bien, no te corrijo nada", set()))
        self.assertIn("Corregido: dejas aire", text)

    def test_each_fault_is_told(self):
        scale = [57, 60, 62, 64, 67, 69, 72, 74]
        stairs = [(i / 2, (scale + scale[-2:0:-1])[i % 14]) for i in range(60)]
        self.assertTrue({"breath", "stairs", "rhythm"} <= failed(self.judge(stairs)))
        self.assertIn("out", failed(self.judge([(x, m + (i % 3 == 0)) for i, (x, m) in enumerate(GOOD)])))
        self.assertIn("land", failed(self.judge([(x, m + 2 if x % 4 == 2.5 else m) for x, m in GOOD])))
        self.assertIn("range", failed(self.judge([(x, m if m < 69 else m - 12) for x, m in GOOD])))
        rng = random.Random(1)
        self.assertIn("idea", failed(self.judge([(x, 57 + rng.randrange(25)) for x, _ in GOOD])))
        self.assertEqual(self.judge(GOOD[:5]), [])

    def test_timing(self):
        def time(xs): return next(f for f in self.judge([(x, m) for x, (_, m) in zip(xs, GOOD)]) if f[0] == "time")
        xs, rng = [x for x, _ in GOOD], random.Random(2)
        self.assertTrue(time([x + rng.gauss(0, 0.03) for x in xs])[1])
        self.assertTrue(time([int(x) + (x % 1) * 4 / 3 for x in xs])[1])  # swing
        self.assertEqual(time([x + 0.09 for x in xs])[2], "No te retrases")
        self.assertEqual(time([x - 0.09 for x in xs])[2], "No corras")
        self.assertEqual(time([x + rng.uniform(-0.5, 0.5) for x in xs])[2], "Agárrate al pulso")

    def test_the_first_tip_is_the_one_of_the_stage(self):
        found = [("breath", False, "Deja más silencios", "a"), ("range", False, "Muévete", "b"), ("time", False, "No corras", "c")]
        title, text, bad = cp.advice(found, "range", ())
        self.assertEqual((title, text, bad), ("Muévete", "b\nTambién: deja más silencios. a", {"breath", "range", "time"}))


class Comp(unittest.TestCase):
    HITS = [b * 4 + x for b in range(8) for x in (0, 1, 2.5, 3)]

    def judge(self, chs, hits=HITS, **kw): return cp.comp([(x, chs[int(x // 4) % len(chs)]) for x in hits], hits, BEAT, **kw)

    def test_faults_and_their_absence(self):
        re, sus, sol, dom = (2, ""), (2, "sus4"), (7, ""), (0, "")
        self.assertEqual(failed(self.judge([re, sus, re, sol], first="twist")), set())
        self.assertEqual(failed(self.judge([re, sol], first="twist")), {"twist"})
        self.assertEqual(failed(self.judge([sol])), {"chords"})
        self.assertEqual(failed(self.judge([re, dom, re, sol], key=7)), set())
        self.assertEqual(failed(self.judge([sol, (3, "")], key=7)), {"key", "end"})
        self.assertEqual(failed(self.judge([(2, "m7"), (7, "7")], first="colour")), set())
        self.assertEqual(failed(self.judge([re, sol], first="colour")), {"colour"})
        self.assertEqual(failed(self.judge([re, sol], [i / 2 for i in range(64)])), {"flat"})
        self.assertEqual(failed(self.judge([re, sol], [i * 4 for i in range(12)])), {"flat"})
        self.assertEqual(failed(self.judge([re, None])), {"clear", "chords"})
        self.assertEqual(self.judge([None]), [])

    def test_chords_are_recognised(self):
        for root, q in ((2, ""), (2, "sus4"), (9, "m"), (9, "m7"), (7, "7"), (0, "maj7")):
            c = cp.chords.shape_of(root, q) if q[:3] not in ("sus", "maj") else next(filter(None, (build.shape(root, q, s) for s in build.SHAPES)))
            self.assertEqual(cp.guess(strum_of(c.midis), cp.BASIC, {root}), (root, q))


class Control(unittest.TestCase):
    def test_every_question_can_be_answered(self):
        for i, (_, group) in enumerate(path.STAGES):
            self.assertGreaterEqual(len(cp.steps(i)), 3)
            for s in cp.steps(i):
                d, clock = lesson(cp.Check, exercise=1, stage=i)
                for _ in range(40):
                    q = cp.ASK[s.id](s, d.rng)
                    self.assertTrue(q["title"] and q["answer"], s.id)
                    d.running, d.wait, d.q, d.i, d.bad = True, False, {"t": clock.t, "missed": False, "key": s.id, **q}, 0, 0
                    clock.t += 1
                    if "want" in q:
                        for w in q["want"]:
                            self.assertFalse(d.wait)
                            d.heard(min(w), clock.t)
                    else:
                        shape = q["shape"]
                        self.assertTrue({m % 12 for m in shape.midis} <= set(build.pcs_of(*q["chord"])), (s.id, q["title"]))
                        d.strummed(strum_of(shape.midis), clock.t)
                    self.assertTrue(d.wait and d.fb["kind"] == "ok", (s.id, q["title"], d.fb))
        self.assertEqual(set(cp.ASK), {s.id for i in range(6) for s in cp.steps(i)})

    def test_two_tries_and_then_the_answer(self):
        d, clock = lesson(cp.Check, exercise=1, stage=0)
        d.start()
        d.todo, d.q = [], {"t": 0, "missed": False, "key": "open", **cp._chord("Toca Re", 2, "", cp.chords.shape_of(2, ""))}
        bad = strum_of(cp.chords.shape_of(4, "m").midis)
        d.on_chord(bad, 0)
        self.assertEqual((d.wait, d.marks(), d.fb["kind"]), (False, [], "info"))
        d.on_chord(bad, 0)
        self.assertEqual((d.wait, d.fb["text"], d.n, d.hits, d.failed), (True, "Re se toca así", 1, 0, ["open"]))
        self.assertEqual({m["label"] for m in d.marks()}, {"Re", "Fa#", "La"})

    def test_the_take_is_played_judged_and_compared(self):
        d, clock = lesson(cp.Check, exercise=2, stage=0)
        for fault in (True, False):
            d.start()
            self.assertEqual(d.player.sounding, True)
            for x, m in [(i / 2, 57 + i % 2 * 3) for i in range(40)] if fault else GOOD:
                clock.t = d.t0 + x * d.beat_s + 0.1  # 0.1 = the calibrated delay
                d.on_played(m)
            clock.t = d.t0 + 48 * d.beat_s + 1
            d._tick()
            self.assertFalse(d.running)
            if fault:
                self.assertEqual(d.card()["title"], "Deja más silencios")
                self.assertIn("deja más silencios", cp.Check.card(d)["title"].lower())
                d.stop()
        self.assertIn("Corregido: dejas aire entre frases", d.body())
        self.assertEqual(d.stat["m:0"]["hit"], 2)

    def test_a_silent_take_does_not_count(self):
        for stage in range(6):
            d, clock = lesson(cp.Check, exercise=2, stage=stage)
            d.start()
            clock.t = d.t0 + 99
            d._tick()
            self.assertEqual((d.card()["title"], d.stat), ("No te he oído lo suficiente", {}))

    def test_the_route_goes_through_the_three_parts(self):
        tv, r = app()
        for s in path.STAGES[0][1][:-1]:
            path.mark(s, tv.t.data, True)
        self.assertEqual(r.next["id"], "check1")
        d = tv.drills["check"]
        r.open("check1")
        self.assertTrue(d.reading and r.now["reading"])
        self.assertNotEqual(tv.t.lesson, "check")
        r.open("check1")  # Practicar
        self.assertEqual(d.exercise, 2)
        d.start()
        d.failed, d.n, d.hits = ["open"], 8, 5
        d.finish()
        self.assertEqual((r.leaving, d.actions()[0]["id"], r.now["free"]), ("", "review", True))
        d.start()
        d.n = d.hits = 8
        d.finish()
        self.assertEqual((r.leaving, r.now["to"]), ("go", "¡Conseguido! Ahora, toca algo tuyo"))
        r._tick()
        self.assertEqual((d.exercise, r.now["id"], r.leaving), (3, "check1", ""))
        d.record("m:0", True)
        d.ended = True
        d.changed.emit()
        self.assertEqual((r.leaving, r.now["done"], r.now["to"]), ("", True, ""))  # the advice stays on screen
        r.goOn()
        self.assertEqual(r.now["id"], path.STAGES[1][1][0].id)
        d.failed = ["open"]
        d.act("review")
        self.assertEqual(r.now["id"], "open")


if __name__ == "__main__":
    unittest.main()
