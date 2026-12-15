"""Spec 009: chord changes and theory. Every shape, rule, spelling and run flow, with synthetic strums."""
import unittest

from test_drills import lesson, run_todo, setUpModule, strum_of, tearDownModule  # noqa: F401

import build
import theory
import trainer


class Changes(unittest.TestCase):
    def test_every_shape_holds_its_chord(self):
        for s, group in build.SHAPES.items():
            for q in group:
                for root in range(12):
                    c = build.shape(root, q, s)
                    if c:
                        full = set(build.pcs_of(root, q))
                        self.assertTrue(full - {(root + 7) % 12} <= c.pcs <= full, (s, q, c.diagram))
                        self.assertEqual(c.midis[0] % 12, root)

    def test_a_change_is_one_new_note_and_can_be_played(self):
        for cid, (a, b, *_) in build.CHANGES.items():
            self.assertEqual(len(set(build.pcs_of(0, b)) - set(build.pcs_of(0, a))), 1, cid)
            for root in range(12):
                self.assertTrue(build.pairs(cid, root), (cid, root))

    def test_spelling(self):
        for root, deg, want in ((0, "♯9", "Re#"), (0, "♭3", "Mib"), (0, "♯5", "Sol#"), (0, "♭5", "Solb"), (4, "3", "Sol#"), (11, "♭♭7", "Lab"), (9, "9", "Si")):
            self.assertEqual(build.spell(root, deg), want)

    def test_strums(self):
        right = wrong = n = 0
        for cid, (a, b, *_) in build.CHANGES.items():
            for root, s in build.pairs(cid)[::3]:
                n += 1
                ca, cb = build.both(cid, root, s)
                right += build.judge(strum_of(cb.midis), root, b)[0]
                wrong += build.judge(strum_of(ca.midis), root, b)[0]
        print(f"changed chord accepted {right}/{n}, starting chord accepted {wrong}/{n}")
        self.assertGreaterEqual(right, 0.95 * n)
        self.assertLessEqual(wrong, 0.05 * n)


class BuildRun(unittest.TestCase):
    def test_strum_the_change(self):
        d, clock = lesson(build.Build)
        d.start()
        q = d.q
        clock.t += 1
        d.on_chord(strum_of(q["a"].midis), 0)
        self.assertIn("de partida", d.fb["text"])
        d.on_chord(strum_of(q["b"].midis), 0)
        self.assertTrue(d.wait and d.n == 1 and d.hits == 0)
        self.assertEqual({(m["s"], m["f"]) for m in d.marks()}, set(q["b"].notes))

    def test_new_note_and_build(self):
        for st in range(len(build.SETS)):
            d, clock = lesson(build.Build, exercise=1, set=st)
            d.start()
            clock.t += 1
            q = d.q
            d.on_played(48 + q["root"])
            self.assertIn("ya estaba", d.fb["text"])
            d.on_played(48 + (q["root"] + build.semis(build.new_degree(q["cid"]))) % 12)
            self.assertTrue(d.wait)
            d, clock = lesson(build.Build, exercise=2, set=st)
            d.start()
            clock.t += 1
            for pc in build.pcs_of(d.q["root"], d.q["to"]):
                d.on_played(48 + pc)
            self.assertEqual((d.wait, d.hits), (True, 1))

    def test_hint_shows_the_answer_and_counts_as_a_miss(self):
        d, _ = lesson(build.Build)
        d.start()
        self.assertEqual(d.body(), "")
        d.act("hint")
        self.assertTrue(d.body() and d.q["missed"])
        self.assertEqual(sum(c["on"] for c in d.chips()), 1)

    def test_naming(self):
        for st in range(len(build.SETS)):
            d, _ = lesson(build.Build, exercise=3, set=st)
            d.start()
            for i, o in enumerate(d.q["opts"]):
                if o != d.q["to"]:
                    d.answer(i)
                    self.assertEqual(d.fb["kind"], "wrong")
            d.answer(d.q["opts"].index(d.q["to"]))
            self.assertTrue(d.wait)

    def test_explanations(self):
        for cls, opt, n in ((build.Build, "change", len(build.CHANGES)), (theory.Theory, "topic", len(theory.TOPICS))):
            for i in range(n):
                for root in range(12):
                    d, _ = lesson(cls, exercise=4, root=root, **{opt: i})
                    d.start()
                    self.assertFalse(d.running)
                    self.assertTrue(d.card()["title"] and d.body() and d.chips() and d.marks())
                    self.assertTrue(all(0 <= m["f"] <= 24 for m in d.marks()))
            d.act("again")
            self.assertTrue(d.player.sounding)


class TheoryRun(unittest.TestCase):
    def test_where_lands_on_the_interval(self):
        for n in range(1, 13):
            for s in (6, 5, 4, 3):
                p = theory.partner(s, 5, n)
                self.assertEqual(trainer.note_at(*p), trainer.note_at(s, 5) + n)
        self.assertIn("2 trastes más arriba", theory.where(7))
        self.assertIn("1 traste más abajo", theory.where(4))

    def test_keys(self):
        self.assertEqual(theory.key_notes(5, "maj"), ["Fa", "Sol", "La", "Sib", "Do", "Re", "Mi"])
        self.assertEqual(theory.key_chords(7, "maj"), ["Sol", "Lam", "Sim", "Do", "Re", "Mim", "Fa# dim"])
        self.assertEqual(theory.key_chords(9, "min"), ["Lam", "Si dim", "Do", "Rem", "Mim", "Fa", "Sol"])
        for m in theory.MODE:
            for r in range(12):
                self.assertEqual(len({n.rstrip("#b") for n in theory.key_notes(r, m)}), 7)

    def test_exercises_can_be_answered(self):
        for ex in range(4):
            for o in range(3 if ex < 2 else 4):
                d, clock = lesson(theory.Theory, exercise=ex, ints=o, keys=o)
                d.start()
                for _ in range(10):
                    run_todo(d)
                    clock.t += 5
                    q = d.q
                    if ex == 0:
                        d.on_played(48 + (q["root"] + q["n"]) % 12)
                    elif ex == 2:
                        for i in theory.sc.SCALES[q["mode"]][0]:
                            d.on_played(48 + q["root"] + i)
                    else:
                        self.assertEqual(len(set(d.choices())), 4)
                        d.answer(q["opts"].index(q["n"] if ex == 1 else q["right"]))
                    self.assertTrue(d.wait)
                run_todo(d)
                self.assertEqual((d.running, d.hits), (False, 10), (ex, o))


if __name__ == "__main__":
    unittest.main()
