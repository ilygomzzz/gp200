"""Spec 008: judges and run flow of Acordes, Oído, Técnicas, Componer and the daily session, with a fake clock and no audio device."""
import math
import os
import random
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from PyQt6.QtGui import QGuiApplication  # noqa: E402

import audio  # noqa: E402
import chat  # noqa: E402
import chords  # noqa: E402
import compose  # noqa: E402
import drills  # noqa: E402
import ear  # noqa: E402
import numpy as np  # noqa: E402
import routine  # noqa: E402
import scales  # noqa: E402
import synth  # noqa: E402
import technique  # noqa: E402
import trainer  # noqa: E402



def setUpModule():
    global app  # released at the end: a live app changes the DPI metadata test_textures compares
    app = QGuiApplication.instance() or QGuiApplication([])


def tearDownModule():
    global app
    del app


class Clock:
    t = 100.0

    def __call__(self):
        return self.t


def lesson(cls, calibrated=True, **meta):
    clock = Clock()
    tr_ = trainer.Trainer(chat.ChatStore(Path(tempfile.mktemp())), rng=random.Random(3))
    sc = scales.Scales(tr_, scales.Metronome(play=False, clock=clock), device=lambda: "dev", clock=clock)
    if calibrated:
        sc._set(lat_ms=100, lat_dev="dev")
    d = cls(tr_, sc, synth.Player(play=False, clock=clock), clock=clock)
    d.meta.update(meta)
    d.later = lambda ms, fn: d.todo.append(fn)
    d.todo = []
    return d, clock


def run_todo(d):
    todo, d.todo = d.todo, []
    for fn in todo:
        if d.running:
            fn()


def strum_of(midis):
    return audio.strengths(synth.render(synth.strum(midis), 1.0)[4000:])


class Shapes(unittest.TestCase):
    def test_every_shape_holds_exactly_its_chord(self):
        self.assertEqual(sum(len(g) for g in chords.BY_SET), len(chords.ALL))  # keys are unique
        for c in chords.ALL.values():
            full = {(c.root + i) % 12 for i in chords.QUAL[c.qual][0]}
            fifth = {(c.root + 7) % 12} if c.qual in ("7", "m7") else set()
            self.assertTrue(full - fifth <= c.pcs <= full, c.key)
            fr = [f for f in c.frets if f]
            self.assertLessEqual(max(fr) - min(fr), 4, c.key)
            self.assertLessEqual(max(fr), 15, c.key)
        self.assertTrue(all(k in chords.ALL for p in chords.PROGS for k in p))

    def test_right_shapes_are_accepted(self):
        usable = [c for g in chords.BY_SET for c in g]
        good = [chords.verdict(strum_of(c.midis), c.pcs)[0] for c in usable]
        self.assertGreaterEqual(sum(good) / len(good), 0.95)

    def test_notes_are_spelled_inside_their_chord_or_key(self):
        def names(key):
            return [chords.ALL[key].note(p % 12) for p in chords.ALL[key].midis]
        self.assertEqual(names("E")[3], "Sol#")
        self.assertEqual(chords.movable(8, "m", "6").name, "Sol#m")
        for root, want in ((9, "La Si Do# Re Mi Fa# Sol#"), (4, "Mi Fa# Sol# La Si Do# Re#"), (3, "Mib Fa Sol Lab Sib Do Re"), (6, "Fa# Sol# La# Si Do# Re# Mi#")):
            self.assertEqual([drills.note_in(root, root + i) for i in (0, 2, 4, 5, 7, 9, 11)], want.split())
        self.assertEqual([drills.note_in(0, i, True) for i in (3, 8, 10)], ["Mib", "Lab", "Sib"])

    def test_a_dead_string_is_named(self):
        ok, why = chords.verdict(strum_of([48, 55, 60]), {0, 4, 7})
        self.assertFalse(ok)
        self.assertIn("Mi", why)


class ChordsRun(unittest.TestCase):
    def test_strum_run_counts_first_tries(self):
        d, clock = lesson(chords.Chords)
        d.start()
        for k in range(d.LEN):
            clock.t += 2
            if k == 0:
                d.on_chord(strum_of([m + 1 for m in d.q["chord"].midis]), 0.25)
                self.assertEqual((d.fb["kind"], d.q["missed"]), ("info", False))  # one bad strum is not a failed chord
            d.on_chord(strum_of(d.q["chord"].midis), 0.25)
            self.assertTrue(d.wait)
            run_todo(d)
        self.assertFalse(d.running)
        self.assertEqual(d.summary, ["10 de 10 a la primera"])

    def test_a_chord_that_does_not_come_out_is_left_for_later(self):
        d, clock = lesson(chords.Chords)
        d.start()
        key, bad = d.q["key"], strum_of([m + 1 for m in d.q["chord"].midis])
        for _ in range(d.TRIES):
            clock.t += 2
            d.on_chord(bad, 0.25)
        self.assertEqual((d.n, d.hits, d.wait, d.stat[key]["miss"]), (1, 0, True, 1))
        run_todo(d)
        self.assertNotEqual(d.q["key"], key)

    def test_note_by_note_and_ringing_string(self):
        d, clock = lesson(chords.Chords, exercise=1)
        d.start()
        clock.t += 1
        m = d.q["chord"].midis
        d.on_played(m[0])
        d.on_played(m[0])  # ringing: ignored
        self.assertEqual((d.i, d.q["missed"]), (1, False))
        d.on_played(m[1] + 1)
        self.assertTrue(d.q["missed"])
        for x in m[1:]:
            d.on_played(x)
        self.assertTrue(d.wait)

    def test_minute_changes_alternate_and_keep_the_record(self):
        d, clock = lesson(chords.Chords, exercise=2)
        d.start()
        a, b = d.pair
        for c in (a, b, a):
            clock.t += 1
            d.on_chord(strum_of(c.midis), 0.25)
        self.assertEqual(d.hits, 3)
        clock.t += 60
        d._tick()
        self.assertFalse(d.running)
        self.assertEqual(d.stat[">".join(sorted((a.key, b.key)))]["best"], 3)

    def test_progression_is_judged_per_bar(self):
        d, clock = lesson(chords.Chords, exercise=3, bpm=60)
        d.start()
        p = d.prog()
        clock.t = d.t0 + 4 + 0.1 + 0.25 + 0.02  # bar 0, 20 ms late, heard through 100 ms of delay
        d.on_chord(strum_of(p[0].midis), 0.25)
        self.assertEqual(d.bars[0], (True, 20))
        clock.t += 4
        d.on_chord(strum_of(p[0].midis), 0.25)  # still the first chord on bar 1
        self.assertFalse(d.bars[1][0])
        for i in range(5, 12):
            d.beat(i)
        run_todo(d)
        self.assertEqual((d.n, d.hits), (2, 1))


class Calibration(unittest.TestCase):
    def test_click_exercises_calibrate_once_then_start(self):
        d, clock = lesson(technique.Technique, calibrated=False, exercise=2)
        d.start()
        self.assertTrue(d.calibrating)
        for n in range(8):
            clock.t = d.t0 + n + 0.15
            d.on_struck()
        d._calibrated()
        self.assertEqual((d.scales.lat_ms, d.calibrating, d.running), (150, False, True))

    def test_silent_calibration_says_so(self):
        d, _ = lesson(technique.Technique, calibrated=False, exercise=2)
        d.start()
        d._calibrated()
        self.assertFalse(d.running)
        self.assertIn("Repite", d.note)


class EarRun(unittest.TestCase):
    def test_every_exercise_can_be_answered(self):
        for ex in range(4):
            d, clock = lesson(ear.Ear, exercise=ex)
            d.start()
            for _ in range(d.LEN):
                clock.t += 5
                if ex == 3:
                    d.answer([q for q, _ in ear.QUALS].index(d.q["qual"]))
                else:
                    for m in d.q["midis"]:
                        d.on_played(m)
                self.assertTrue(d.wait, ex)
                run_todo(d)
            self.assertEqual(d.summary, ["10 de 10 a la primera"], ex)

    def test_guitar_is_ignored_while_the_app_sounds(self):
        d, clock = lesson(ear.Ear)
        d.start()
        clock.t += 1
        d.sound()
        d.on_played(d.q["midis"][0])
        self.assertFalse(d.wait)

    def test_wrong_note_is_played_next_to_the_right_one(self):
        d, clock = lesson(ear.Ear)
        d.start()
        clock.t += 5
        d.sound()
        one = len(d.player.last)
        clock.t += 5
        d.on_played(d.q["midis"][0] + 1)
        self.assertTrue(d.q["missed"] and d.player.sounding)
        self.assertEqual(len(d.player.last), one)  # wrong + right instead of Do + right

    def test_answers_are_marked_under_one_hand_and_hint_narrows(self):
        for ex, opts in ((0, 4), (1, 3), (2, 4)):
            for o in range(opts):
                d, clock = lesson(ear.Ear, exercise=ex, nset=o, iset=o, plen=o)
                d.start()
                for _ in range(8):
                    q = d.question()
                    d.q.update(q)
                    at = {trainer.note_at(m["s"], m["f"]): m["f"] for m in d.marks()}
                    self.assertTrue(set(q["midis"]) <= set(at), (ex, o))
                    self.assertLessEqual(max(at.values()) - min(at.values()), 6, (ex, o, at))
                d.act("hint")
                self.assertTrue(d.q["missed"])
                self.assertIn(d.q["midis"][1 if ex == 1 else 0], d.q["show"])
                self.assertEqual(len(d.q["show"]), 1 if ex == 2 else 2)

    def test_broken_phrase_starts_again(self):
        d, clock = lesson(ear.Ear, exercise=2)
        d.start()
        clock.t += 1
        d.on_played(d.q["midis"][0])
        d.on_played(90)
        self.assertEqual((d.i, d.q["missed"]), (0, True))


class TechniqueRun(unittest.TestCase):
    HOP = audio.HOP / audio.SR

    def bend(self, d, top, secs=0.6):
        base, t = audio.midi_hz(trainer.note_at(*d.q["pos"])), 0.0
        for k in range(int(secs / self.HOP)):
            t = k * self.HOP
            d.on_frame(base * 2 ** (min(top, top * t / 0.15) / 1200), 0.95, 0.1, t)
        for k in range(20):
            d.on_frame(0.0, 0.0, 0.0, t + k * self.HOP)

    def test_bends_are_playable(self):
        for n, strings in ((0, {1, 2, 3}), (3, {3})):
            d, _ = lesson(technique.Technique, bend=n)
            qs = [d.question() for _ in range(200)]
            self.assertEqual({q["pos"][0] for q in qs}, strings)
            self.assertTrue(all(q["up"] < 3 for q in qs) if n == 0 else all(q["up"] == 3 for q in qs))
            self.assertTrue(all(q["up"] == 1 or q["pos"][0] > 1 or q["pos"][1] == 12 for q in qs))

    def test_bend_lands_or_says_how_far(self):
        d, _ = lesson(technique.Technique, bend=2)
        d.start()
        self.bend(d, 160)
        self.assertEqual(d.fb["text"], "Te quedaste 40 cents corto")
        self.bend(d, 205)
        self.assertEqual(d.fb["kind"], "ok")

    def test_vibrato_measures(self):
        wave = [(k * self.HOP, 25 * math.sin(2 * math.pi * 5 * k * self.HOP)) for k in range(95)]
        v = technique.vibrato(wave)
        self.assertAlmostEqual(v["hz"], 5, delta=0.3)
        self.assertAlmostEqual(v["width"], 50, delta=6)
        self.assertGreater(v["even"], 80)
        self.assertEqual(technique.vibrato([(t, 0.0) for t, _ in wave])["hz"], 0.0)

    def test_match_pairs_once(self):
        got, extra = technique.match([0, 1, 2], [0.02, 0.9, 0.95, 5], 1)
        self.assertEqual(([round(got[k], 2) for k in sorted(got)], extra), ([0.02, -0.05], 2))

    def test_rhythm_perfect_and_missed(self):
        for fig in range(len(technique.FIGURES)):
            d, clock = lesson(technique.Technique, exercise=2, fig=fig, bpm=60)
            d.start()
            for t in d.grid():
                clock.t = t + 0.1
                d.on_struck()
            d._rhythm()
            want = 4 * len(technique.FIGURES[fig][1])
            self.assertEqual(d.summary[0], f"{want} de {want} a tiempo")
            self.assertEqual(d.stat[f"r:{fig}"]["best"], 60)

    def test_ladder_goes_up_when_clean_and_down_when_not(self):
        d, clock = lesson(technique.Technique, exercise=3, bpm=80)
        d.start()
        for t, pos in zip(d.grid(), technique.LADDER):
            clock.t = t + 0.1
            d.on_played(trainer.note_at(*pos))
        d._pass()
        self.assertEqual((d.level, d.stat["s"]["best"]), (85, 80))
        d._pass()  # nothing played
        self.assertEqual(d.level, 80)


class ComposeRun(unittest.TestCase):
    def test_degree_chord_in_any_voicing(self):
        d, clock = lesson(compose.Compose)
        d.start()
        clock.t += 1
        c = d.q["chord"]
        low = 48 + c.root
        d.on_chord(strum_of([low + i for i in chords.QUAL[c.qual][0]]), 0.25)
        self.assertTrue(d.wait)

    def test_first_note_of_each_chord_must_be_its_third(self):
        d, clock = lesson(compose.Compose, exercise=2, key=0, prog=0, bpm=60)  # Do: I V vi IV
        d.start()
        for bar, (midi, ok) in enumerate(((64, 1), (71, 1), (60, 1), (65, 0))):
            clock.t = d.t0 + 4 * bar + 0.1 + 0.05
            d.on_played(midi)
            d.on_played(61)  # later notes don't count
        self.assertEqual((d.hits, d.n), (3, 4))
        clock.t = d.t0 + 4 * 16 + 1
        d._tick()
        self.assertFalse(d.running)
        self.assertEqual(d.summary, ["3 terceras en 16 cambios"])

    def test_improvising_counts_scale_and_chord_notes(self):
        d, clock = lesson(compose.Compose, exercise=1, key=0, prog=0, bpm=60)
        d.start()
        clock.t = d.t0 + 1
        for m in (60, 62, 61):  # chord, scale, outside
            d.on_played(m)
        self.assertEqual((d.in_chord, d.in_scale, d.total), (1, 2, 3))

    def test_backing_length_and_own_progression(self):
        a = compose.backing([(0, ""), (9, "m")], 0.5, 2)
        self.assertEqual(len(a), 2 * 2 * 2 * synth.SR)
        self.assertLessEqual(np.abs(a).max(), 0.81)
        d, _ = lesson(compose.Compose, exercise=1, prog=len(compose.PROGS) - 1)
        for i in (0, 3, 4):
            d.answer(i)
        self.assertEqual(d.degrees(), ["I", "IV", "V"])
        d.answer(6)
        self.assertEqual(d.degrees(), ["I"])


class Store(unittest.TestCase):
    def test_round_trip_and_bad_shapes(self):
        d, _ = lesson(chords.Chords)
        d.record("C", True, 900)
        again = trainer.Trainer(d.t.store)
        self.assertEqual(again.data["chords"]["stat"]["C"]["hit"], 1)
        self.assertTrue(drills.valid({}))
        for bad in ([], {"meta": {"bpm": "x"}}, {"meta": {"set": True}}, {"stat": {"C": 3}}, {"stat": {"C": {"hit": "1"}}}):
            self.assertFalse(drills.valid(bad), bad)
        for bad in ({"days": {"hoy": 3}}, {"log": {"neck:1": 5}}, {"days": []}):
            self.assertFalse(routine.valid(bad), bad)

    def test_out_of_range_settings_fall_back(self):
        d, _ = lesson(compose.Compose, exercise=99, prog=-4, key=50, bpm=9999, own=7)
        self.assertEqual((d.exercise, d.pi, d.key, d.bpm), (1, 0, 9, scales.BPM_MAX))
        d, _ = lesson(compose.Compose, exercise=1, prog=len(compose.PROGS) - 1, own=[99, -1])
        self.assertEqual(d.degrees(), ["I"])


class Boxes(unittest.TestCase):
    def test_session_goes_to_the_least_played_box(self):
        d, _ = lesson(chords.Chords)
        s = d.scales
        self.assertEqual(s.rest_box(), 1)
        s.data["box"].update({"pmin:1": {"runs": 2}, "pmin:2": {"runs": 1}})
        self.assertEqual(s.rest_box(), 3)


class Today(unittest.TestCase):
    EX = {"neck": 3, "scales": 4, "chords": 4, "tech": 4, "ear": 4, "compose": 3}

    def test_plan_starts_warm_and_prefers_the_forgotten(self):
        p = routine.plan(self.EX, {}, {})
        self.assertIn(p[0][0], routine.WARM)
        self.assertEqual((len(p), len({les for les, _ in p})), (4, 4))
        log = {f"{les}:{e}": "2026-12-14" for les in self.EX for e in range(1, 5)}
        del log["ear:3"]
        log.update({f"ear:{e}": "2026-12-01" for e in (1, 2, 4)})
        self.assertIn(("ear", 3), routine.plan(self.EX, {}, log))

    def test_streak(self):
        today = date(2026, 12, 15)
        days = {(today - timedelta(days=n)).isoformat(): 300 for n in (1, 2, 4)}
        self.assertEqual(routine.streak(days, today), 2)
        days[today.isoformat()] = 300
        self.assertEqual(routine.streak(days, today), 3)

    def test_only_running_time_counts_and_blocks_advance(self):
        t = trainer.Trainer(chat.ChatStore(Path(tempfile.mktemp())))
        at = [("", 0, False)]
        r = routine.Routine(t, self.EX, dict, lambda: at[0])
        r.start()
        r.second()
        self.assertEqual((r.left, r.days), (routine.BLOCK_S, {}))
        at[0] = (*r.blocks[0], True)
        for _ in range(routine.BLOCK_S):
            r.second()
        self.assertEqual((r.i, r.minutes()), (1, 4))
        for _ in range(3):
            r.next()
        self.assertTrue(r.done)
        self.assertEqual(r.blocks, [])


if __name__ == "__main__":
    unittest.main()
