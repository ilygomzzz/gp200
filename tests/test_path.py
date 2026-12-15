"""spec 013: every step of the route opens an exercise that can really complete it."""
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


if __name__ == "__main__":
    unittest.main()
