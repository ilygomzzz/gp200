"""Lesson base (spec 008): `Drill` = settings, weighted draw, stats, run state and click grid shared by Acordes, Oído, Técnicas and Componer.
Subclasses say what to ask and judge what is heard. Pure Qt objects, no QML, never MIDI."""
import time
from datetime import date

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

import scales as sc
import trainer as tr

IDS = ("chords", "build", "theory", "tech", "ear", "compose", "check")
NAMES = ("Do", "Do#", "Re", "Mib", "Mi", "Fa", "Fa#", "Sol", "Lab", "La", "Sib", "Si")  # usual spelling of chord roots
BPM_MIN, BPM_MAX = sc.BPM_MIN, sc.BPM_MAX
STALE_DAYS = 7


def valid(d):
    """Shape check of one lesson block of trainer.json: {"meta": {name: int | [int]}, "stat": {key: {hit, miss, ms, best: int, last: str}}}."""
    if not isinstance(d, dict) or not isinstance(d.get("meta", {}), dict) or not isinstance(d.get("stat", {}), dict):
        return False
    return (all(type(v) is int or (isinstance(v, list) and all(type(x) is int for x in v)) for v in d.get("meta", {}).values())
            and all(isinstance(v, dict) and all(type(v.get(x, 0)) is int for x in ("hit", "miss", "ms", "best")) and isinstance(v.get("last", ""), str) and isinstance(v.get("r", ""), str)
                    for v in d.get("stat", {}).values()))


def stale(st, today):
    try:
        return (today - date.fromisoformat(st["last"])).days >= STALE_DAYS
    except (KeyError, ValueError):
        return False


STEP = (0, 1, 1, 2, 2, 3, 4, 4, 5, 5, 6, 6)  # letters between a root and the note n semitones above


def root_name(pc, minor=False):
    return "Sol#" if minor and pc % 12 == 8 else NAMES[pc % 12]


def note_in(root, pc, minor=False):
    """Name of `pc` inside the chord or key on `root`: the third of Mi is Sol#, never Lab."""
    i = (sc.SOLF.index(root_name(root, minor).rstrip("#b")) + STEP[(pc - root) % 12]) % 7
    return sc.SOLF[i] + sc._acc(pc % 12 - sc.NATPC[i])


def marks_for(pcs, root, lo=0, hi=12, label=None, dim=()):
    """Neck marks of every position of `pcs` between two frets; `dim` pcs are drawn small."""
    return [{"s": s, "f": f, "kind": "out" if pc in dim else "root" if pc == root else "scale", "label": label(pc) if label else "", "root": pc == root, "shared": False}
            for s in range(1, 7) for f in range(lo, hi + 1) for pc in [tr.note_at(s, f) % 12] if pc in pcs]


class Drill(QObject):
    changed = pyqtSignal()
    judged = pyqtSignal(int)  # midi of a judged note: the dial holds it
    ID, NAME, HELP = "", "", ""
    EXERCISES = ()  # names shown in the picker; exercise n = index + 1
    CLICK = ()  # exercises that need the metronome and the calibrated delay
    READ = 0  # the exercise that is an explanation page: nothing runs, the daily session skips it (keep it last)
    LEN, NEXT_MS = 10, 900

    def __init__(self, trainer, scales, player, clock=time.monotonic, rng=None):
        super().__init__()
        self.t, self.scales, self.metro, self.player, self.clock = trainer, scales, scales.metro, player, clock
        self.rng = rng or trainer.rng
        self.data = trainer.data.setdefault(self.ID, {})
        self.stat, self.meta = self.data.setdefault("stat", {}), self.data.setdefault("meta", {})
        self.running = self.calibrating = False
        self.note = ""  # calibration / settings message shown while stopped
        self.more = lambda: False  # True = keep asking past LEN (the route sets it: a step goes on until it is learnt)
        self.gen = 0
        self.tick = QTimer(self)
        self.tick.setInterval(200)
        self.tick.timeout.connect(self._tick)
        self._reset()
        self.metro.beat.connect(lambda i: self.running and self._beat(i))
        self.metro.light.connect(lambda i: self.running and self._light(i))

    def _reset(self):
        self.q, self.n, self.hits, self.wait, self.last, self.asked = None, 0, 0, False, None, {}
        self.fb, self.rings, self.offsets, self.lit, self.summary, self.onsets = {"kind": "", "text": ""}, [], [], -1, [], []
        self.t0 = self.beat_s = 0.0
        self.ended = False  # the run got to its end by itself

    # ---- settings (ints only in meta)
    def get(self, name, default=0, n=None):
        v = self.meta.get(name, default)
        return v if type(v) is int and (n is None or 0 <= v < n) else default

    def put(self, name, v):
        if self.running:
            return
        self.player.stop()
        self.meta[name], self.note = v, ""
        self._reset()
        self.t._save()
        self.changed.emit()

    @property
    def exercise(self):
        return self.get("exercise", 0, len(self.EXERCISES)) + 1

    @property
    def reading(self):
        return self.exercise == self.READ

    def choose(self, ex):
        if 1 <= ex <= len(self.EXERCISES):
            self.put("exercise", ex - 1)

    @property
    def bpm(self):
        return max(BPM_MIN, min(BPM_MAX, self.get("bpm", 60)))

    def setBpm(self, v):
        self.put("bpm", max(BPM_MIN, min(BPM_MAX, int(v))))

    def options(self):
        """-> [{"id", "labels", "cur"}] for the current exercise."""
        return []

    def opt(self, name, labels, default=0):
        return {"id": name, "labels": list(labels), "cur": self.get(name, default, len(labels))}

    def pick_opt(self, name, i):
        o = next((o for o in self.options() if o["id"] == name), None)
        if o and 0 <= i < len(o["labels"]):
            self.put(name, i)

    # ---- stats
    def universe(self):
        """Every key that counts for the map percentage."""
        return []

    def pct(self):
        u = self.universe()
        return round(100 * sum(tr.known(self.stat.get(k, {})) for k in u) / len(u)) if u else 0

    def draw(self, keys):
        """Weighted draw: unseen, failed and slow keys first, then those not seen for a week; what this run already asked comes up less and less, never twice in a row."""
        todo = sorted((k for k in keys if not tr.known(self.stat.get(k, {}))), key=lambda k: k not in self.stat)  # a long list is learnt 8 at a time, started ones first
        pool, today = [k for k in keys if k != self.last and k not in todo[8:]] or list(keys), date.today()
        self.last = self.rng.choices(pool, [(tr.weight(st := self.stat.get(k)) + (1 if st and stale(st, today) else 0)) / 4 ** self.asked.get(k, 0) for k in pool])[0]
        self.asked[self.last] = self.asked.get(self.last, 0) + 1
        return self.last

    def record(self, key, hit, ms=0, best=None):
        st = self.stat.setdefault(key, {"hit": 0, "miss": 0, "ms": 0, "last": "", "best": 0})
        tr.tally(st, hit, ms)
        if best is not None:
            st["best"] = max(st.get("best", 0), int(best))
        self.t._save()

    # ---- run
    def needs_calibration(self):
        return self.exercise in self.CLICK and self.scales.uncalibrated()

    def start(self):
        if self.running or self.reading:
            return
        self._reset()
        self.running, self.note = True, ""
        self.gen += 1
        self.tick.start()
        if self.needs_calibration():
            self.calibrating = True
            self.metro.lat_ms = 0
            self.t0 = self.metro.start(60)
        else:
            if self.exercise in self.CLICK:
                self.click(self.bpm)
            self.begin()
        self.changed.emit()

    def click(self, bpm):
        """(Re)start the click: beat 0 at self.t0, beat_s seconds each."""
        self.metro.lat_ms = self.scales.lat_ms or 0
        self.beat_s, self.t0 = 60.0 / bpm, self.metro.start(bpm)

    def stop(self):
        was = self.running
        self.running = self.calibrating = False
        self.gen += 1
        self.tick.stop()
        self.player.stop()
        if was:
            self.metro.stop()
            self.q, self.lit, self.wait, self.rings = None, -1, False, []
            if not self.summary and self.n:
                self.summary = self.score()
            self.changed.emit()

    def finish(self):
        self.summary, self.ended = self.score(), True
        self.stop()

    def score(self):
        return [f"{self.hits} de {self.n} a la primera"]

    def later(self, ms, fn):
        g = self.gen
        QTimer.singleShot(ms, lambda: g == self.gen and self.running and fn())

    def ask(self):
        """Next question, or the end of the run."""
        if self.n >= self.LEN and not self.more():
            return self.finish()
        self.wait, self.rings = False, []
        self.q = {"t": self.clock(), "missed": False, **self.question()}
        self.changed.emit()

    def right(self, text):
        q = self.q
        self.fb = {"kind": "ok", "text": text}
        self.n += 1
        self.hits += not q["missed"]
        if not q["missed"]:
            self.record(q["key"], True, (self.clock() - q["t"]) * 1000)
        self.wait, self.rings = True, []
        self.changed.emit()
        self.later(self.NEXT_MS, self.ask)

    def wrong(self, text):
        self.fb = {"kind": "wrong", "text": text}
        if not self.q["missed"]:
            self.q["missed"] = True
            self.record(self.q["key"], False)
        self.changed.emit()

    def skip(self):
        if self.running and self.q and "key" in self.q and not self.wait and not self.calibrating:
            if not self.q["missed"]:
                self.record(self.q["key"], False)
            self.n += 1
            self.fb = {"kind": "info", "text": "Saltada"}
            self.ask()

    def ring(self, midi):
        self.rings = [(s, f) for s in range(1, 7) for f in range(13) if tr.note_at(s, f) == midi]
        self.judged.emit(midi)

    # ---- hooks
    def begin(self): self.ask()
    def question(self): return {}
    def actions(self): return []  # [{"id", "label"}] extra buttons
    def act(self, name): pass
    def choices(self): return []  # answer buttons
    def answer(self, i): pass
    def card(self): return {"title": self.NAME, "sub": ""}
    def body(self): return ""  # explanation under the chips
    def chips(self): return []  # [{"text", "on"}]
    def marks(self): return []
    def targets(self): return []
    def heard(self, midi, onset): pass
    def strummed(self, st, onset): pass
    def hit(self, onset): pass
    def frame(self, f0, conf, rms, t): pass
    def beat(self, i): pass
    def _tick(self): pass

    @property
    def wants_chords(self): return False

    # ---- input (from DrillView); lag = how long ago the sound started, in seconds
    def _when(self, lag):
        return self.clock() - lag - (self.scales.lat_ms or 0) / 1000 * (self.exercise in self.CLICK)

    def on_played(self, midi, lag=0.0):
        if self.running and not self.calibrating and not self.wait and not self.player.sounding:
            self.heard(midi, self._when(lag))

    def on_chord(self, st, lag):
        if self.running and not self.calibrating and not self.wait:
            self.strummed(st, self._when(lag))

    def on_struck(self):
        if self.calibrating:
            self.onsets.append(self.clock())
            self.changed.emit()
        elif self.running:
            self.hit(self._when(0.0))

    def on_frame(self, f0, conf, rms, t):
        if self.running and not self.wait:
            self.frame(f0, conf, rms, t)

    # ---- click
    def _beat(self, i):
        if self.calibrating:
            if i == sc.CALIB_BEATS - 1:
                self.later(1000, self._calibrated)
        else:
            self.beat(i)

    def _light(self, i):
        self.lit = i
        self.changed.emit()

    def _calibrated(self):
        self.calibrating = False
        ok, text = self.scales.save_latency(sc.calibrate(self.onsets, [self.t0 + n for n in range(sc.CALIB_BEATS)]))
        self.stop()
        self.note = text
        if ok:
            self.start()
        else:
            self.changed.emit()
