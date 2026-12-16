"""spec 013: every step of the route opens an exercise that can really complete it."""
import random
import tempfile
import unittest
from pathlib import Path

from test_drills import setUpModule, tearDownModule  # noqa: F401

import audio
import bridge
import chat
import path
import scales
import synth
import trainer


def app(store=None):
    t = trainer.Trainer(store or chat.ChatStore(Path(tempfile.mktemp())))
    tv = bridge.TrainerView(audio.Listener(check=False), t)
    tv.scales = scales.Scales(t, scales.Metronome(play=False), device=lambda: "x")
    tv.scales.save_latency(0)
    return tv, bridge.wire_lessons(tv, synth.Player(play=False))[2]


class Route(unittest.TestCase):
    def test_each_step_practises_what_it_counts(self):
        self.assertEqual(len(path.BY_ID), len(path.STEPS))
        for s in path.STEPS:
            self.assertTrue(0 < s.need <= len(s.keys), s.id)
            tv, r = app()
            r.open(s.id)
            m = tv.t if s.lesson == "neck" else tv.scales if s.lesson == "scales" else tv.drills[s.lesson]
            self.assertEqual((tv.lesson, m.exercise), (s.lesson, s.ex), s.id)
            if s.lesson == "neck":
                self.assertEqual({trainer.key(*p) for p in m.cands()}, set(s.keys))
            elif s.lesson == "scales":
                self.assertIn(f"{m.scale}:{m.box}", s.keys)
                self.assertTrue(s.best in (0, m.bpm))
            else:
                for name, i in s.opts.items():
                    self.assertEqual(m.meta[name], i, (s.id, name))
                m.start()
                if m.q and "key" in m.q:
                    seen = {m.question()["key"] for _ in range(150)}
                    self.assertTrue(seen <= set(s.keys) and len(seen) >= s.need, (s.id, seen))
                elif s.id == "swap":
                    self.assertIn(">".join(sorted(c.key for c in m.pair)), s.keys)
                m.stop()
            if s.read is not None:
                r.read(s.id)
                self.assertTrue(m.reading and all(m.meta[k] == v for k, v in s.read.items()), s.id)

    def test_progress_comes_from_the_stats(self):
        tv, r = app()
        first = path.STEPS[0]
        self.assertEqual(r.next["id"], first.id)
        for k in first.keys[:first.need - 1]:
            tv.t.stats[k] = {"hit": 3, "miss": 0, "ms": 0, "last": ""}
        self.assertFalse(path.done(first, tv.t.data))
        tv.t.stats[first.keys[-1]] = {"hit": 4, "miss": 1, "ms": 0, "last": ""}
        self.assertTrue(path.done(first, tv.t.data))
        d = tv.t.data
        d["tech"]["stat"]["r:1"] = {"hit": 1, "miss": 0, "best": 55}
        self.assertEqual(path.count(path.BY_ID["eighths"], d), 0)
        d["tech"]["stat"]["r:1"]["best"] = 60
        self.assertEqual(path.count(path.BY_ID["eighths"], d), 1)
        d["scales"]["box"]["pmin:2"] = {"runs": 1, "clean": 1, "bpm": 0}
        self.assertEqual((path.count(path.BY_ID["penta5"], d), path.count(path.BY_ID["penta-click"], d)), (1, 0))

    def test_known_steps_are_kept_and_can_be_taken_back(self):
        store = chat.ChatStore(Path(tempfile.mktemp()))
        _, r = app(store)
        r.mark("neck65", True)
        _, r = app(store)
        self.assertEqual(r.next["id"], "open")
        r.mark("neck65", False)
        self.assertEqual(r.next["id"], "neck65")
        self.assertFalse(path.valid({"known": [1]}) or path.valid([]))

    def test_the_bar_follows_the_open_step(self):
        tv, r = app()
        r.open("int1")
        self.assertEqual(r.now["count"], "0 de 4 intervalos")
        tv.back()
        self.assertEqual(r.now, {})
        r.open("int1")
        tv.routine.start()  # the daily session takes over
        self.assertEqual(r.now, {})

    def test_reaching_the_goal_ends_the_run_and_opens_the_next_step(self):
        tv, r = app()
        s = path.STEPS[0]
        for k in s.keys:
            tv.t.stats[k] = {"hit": 2, "miss": 9, "ms": 0, "last": "", "r": "011"}  # old misses don't hold it back
        r.open(s.id)
        tv.t.start()
        for _ in range(60):
            if r.leaving:
                break
            tv.t.q["t0"] -= 1000
            tv.t.on_played(tv.t.q["midi"])
            tv.t._next()
        self.assertEqual((r.leaving, tv.t.running, r.now["to"]), ("end", True, ""))
        r._tick()
        self.assertEqual((r.leaving, tv.t.running, r.now["to"]), ("go", False, f"¡Paso conseguido! Pasamos a: {path.STEPS[1].title}"))
        r._tick()
        self.assertEqual((r.now["id"], r.leaving, r.timer.isActive()), (path.STEPS[1].id, "", False))
        r.open(s.id)  # reviewing a finished step never throws you out
        tv.t.start()
        self.assertEqual(r.leaving, "")

    def test_a_step_asks_until_it_is_learnt(self):
        tv, r = app()
        r.open("open")
        d = tv.drills["chords"]
        d.rng = random.Random(1)
        d.start()
        seen = []
        while not r.leaving and len(seen) < 80:
            seen.append(d.q["key"])
            d.right("")
            if not r.leaving:
                d.ask()
            self.assertTrue(d.running)
        self.assertEqual(r.leaving, "end")
        self.assertEqual(len(set(seen[:12])), 8)  # all eight soon, not the same few
        self.assertLess(len(seen), 36)
        r.open("open")  # review: a normal run of ten
        d.start()
        for _ in range(d.LEN):
            d.right("")
            d.ask()
        self.assertFalse(d.running)
        self.assertEqual((r.leaving, r._target().id), ("go", "neck65"))  # and on to what is still to learn
        r.stay()
        d.changed.emit()
        self.assertEqual(r.leaving, "")
        tv2, r2 = app()
        r2.open("open")
        tv2.drills["chords"].pick_opt("set", 1)  # something else than the step: normal runs too
        self.assertFalse(r2._more())

    def test_a_step_that_resists_is_left_for_another_day(self):
        tv, r = app()
        r.open("open")
        d = tv.drills["chords"]
        d.start()
        for _ in range(r.MAX):
            self.assertTrue(d.running)
            d.wrong("")
            d.n += 1
            d.ask()
        self.assertFalse(d.running)
        self.assertEqual((r.leaving, r.now["to"]), ("go", "Por hoy basta, este paso volverá a salir. Pasamos a: Pentatónica menor, caja 1"))
        r._tick()
        self.assertEqual((r.now["id"], r.leaving), ("penta1", ""))

    def test_steps_in_parts_set_up_the_next_part(self):
        tv, r = app()
        r.open("penta5")
        self.assertEqual(tv.scales.box, 1)
        tv.t.data["scales"]["box"]["pmin:1"] = {"runs": 1, "clean": 1, "bpm": 0}
        tv.scales.changed.emit()
        self.assertEqual((r.leaving, r.now["to"]), ("go", "¡Conseguido! Ahora, otra caja"))
        r._tick()
        self.assertEqual((tv.scales.box, r.now["id"], r.leaving), (2, "penta5", ""))
        r.open("swap")
        d = tv.drills["chords"]
        a = [c.key for c in d.pair]
        d.stat[">".join(sorted(a))] = {"hit": 1, "miss": 0, "ms": 0, "last": "", "best": 31}
        d.changed.emit()
        r._tick()
        self.assertNotEqual(sorted(c.key for c in d.pair), sorted(a))

    def test_the_move_can_be_stopped(self):
        for stop in (lambda tv, r: r.stay(), lambda tv, r: tv.t.start(), lambda tv, r: tv.back()):
            tv, r = app()
            r.open("neck65")
            for k in path.STEPS[0].keys:
                tv.t.stats[k] = {"hit": 3, "miss": 0, "ms": 0, "last": ""}
            tv.t.changed.emit()
            r._tick()
            self.assertTrue(r.timer.isActive())
            stop(tv, r)
            self.assertEqual((r.leaving, r.timer.isActive()), ("", False))


if __name__ == "__main__":
    unittest.main()
