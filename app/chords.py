"""Acordes (spec 008 A): chord shapes and four exercises: strum it, note by note, one-minute changes, progression to the click."""
from dataclasses import dataclass

import audio
import drills
import trainer as tr
from drills import NAMES, Drill

QUAL = {"": ((0, 4, 7), "", ""), "m": ((0, 3, 7), "m", "m"), "7": ((0, 4, 7, 10), "7", "7"), "m7": ((0, 3, 7, 10), "m7", "m7"),
        "maj7": ((0, 4, 7, 11), "maj7", "maj7"), "5": ((0, 7), "5", "5")}
SETS = ("Abiertos", "Cejillas", "Séptimas", "Quintas", "Tríadas")


@dataclass(frozen=True)
class Chord:
    key: str
    root: int
    qual: str
    frets: tuple  # strings 6..1, None = not played
    tag: str = ""  # which shape, when the name alone is not enough

    @property
    def minor(self): return self.qual in ("m", "m7")

    @property
    def name(self): return drills.root_name(self.root, self.minor) + QUAL[self.qual][1]

    def note(self, pc): return drills.note_in(self.root, pc, self.minor)

    @property
    def letter(self): return tr.LETTER_S[self.root] if drills.root_name(self.root, self.minor)[-1] != "b" else tr.LETTER_F[self.root]

    @property
    def notes(self):
        """[(string, fret)] from the lowest string up."""
        return [(6 - i, f) for i, f in enumerate(self.frets) if f is not None]

    @property
    def midis(self): return [tr.note_at(s, f) for s, f in self.notes]

    @property
    def pcs(self): return {m % 12 for m in self.midis}

    @property
    def diagram(self): return " ".join("x" if f is None else str(f) for f in self.frets)


def _c(key, root, qual, shape):
    return Chord(key, root, qual, tuple(None if c == "x" else int(c) for c in shape))


OPEN = [_c("C", 0, "", "x32010"), _c("D", 2, "", "xx0232"), _c("E", 4, "", "022100"), _c("G", 7, "", "320003"), _c("A", 9, "", "x02220"),
        _c("Am", 9, "m", "x02210"), _c("Em", 4, "m", "022000"), _c("Dm", 2, "m", "xx0231")]
SEVENTH = [_c("C7", 0, "7", "x32310"), _c("D7", 2, "7", "xx0212"), _c("E7", 4, "7", "020100"), _c("G7", 7, "7", "320001"), _c("A7", 9, "7", "x02020"),
           _c("B7", 11, "7", "x21202"), _c("Am7", 9, "m7", "x02010"), _c("Em7", 4, "m7", "020000"), _c("Dm7", 2, "m7", "xx0211"),
           _c("Cmaj7", 0, "maj7", "x32000"), _c("Fmaj7", 5, "maj7", "xx3210"), _c("Amaj7", 9, "maj7", "x02120")]
MOVABLE = {("6", ""): (0, 2, 2, 1, 0, 0), ("6", "m"): (0, 2, 2, 0, 0, 0), ("5", ""): (None, 0, 2, 2, 2, 0), ("5", "m"): (None, 0, 2, 2, 1, 0)}
POWER = {"6": (0, 2, 2, None, None, None), "5": (None, 0, 2, 2, None, None)}


def movable(root, qual, string, shapes=MOVABLE):
    """Barre or power shape with its root on string '6' or '5', between frets 1 and 12."""
    fret = (root - tr.TUNING[int(string) - 1]) % 12 or 12
    shape = shapes[(string, qual)] if shapes is MOVABLE else shapes[string]
    return Chord(f"{tr.LETTER_S[root]}{qual}:{string}", root, qual, tuple(None if f is None else f + fret for f in shape), f"raíz en la {string}ª")


def triad(root, qual, top, inv):
    """Three adjacent strings ending on string `top` (1 or 2); inv 0..2 = which chord tone is lowest."""
    pcs = [(root + i) % 12 for i in QUAL[qual][0]]
    pcs = pcs[inv:] + pcs[:inv]
    low = top + 2
    for first in range(1, 13):
        if tr.note_at(low, first) % 12 != pcs[0]:
            continue
        frets, f = [first], first
        for s, pc in ((low - 1, pcs[1]), (top, pcs[2])):
            f = min((x for x in range(0, 16) if tr.note_at(s, x) % 12 == pc), key=lambda x: abs(x - first))
            frets.append(f)
        out = [None] * 6
        for s, f in zip((low, low - 1, top), frets):
            out[6 - s] = f
        return Chord(f"{tr.LETTER_S[root]}{qual}:t{top}{inv}", root, qual, tuple(out), ("fundamental", "1ª inversión", "2ª inversión")[inv])


BARRE = [movable(r, q, s) for r in range(12) for q in ("", "m") for s in ("6", "5") if (r - tr.TUNING[int(s) - 1]) % 12 in range(1, 9)]
FIFTHS = [movable(r, "5", s, POWER) for r in range(12) for s in ("6", "5") if (r - tr.TUNING[int(s) - 1]) % 12 in range(1, 9)]
TRIADS = [triad(r, q, t, i) for r in (0, 2, 4, 5, 7, 9) for q in ("", "m") for t in (1, 2) for i in range(3)]
BY_SET = (OPEN, BARRE, SEVENTH, FIFTHS, TRIADS)
ALL = {c.key: c for group in BY_SET for c in group}
PROGS = (("G", "D", "Em", "C"), ("C", "G", "Am", "F:6"), ("Am", "F:6", "C", "G"), ("E", "A", "D", "A"), ("Am", "Dm", "E7", "Am"), ("A7", "D7", "A7", "E7"),
         ("Dm7", "G7", "Cmaj7", "Cmaj7"))
BARS = 16  # per progression run


def shape_of(root, qual):
    """The easiest shape of a chord: open if there is one, else the lowest barre."""
    return (next((c for c in OPEN + SEVENTH if (c.root, c.qual) == (root, qual)), None)
            or min((movable(root, qual, s) for s in ("6", "5")), key=lambda c: min(f for f in c.frets if f is not None)))


def verdict(st, pcs, name=NAMES.__getitem__):
    """Strum strengths + asked pitch classes -> (ok, why not); `name` spells a pitch class."""
    ok, miss, extra = audio.chord_check(st, pcs)
    if ok:
        return True, ""
    bits = ([f"No se oye el {name(miss)}"] if miss is not None else []) + ([f"suena un {name(extra)} que no es del acorde"] if extra is not None else [])
    text = " y ".join(bits) or "No ha sonado claro"
    return False, text[0].upper() + text[1:]


class Chords(Drill):
    ID, NAME = "chords", "Acordes"
    HELP = "Rasguea y deja sonar: se escucha si suenan todas las notas. Con un preset limpio acierta más."
    EXERCISES = ("Toca el acorde", "Nota a nota", "Cambios en 1 minuto", "Progresión")
    CLICK = (4,)
    TRIES = 3  # bad strums before a chord is left for later: plucking a string to place the fingers is not a failed chord
    NOW = 60  # seconds of the changes exercise

    def _reset(self):
        super()._reset()
        self.i, self.pair, self.bars = 0, None, {}

    def group(self):
        return BY_SET[self.get("set", 0, len(SETS))]

    def prog(self):
        return [ALL[k] for k in PROGS[self.get("prog", 0, len(PROGS))]]

    def universe(self):
        return [c.key for g in BY_SET[:4] for c in g]

    def options(self):
        if self.exercise == 4:
            return [self.opt("prog", [" – ".join(ALL[k].name for k in p) for p in PROGS])]
        return [self.opt("set", SETS)] + ([self.opt("hide", ("Ver postura", "De memoria"))] if self.exercise != 3 else [])

    @property
    def wants_chords(self):
        return self.exercise != 2

    # ---- run
    def begin(self):
        if self.exercise == 3:
            self.pair = self.pair or self.new_pair()
            self.i, self.q = 0, {"t": self.clock(), "missed": False}
        elif self.exercise == 4:
            self.i = -1
        else:
            self.ask()

    def new_pair(self):
        """The least known changes first. Pairs are stored as 'A>B' with the keys sorted."""
        keys = sorted(c.key for c in self.group())
        a = self.draw(keys)
        pairs = {k: ">".join(sorted((a, k))) for k in keys if k != a}
        least = min(self.stat.get(p, {}).get("best", 0) for p in pairs.values())
        b = self.rng.choice([k for k, p in pairs.items() if self.stat.get(p, {}).get("best", 0) == least])
        return [ALL[a], ALL[b]]

    def question(self):
        self.i = self.bad = 0
        c = ALL[self.draw([c.key for c in self.group()])]
        return {"key": c.key, "chord": c}

    def actions(self):
        return [{"id": "pair", "label": "Otra pareja"}] if self.exercise == 3 and not self.running else []

    def act(self, name):
        if name == "pair" and not self.running and self.exercise == 3:
            self._reset()
            self.pair = self.new_pair()
            self.changed.emit()

    def start(self):
        pair = self.pair
        if not self.running:
            self._reset()
            self.pair = pair
            super().start()

    def left(self):
        return max(0, self.NOW - int(self.clock() - self.q["t"])) if self.q else self.NOW

    def _tick(self):
        if self.exercise == 3 and self.q:
            if self.left() == 0:
                a, b = self.pair
                key, n = ">".join(sorted((a.key, b.key))), self.hits
                old = self.stat.get(key, {}).get("best", 0)
                self.record(key, n >= 30, best=n)
                self.summary = [f"{n} cambios en un minuto", "Nuevo récord" if n > old else f"Récord: {old}"]
                return self.stop()
            self.changed.emit()

    def score(self):
        if self.exercise == 3:
            return [f"{self.hits} cambios (minuto sin terminar)"]
        if self.exercise == 4:
            late = sum(o is not None and abs(o) > drills.sc.ON_MS for _, o in self.bars.values())
            return [f"{self.hits} de {self.n} compases bien", f"{late} fuera de tiempo"]
        return super().score()

    # ---- judging
    def now(self):
        """The chord asked for right now."""
        if self.exercise == 3:
            return self.pair[self.i % 2] if self.pair else None
        if self.exercise == 4:
            p = self.prog()
            return p[max(0, self.i) % len(p)]
        return self.q and self.q["chord"]

    def strummed(self, st, onset):
        if self.exercise == 4:
            return self._bar(st, onset)
        c = self.now()
        if self.exercise == 2 or not c or onset < self.q["t"] - 0.05:
            return
        ok, why = verdict(st, c.pcs, c.note)
        if self.exercise == 1:
            return self.right(f"{c.name}: suena entero") if ok else self._again(why)
        if ok:
            self.hits, self.n, self.i = self.hits + 1, self.n + 1, self.i + 1
            self.fb = {"kind": "ok", "text": f"{c.name} bien"}
        else:
            self.fb = {"kind": "wrong", "text": why}
        self.changed.emit()

    def _again(self, why):
        self.bad += 1
        if self.bad < self.TRIES:
            self.fb = {"kind": "info", "text": f"{why}. Prueba otra vez"}
            return self.changed.emit()
        self.wrong(f"{why}. Lo dejamos para luego")
        self.n, self.wait = self.n + 1, True
        self.changed.emit()
        self.later(2 * self.NEXT_MS, self.ask)

    def heard(self, midi, onset):
        if self.exercise != 2 or not self.q:
            return
        c, want = self.q["chord"], self.q["chord"].midis
        if midi == want[self.i]:
            self.i, self.rings = self.i + 1, []
            self.judged.emit(midi)
            if self.i == len(want):
                return self.right(f"{c.name}: todas limpias")
            self.changed.emit()
        elif self.i == 0 or midi != want[self.i - 1]:
            self.ring(midi)
            n = tr.note_name(midi)
            self.wrong(f"Suena {n[0]} {n[2]} y toca la {tr.ordinal(c.notes[self.i][0])} cuerda: {c.note(want[self.i] % 12)} {want[self.i] // 12 - 1}")

    def beat(self, i):
        if i > 4 + 4 * BARS:
            return
        if i == 4 + 4 * BARS:
            return self.later(int(self.scales.lat_ms or 0) + 400, self.finish)
        self.i = (i - 3) // 4 if i >= 3 else -1  # the next chord shows one beat early
        if i >= 4 and i % 4 == 3:
            bar = (i - 4) // 4
            self.later(int(700 * self.beat_s) + int(self.scales.lat_ms or 0), lambda: self._close(bar))
        self.changed.emit()

    def _bar(self, st, onset):
        x = (onset - self.t0) / self.beat_s - 4
        bar = round(x / 4)
        if not (0 <= bar < BARS) or abs(x - 4 * bar) > 1 or self.bars.get(bar, (False,))[0]:
            return
        c = self.prog()[bar % len(self.prog())]
        ok, why = verdict(st, c.pcs, c.note)
        off = round((x - 4 * bar) * self.beat_s * 1000)
        self.bars[bar] = (ok, off)
        self.offsets.append(off)
        self.fb = {"kind": "ok" if ok else "wrong", "text": f"{c.name} bien" if ok else f"{c.name}: {why[0].lower()}{why[1:]}"}
        self.changed.emit()

    def _close(self, bar):
        ok = self.bars.get(bar, (False, None))[0]
        self.n, self.hits = self.n + 1, self.hits + ok
        self.record(self.prog()[bar % len(self.prog())].key, ok)

    # ---- view
    def card(self):
        c = self.now()
        if self.exercise == 3 and c:
            other = self.pair[(self.i + 1) % 2]
            return {"title": f"{c.name}  →  {other.name}", "sub": f"{self.left()} s · {self.hits} cambios" if self.running else "Alterna los dos acordes durante un minuto"}
        if self.exercise == 4:
            p = self.prog()
            sub = "Cuatro clics de entrada" if self.running and self.i < 0 else f"Compás {min(BARS, max(0, self.i) + 1)} de {BARS}" if self.running else "Un acorde por compás, en el primer clic"
            return {"title": c.name + (f"  →  {p[(self.i + 1) % len(p)].name}" if self.running else ""), "sub": sub}
        if not c:
            return {"title": SETS[self.get("set", 0, len(SETS))], "sub": ("Suena el acorde entero: todas las cuerdas limpias", "Las cuerdas del acorde de una en una, de grave a agudo")[(self.exercise - 1) % 2]}
        return {"title": f"{c.name} ({c.letter}{QUAL[c.qual][2]})", "sub": c.tag}

    def shown(self):
        c = self.now()
        return c if c and (self.exercise in (3, 4) or not self.get("hide", 0, 2) or self.q["missed"] or self.wait) else None

    def chips(self):
        c = self.shown()
        return [{"text": c.diagram, "on": False}] if c else []

    def marks(self):
        c = self.shown()
        return [{"s": s, "f": f, "kind": "root" if tr.note_at(s, f) % 12 == c.root else "scale", "root": tr.note_at(s, f) % 12 == c.root, "shared": False,
                 "label": c.note(tr.note_at(s, f) % 12)} for s, f in c.notes] if c else []

    def targets(self):
        c = self.now()
        done = [{"s": s, "f": f, "kind": "found"} for s, f in c.notes[:self.i]] if self.exercise == 2 and c else []
        return done + [{"s": s, "f": f, "kind": "ring"} for s, f in self.rings]
