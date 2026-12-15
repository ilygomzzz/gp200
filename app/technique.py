"""Técnicas (spec 008 C): bends, vibrato, rhythm figures and a tempo ladder. The judges are pure functions over (time, cents) or onset times."""
import math
from statistics import median, pstdev

import drills
import trainer as tr
from audio import midi_hz
from drills import BPM_MAX, BPM_MIN, NAMES, Drill

BENDS = {1: "medio tono", 2: "un tono", 3: "tono y medio"}
BEND_C, BEND_HOLD = 20, 0.3  # within this many cents of the target for this many seconds
SPOTS = [(s, f) for s in (2, 3) for f in (7, 8, 9, 10, 12)] + [(1, f) for f in (8, 10, 12)]  # vibrato
# where each bend is normally played: the wider it is, the thicker the string and the further from the nut
BEND_SPOTS = {1: SPOTS, 2: [(s, f) for s in (2, 3) for f in (7, 8, 9, 10, 12)] + [(1, 12)], 3: [(3, f) for f in (9, 10, 12)]}
# rhythm figures: attacks of one 4/4 bar, in beats
FIGURES = (("Negras", (0, 1, 2, 3)), ("Corcheas", tuple(i / 2 for i in range(8))), ("Contratiempo", (0.5, 1.5, 2.5, 3.5)),
           ("Tresillos", tuple(i / 3 for i in range(12))), ("Galopa", tuple(b + o for b in range(4) for o in (0, 0.5, 0.75))),
           ("Síncopa", (0, 0.5, 1.5, 2.5, 3)), ("Semicorcheas", tuple(i / 4 for i in range(16))))
BARS = 4
LADDER = [(s, f) for s in range(6, 0, -1) for f in (5, 6, 7, 8)]  # 1-2-3-4, one finger per fret
PER_BEAT = 2


def held(curve, target, now):
    """True when the pitch has stayed within BEND_C of target for BEND_HOLD seconds. curve = [(t, cents)]."""
    last = [(t, c) for t, c in curve if t >= now - BEND_HOLD]
    return len(last) >= 5 and curve[0][0] <= now - BEND_HOLD and all(abs(c - target) <= BEND_C for _, c in last)


def vibrato(curve):
    """[(t, cents)] -> {"hz", "width", "even"} or None. Half cycles between crossings of the middle; even = 1 - spread of the half cycles."""
    if len(curve) < 20:
        return None
    mid = median(c for _, c in curve)
    amp = sorted(abs(c - mid) for _, c in curve)[int(0.9 * len(curve))]
    if amp < 5:
        return {"hz": 0.0, "width": round(2 * amp), "even": 0}
    cross, side = [], 0
    for (t0, a), (t1, b) in zip(curve, curve[1:]):  # a crossing counts once the pitch has really gone over to the other side
        for t, c in ((t1, b - mid),):
            new = 1 if c > 0.3 * amp else -1 if c < -0.3 * amp else 0
            if new and side and new != side:
                cross.append(t)
            side = new or side
    gaps = [b - a for a, b in zip(cross, cross[1:])]
    if len(gaps) < 3:
        return {"hz": 0.0, "width": round(2 * amp), "even": 0}
    m = sum(gaps) / len(gaps)
    return {"hz": round(0.5 / m, 1), "width": round(2 * amp), "even": max(0, round(100 * (1 - pstdev(gaps) / m)))}


def match(expected, onsets, gap):
    """Pairs every onset with the nearest free expected time (closest pairs first), at most half a gap away -> ({i: offset s}, extra onsets)."""
    pairs = sorted((abs(o - e), i, j) for i, e in enumerate(expected) for j, o in enumerate(onsets) if abs(o - e) <= gap / 2)
    got, used = {}, set()
    for _, i, j in pairs:
        if i not in got and j not in used:
            got[i] = onsets[j] - expected[i]
            used.add(j)
    return got, len(onsets) - len(used)


class Technique(Drill):
    ID, NAME = "tech", "Técnicas"
    EXERCISES = ("Bends", "Vibrato", "Ritmo", "Velocidad")
    CLICK = (3, 4)
    HELPS = ("Empuja hasta la nota de destino y aguántala un momento.", "Deja la nota y hazla oscilar dos segundos, siempre igual de ancha.",
             "Cualquier cuerda vale. Apágala con la mano entre golpes para que se oiga cada ataque.", "Púa alterna, un dedo por traste. Sube sola cuando sale limpia.")

    def _reset(self):
        super()._reset()
        self.curve, self.seen, self.played, self.tops, self.level = [], 0.0, [], 0.0, None
        self.top_bpm = 0

    @property
    def HELP(self): return self.HELPS[self.exercise - 1]

    def universe(self):
        return [f"b:{n}" for n in BENDS] + ["v"] + [f"r:{n}" for n in range(len(FIGURES))] + ["s"]

    def options(self):
        return [[self.opt("bend", ("Medio y un tono", "Medio tono", "Un tono", "Tono y medio"))], [], [self.opt("fig", [n for n, _ in FIGURES])], []][self.exercise - 1]

    def begin(self):
        if self.exercise <= 2:
            return self.ask()
        self.q = {"t": self.clock(), "missed": False}
        self.level = self.bpm

    def question(self):
        self.curve, self.tops = [], 0.0
        if self.exercise == 2:
            return {"key": "v", "pos": self.rng.choice(SPOTS)}
        n = self.get("bend", 0, 4)
        key = self.draw([f"b:{k}" for k in ((1, 2) if not n else (n,))])
        up = int(key[2:])
        return {"key": key, "pos": self.rng.choice(BEND_SPOTS[up]), "up": up}

    # ---- pitch exercises
    def frame(self, f0, conf, rms, t):
        if self.exercise > 2 or not self.q:
            return
        base = tr.note_at(*self.q["pos"])
        cents = 1200 * math.log2(f0 / midi_hz(base)) if f0 > 0 else 0.0
        lim = 100 * self.q.get("up", 0) + 150
        if conf < 0.8 or rms < 0.004 or not -150 <= cents <= lim:
            if self.curve and t - self.seen > 0.25:
                self._let_go()
            return
        if not self.curve and abs(cents) > 60:
            return  # the run starts on the unbent note
        self.seen = t
        self.curve.append((t, cents))
        self.tops = max(self.tops, cents)
        if self.exercise == 1:
            if held(self.curve, 100 * self.q["up"], t):
                self.right(f"Afinado: {BENDS[self.q['up']]}")
        elif t - self.curve[0][0] >= 2.3:
            self._vibrato([x for x in self.curve if x[0] >= self.curve[0][0] + 0.3])  # the first moments are the attack

    def _let_go(self):
        """The note died before the goal."""
        curve, self.curve = self.curve, []
        if self.exercise == 1 and self.tops > 40:
            miss = round(self.tops - 100 * self.q["up"])
            self.wrong("Llegaste, pero no se mantuvo" if abs(miss) <= BEND_C else f"Te quedaste {-miss} cents corto" if miss < 0 else f"Te pasaste {miss} cents")
        elif self.exercise == 2 and curve[-1][0] - curve[0][0] > 0.6:
            self.fb = {"kind": "info", "text": "Aguanta la nota dos segundos enteros"}
            self.changed.emit()
        self.tops = 0.0

    def _vibrato(self, curve):
        v = vibrato(curve) or {"hz": 0.0, "width": 0, "even": 0}
        data = f"{str(v['hz']).replace('.', ',')} veces por segundo, {v['width']} cents de ancho, regularidad {v['even']} %"
        why = ("Casi no se mueve" if v["width"] < 20 or not v["hz"] else "Demasiado lento" if v["hz"] < 3 else "Demasiado rápido" if v["hz"] > 8
               else "Poco regular" if v["even"] < 75 else "")
        if not why:
            return self.right(f"Bien: {data}")
        self.curve = []
        self.wrong(f"{why}: {data}")

    # ---- click exercises
    def figure(self):
        return FIGURES[self.get("fig", 0, len(FIGURES))]

    def grid(self):
        """Expected attack times of the run, in seconds on the click's clock."""
        if self.exercise == 3:
            beats = [4 + 4 * b + x for b in range(BARS) for x in self.figure()[1]]
        else:
            beats = [4 + i / PER_BEAT for i in range(len(LADDER))]
        return [self.t0 + b * self.beat_s for b in beats]

    def hit(self, onset):
        if self.exercise == 3 and self.beat_s and onset > self.t0 + 3.4 * self.beat_s:
            self.onsets.append(onset)
            e = min(self.grid(), key=lambda x: abs(x - onset))
            self.offsets.append(round((onset - e) * 1000))
            self.changed.emit()

    def heard(self, midi, onset):
        if self.exercise == 4 and self.beat_s and onset > self.t0 + 3.6 * self.beat_s:
            self.played.append((onset, midi))
            i = min(range(len(LADDER)), key=lambda k: abs(self.grid()[k] - onset))
            self.offsets.append(round((onset - self.grid()[i]) * 1000))
            if midi != tr.note_at(*LADDER[i]):
                self.ring(midi)
            else:
                self.rings = []
            self.changed.emit()

    def beat(self, i):
        end = 4 + (4 * BARS if self.exercise == 3 else len(LADDER) // PER_BEAT)
        if i == end:
            self.later(int(self.scales.lat_ms or 0) + 200, self._rhythm if self.exercise == 3 else self._pass)

    def _rhythm(self):
        want = self.grid()
        got, extra = match(want, self.onsets, min(b - a for a, b in zip(want, want[1:])))
        good = sum(abs(o) * 1000 <= drills.sc.ON_MS for o in got.values())
        share = round(100 * good / (len(want) + extra))
        key = f"r:{self.get('fig', 0, len(FIGURES))}"
        self.record(key, share >= 80, best=self.bpm if share >= 80 else 0)
        off = round(1000 * sum(got.values()) / len(got)) if got else 0
        self.summary = [f"{good} de {len(want)} a tiempo", f"{extra} golpes de más", f"De media {abs(off)} ms {'tarde' if off > 0 else 'pronto'}",
                        f"Mejor: {self.stat[key]['best']} BPM" if self.stat[key]["best"] else "Con 80 % se da por bueno"]
        self.stop()

    def _pass(self):
        """One pass of the ladder is over: faster if clean, slower if not."""
        want = self.grid()
        got, _ = match(want, [t for t, _ in self.played], self.beat_s / PER_BEAT)
        by_time = {round(t, 4): m for t, m in self.played}
        good = sum(abs(o) * 1000 <= drills.sc.ON_MS and by_time.get(round(want[i] + o, 4)) == tr.note_at(*LADDER[i]) for i, o in got.items())
        ok = good >= 0.85 * len(want)
        self.n, self.hits = self.n + 1, self.hits + ok
        if ok:
            self.top_bpm = max(self.top_bpm, self.level)
        self.record("s", ok, best=self.level if ok else 0)
        old, self.level = self.level, max(BPM_MIN, min(BPM_MAX, self.level + (5 if ok else -5)))
        self.meta["bpm"] = self.level
        self.fb = {"kind": "ok" if ok else "wrong", "text": f"{good} de {len(want)} notas a tiempo a {old}. Ahora a {self.level}"}
        self.played, self.offsets, self.rings = [], [], []
        self.click(self.level)
        self.changed.emit()

    def score(self):
        if self.exercise == 4:
            return [f"{self.hits} de {self.n} vueltas limpias", f"Hoy: {self.top_bpm} BPM" if self.top_bpm else "Ninguna limpia todavía", f"Récord: {self.stat.get('s', {}).get('best', 0)} BPM"]
        return super().score()

    # ---- view
    def card(self):
        ex, q = self.exercise, self.q
        if ex == 3:
            return {"title": self.figure()[0], "sub": f"{BARS} compases, después de cuatro clics"}
        if ex == 4:
            return {"title": f"{self.level or self.bpm} BPM", "sub": "Corcheas 5-6-7-8 de la 6ª a la 1ª, después de cuatro clics"}
        if not q:
            return {"title": self.EXERCISES[ex - 1], "sub": ("Pulsa la nota marcada y súbela hasta la de destino", "Pulsa la nota marcada y hazla vibrar")[ex - 1]}
        (s, f), n = q["pos"], NAMES[tr.note_at(*q["pos"]) % 12]
        where = f"{tr.ordinal(s)} cuerda, traste {f}"
        if ex == 2:
            return {"title": f"Vibrato en {n}", "sub": where}
        return {"title": f"{n}  →  {NAMES[(tr.note_at(s, f) + q['up']) % 12]}", "sub": f"{BENDS[q['up']]} · {where}"}

    def chips(self):
        """Rhythm: one cell per attack slot of the bar."""
        if self.exercise != 3:
            return []
        at = self.figure()[1]
        div = 3 if any(abs(x * 3 - round(x * 3)) < 1e-6 and x % 0.25 for x in at) else 4 if any(x % 0.5 for x in at) else 2
        names = {2: ("", "y"), 3: ("", "·", "·"), 4: ("", "e", "y", "a")}[div]
        return [{"text": names[k] or str(b + 1), "on": any(abs(x - b - k / div) < 1e-6 for x in at)} for b in range(4) for k in range(div)]

    def goal(self):
        """Bend dial: {"target", "cents"}; vibrato has no target."""
        return {"target": 100 * self.q["up"] if self.exercise == 1 else 0, "cents": round(self.curve[-1][1]) if self.curve else 0} if self.q and self.exercise <= 2 else {}

    def targets(self):
        out = [{"s": self.q["pos"][0], "f": self.q["pos"][1], "kind": "dot"}] if self.q and self.exercise <= 2 else []
        return out + [{"s": s, "f": f, "kind": "ring"} for s, f in self.rings]

    def marks(self):
        return [{"s": s, "f": f, "kind": "scale", "label": str(f - 4), "root": False, "shared": False} for s, f in LADDER] if self.exercise == 4 else []
