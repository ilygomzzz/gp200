"""Guitar trainer (spec 006): pure fretboard logic + `Trainer` (exercise state, counters, progress store). Never touches the pedal."""
import random
import re
import time
from datetime import date
from pathlib import Path

from PyQt6.QtCore import QObject, QTimer, pyqtSignal, pyqtSlot

from audio import SOLFEGE
from chat import ChatStore

TRAINER = Path.home() / ".local/share/gp200/trainer.json"
TUNING = [64, 59, 55, 50, 45, 40]  # strings 1..6 (E4 B3 G3 D3 A2 E2)
FRETS = 24
NATURAL = {0, 2, 4, 5, 7, 9, 11}
FLAT = ("Do", "Reb", "Re", "Mib", "Mi", "Fa", "Solb", "Sol", "Lab", "La", "Sib", "Si")
LETTER_S = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
LETTER_F = ("C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B")
EXERCISES = {1: "Nota en cuerda", 2: "Todas las notas", 3: "Punto en el mástil"}
ADVANCE_MS, IGNORE_MS = 600, 150
WET_SOURCE = False  # task 1: dry/wet is PENDING (needs the user playing); flip to True to show the clean-preset hint


def note_at(s, f):
    return TUNING[s - 1] + f


def positions(zone=12, naturals=False, strings=range(1, 7)):
    return [(s, f) for s in strings for f in range(zone + 1) if not naturals or note_at(s, f) % 12 in NATURAL]


def note_name(midi, flat=False):
    """-> (solfège, letter, octave): note_name(40) = ('Mi', 'E', 2); the spelling is chosen by the caller (D2)."""
    pc = midi % 12
    return (FLAT if flat else SOLFEGE)[pc], (LETTER_F if flat else LETTER_S)[pc], midi // 12 - 1


def ordinal(s):
    return f"{s}ª"


def _find(s, pc, midi, zone):
    return next((f for f in range(zone + 1) if note_at(s, f) == midi), None) if midi % 12 == pc else None


def judge_string(s, pc, midi, zone):
    """Exercise 1 -> ('hit', fret) | ('octave', None) (right note, not on this string in the zone) | ('wrong', None)."""
    if midi % 12 != pc:
        return "wrong", None
    f = _find(s, pc, midi, zone)
    return ("hit", f) if f is not None else ("octave", None)


def judge_every(s, pc, midi, zone, found):
    """Exercise 2 -> like judge_string plus ('again', fret) for a position already found."""
    kind, f = judge_string(s, pc, midi, zone)
    return ("again", f) if kind == "hit" and f in found else (kind, f)


def lesson_pct(data):
    """Lesson map progress (%): neck = positions (of 150) with >= 3 tries and >= 80 % hits; scales = boxes (of 71) with a clean run."""
    ok = sum(1 for v in data.get("pos", {}).values() if known(v))
    boxes = sum(1 for v in data.get("scales", {}).get("box", {}).values() if isinstance(v, dict) and v.get("clean", 0) >= 1)
    return {"neck": round(100 * ok / 150), "scales": round(100 * boxes / 71)}


def judge_dot(s, f, midi):
    return "hit" if midi == note_at(s, f) else "wrong"


def key(s, f):
    return f"{s}:{f}"


def tally(st, hit, ms):
    """Adds one try to a stat. `r` = the last 5 tries ("1" right, "0" wrong): old misses stop counting once it goes well."""
    st["hit" if hit else "miss"] += 1
    st["ms"] += int(ms) if hit else 0
    st["last"], st["r"] = date.today().isoformat(), (st.get("r", "") + "01"[hit])[-5:]


def known(st):
    """80 % right in the last 5 tries, 3 at least (stats from before `r` existed: in all of them)."""
    r = st.get("r", "")
    hit, n = (r.count("1"), len(r)) if len(r) >= 3 else (st.get("hit", 0), st.get("hit", 0) + st.get("miss", 0))
    return n >= 3 and hit >= 0.8 * n


def weight(st):
    n = (st.get("hit", 0) + st.get("miss", 0)) if st else 0
    if not n:
        return 6.0  # unseen
    w = 1 + 3 * st.get("miss", 0) / n if known(st) else 6  # what is still to learn comes up most
    return w + (1 if st.get("hit") and st.get("ms", 0) / st["hit"] > 3000 else 0)


def pick(cands, stats, last, rng):
    """Weighted draw of a (s, f) from cands; never `last` again (unless it is the only one)."""
    pool = [c for c in cands if c != last] or list(cands)
    return rng.choices(pool, [weight(stats.get(key(*c))) for c in pool])[0]


class Trainer(QObject):
    changed = pyqtSignal()
    feedback = pyqtSignal(str, str)  # kind 'ok'|'wrong'|'info', text

    def __init__(self, store=None, rng=None, clock=None):
        super().__init__()
        self.store = ChatStore(TRAINER) if store is None else store
        self.rng, self.clock = rng or random.Random(), clock or (lambda: time.monotonic() * 1000)
        self.data = self.store.load()
        if not self._valid(self.data):  # valid JSON of the wrong shape: same fate as unreadable JSON
            try:
                self.store.path.replace(self.store.path.with_name(self.store.path.name + ".bad"))
            except OSError:
                pass
            self.data = {}
        self.data.setdefault("pos", {})
        meta = self.data.setdefault("meta", {})
        self.exercise, self.zone, self.notes = meta.get("exercise", 0), meta.get("zone", 12), meta.get("notes", "nat")
        self.strings = sorted(meta.get("strings", [1, 2, 3, 4, 5, 6]))
        self.best, self.error, self.lesson = meta.get("best", 0), "", meta.get("lesson", "")
        self.running, self.q, self.last, self.summary, self.first = False, None, None, "", None
        self.hits = self.misses = self.streak = 0
        self.rings, self.done_found = [], []  # rings: (s, f) of a wrong note; done_found: found positions kept on screen after exercise 2
        self.tick = QTimer(self)
        self.tick.setInterval(100)
        self.tick.timeout.connect(self.changed)
        self._answered = []

    @staticmethod
    def _valid(d):
        import drills  # lazy: both import this module at load time
        import path
        import routine
        import scales
        pos, meta = d.get("pos", {}), d.get("meta", {})
        return (isinstance(pos, dict) and ("scales" not in d or scales.valid(d["scales"])) and isinstance(meta, dict)
                and all(drills.valid(d[k]) for k in drills.IDS if k in d) and ("today" not in d or routine.valid(d["today"])) and ("path" not in d or path.valid(d["path"]))
                and all(re.fullmatch(r"[1-6]:\d+", k) and isinstance(v, dict) and all(isinstance(v.get(x, 0), int) for x in ("hit", "miss", "ms")) and isinstance(v.get("r", ""), str)
                        for k, v in pos.items())
                and isinstance(meta.get("exercise", 0), int) and meta.get("zone", 12) in (12, 24) and meta.get("notes", "nat") in ("nat", "all")
                and isinstance(meta.get("best", 0), int) and isinstance(meta.get("lesson", ""), str)
                and isinstance(meta.get("strings", [1]), list) and bool(meta.get("strings", [1]))
                and all(type(x) is int and 1 <= x <= 6 for x in meta.get("strings", [1])))

    # ---- derived
    @property
    def stats(self):
        return self.data["pos"]

    def cands(self):
        return positions(self.zone, self.notes == "nat", self.strings)

    def elapsed(self):
        return (self.clock() - self.q["t0"]) / 1000 if self.q else 0.0

    def weakest(self, n=3):
        rows = []
        for k, st in self.stats.items():
            tot = st.get("hit", 0) + st.get("miss", 0)
            if tot and st.get("miss", 0):
                s, f = map(int, k.split(":"))
                rows.append((st.get("hit", 0) / tot, -tot, s, f, st.get("hit", 0), tot))
        return [{"s": s, "f": f, "text": f"{note_name(note_at(s, f))[0]} en la {ordinal(s)}, traste {f}: {h} de {tot}"}
                for _, _, s, f, h, tot in sorted(rows)[:n]]

    def heat(self):
        out = []
        for s, f in positions(self.zone):
            st = self.stats.get(key(s, f))
            n = (st.get("hit", 0) + st.get("miss", 0)) if st else 0
            out.append({"s": s, "f": f, "n": n, "acc": st["hit"] / n if n else 0.0})
        return out

    # ---- settings
    def _meta(self):
        self.data["meta"].update(best=self.best, zone=self.zone, notes=self.notes, exercise=self.exercise, strings=self.strings)
        if self.lesson:
            self.data["meta"]["lesson"] = self.lesson

    def _save(self):
        self._meta()
        try:
            self.store.save(self.data)
            self.error = ""
        except OSError as e:
            self.error = f"No se pudo guardar el progreso: {e.strerror or e}"

    def setLesson(self, lesson):
        """Remember the last opened block (map "Continuar")."""
        self.lesson = lesson
        self._save()

    @pyqtSlot(int)
    def choose(self, ex):
        if not self.running and ex in EXERCISES:
            self.exercise, self.summary, self.done_found = ex, "", []
            self._save()
            self.changed.emit()

    @pyqtSlot(int)
    def setZone(self, z):
        if not self.running and z in (12, 24):
            self.zone = z
            self._save()
            self.changed.emit()

    @pyqtSlot(str)
    def setNotes(self, n):
        if not self.running and n in ("nat", "all"):
            self.notes = n
            self._save()
            self.changed.emit()

    @pyqtSlot(int)
    def toggleString(self, s):
        """Add/remove string s from the practice set; the last selected string can't be removed."""
        on = set(self.strings) ^ {s}
        if not self.running and s in range(1, 7) and on:
            self.strings = sorted(on)
            self._save()
            self.changed.emit()

    # ---- flow
    @pyqtSlot()
    def start(self):
        if self.exercise and not self.running:
            self.running, self.summary, self.hits, self.misses, self.streak, self.last, self.done_found = True, "", 0, 0, 0, None, []
            self._answered = []
            self.tick.start()
            self._next()

    @pyqtSlot(int, int)
    def practice(self, s, f):
        """Start exercise 3 with (s, f) as the first question."""
        if not self.running:
            self.exercise, self.first = 3, (s, f)
            self.start()

    @pyqtSlot()
    def stop(self):
        if self.running:
            self.running, self.q, self.rings = False, None, []
            self.tick.stop()
            n = self.hits + self.misses
            self.summary = f"{self.hits} de {n} a la primera. Mejor racha {self.best}" if n else ""
            self._save()
            self.changed.emit()

    @pyqtSlot()
    def skip(self):
        if self.running and self.q and not self.q.get("wait"):
            self._miss()
            self.feedback.emit("info", "Saltada")
            self._next()

    def _next(self):
        if not self.running:
            return
        self.rings = []
        if self.first:
            pos, self.first = self.first, None
        else:
            pos = pick(self.cands(), self.stats, self.last, self.rng)
        self.last = pos
        s, f = pos
        midi = note_at(s, f)
        flat = midi % 12 not in NATURAL and self.rng.random() < 0.5
        q = {"ex": self.exercise, "s": s, "f": f, "midi": midi, "pc": midi % 12, "flat": flat, "t0": self.clock(), "missed": False, "wait": False,
             "name": note_name(midi, flat)}
        if self.exercise == 2:
            low = self.strings[-1]
            q.update(s=low, found=set(), done=[], need=self._every_need(low, q["pc"]), bad=False, tl=q["t0"])
        self.q = q
        self.changed.emit()

    def _every_need(self, s, pc):
        return [f for f in range(self.zone + 1) if note_at(s, f) % 12 == pc]

    def _record(self, s, f, hit, ms=0):
        st = self.stats.setdefault(key(s, f), {"hit": 0, "miss": 0, "ms": 0, "last": ""})
        tally(st, hit, ms)
        self._save()

    def _miss(self):
        """The question counts one miss, once."""
        q = self.q
        if not q["missed"]:
            q["missed"] = True
            self.misses += 1
            self.streak = 0
            self._record(*self.last, False)
            self.changed.emit()

    def on_played(self, midi, cents=0.0, lag=0.0, now=None):  # lag (onset delay, s) is for the scales model; judging here ignores it
        q = self.q
        if not (self.running and q) or q["wait"]:
            return
        now = self.clock() if now is None else now
        if now - q["t0"] < IGNORE_MS:  # a note still ringing from the previous question
            return
        ex, s = q["ex"], q["s"]
        shown = f"{note_name(midi, q['flat'])[0]} {note_name(midi)[2]}"
        if ex == 3:
            kind, f = ("hit", q["f"]) if judge_dot(s, q["f"], midi) == "hit" else ("wrong", None)
        elif ex == 1:
            kind, f = judge_string(s, q["pc"], midi, self.zone)
        else:
            kind, f = judge_every(s, q["pc"], midi, self.zone, q["found"])
        if kind == "again":
            return
        if kind == "hit":
            return self._hit(q, f, shown, now)
        self.rings = [(a, b) for a in range(1, 7) for b in range(self.zone + 1) if note_at(a, b) == midi]
        asked = f"{q['name'][0]} {note_name(q['midi'])[2]}" if ex == 3 else q["name"][0]
        self.feedback.emit("wrong", f"{shown}: esa no está en la {ordinal(s)} cuerda" if kind == "octave" else f"Has tocado {shown}, era {asked}")
        if ex == 2:
            if not q["bad"]:  # first wrong note since the last hit: one miss, on the first position still to find
                q["bad"] = True
                self.misses += 1
                self.streak = 0
                self._record(s, next(f for f in q["need"] if f not in q["found"]), False)
        else:
            self._miss()
        self.changed.emit()

    def _hit(self, q, f, shown, now):
        s = q["s"]
        q["hit"] = (s, f)
        self.feedback.emit("ok", f"Bien: {shown}, {ordinal(s)} cuerda traste {f}")
        if q["ex"] != 2:
            if not q["missed"]:
                self.hits += 1
                self.streak += 1
                self.best = max(self.best, self.streak)
                self._record(*self.last, True, now - q["t0"])
            q["wait"], self.rings = True, []
            self.changed.emit()
            return QTimer.singleShot(ADVANCE_MS, self._next)
        q["found"].add(f)
        self.rings = []
        if not q["bad"]:
            self.hits += 1
            self.streak += 1
            self.best = max(self.best, self.streak)
        self._record(s, f, True, now - q["tl"])
        q["bad"], q["tl"] = False, now
        if len(q["found"]) == len(q["need"]):
            q["done"].append(s)
            rest = [a for a in self.strings if a < s]
            if not rest:
                return self._finish_every(now)
            q.update(s=rest[-1], found=set(), need=self._every_need(rest[-1], q["pc"]))
        self.changed.emit()

    def _finish_every(self, now):
        q = self.q
        self.done_found = [(a, b) for a in self.strings for b in self._every_need(a, q["pc"])]
        self.running, self.q = False, None
        self.tick.stop()
        self.summary = (f"Todas las {q['name'][0]} en {round((now - q['t0']) / 1000)} s. {self.hits} de {self.hits + self.misses} a la primera. "
                        f"Mejor racha {self.best}")
        self._save()
        self.changed.emit()

    @pyqtSlot(int, int)
    def resetStats(self, s=0, f=0):
        if s:
            self.stats.pop(key(s, f), None)
        else:
            self.stats.clear()
            self.best = 0
        self._save()
        self.changed.emit()

