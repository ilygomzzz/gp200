"""Transformar (spec 009): from one chord to the next. Every change adds exactly one note the first chord lacks, so one rule explains it.
Exercises: strum the changed chord, play only the new note, build it note by note, name it; last tab = explanation."""
import chords
import drills
import scales as sc
import synth
import trainer as tr
from drills import Drill

# quality -> (suffix, degrees, name)
QUAL = {"": ("", "1 3 5", "mayor"), "m": ("m", "1 ♭3 5", "menor"), "sus2": ("sus2", "1 2 5", "sus2"), "sus4": ("sus4", "1 4 5", "sus4"),
        "6": ("6", "1 3 5 6", "sexta"), "7": ("7", "1 3 5 ♭7", "séptima"), "maj7": ("maj7", "1 3 5 7", "séptima mayor"), "m7": ("m7", "1 ♭3 5 ♭7", "menor séptima"),
        "add9": ("add9", "1 3 5 9", "novena añadida"), "9": ("9", "1 3 5 ♭7 9", "novena"), "maj9": ("maj9", "1 3 5 7 9", "novena mayor"),
        "m9": ("m9", "1 ♭3 5 ♭7 9", "menor novena"), "7#9": ("7♯9", "1 3 5 ♭7 ♯9", "séptima con 9ª aumentada"), "7b9": ("7♭9", "1 3 5 ♭7 ♭9", "séptima con 9ª menor"),
        "dim": ("dim", "1 ♭3 ♭5", "disminuido"), "aug": ("aug", "1 3 ♯5", "aumentado"), "7#5": ("7♯5", "1 3 ♯5 ♭7", "séptima con 5ª aumentada"),
        "m7b5": ("m7♭5", "1 ♭3 ♭5 ♭7", "semidisminuido"), "dim7": ("dim7", "1 ♭3 ♭5 ♭♭7", "disminuido con séptima")}
# id -> (from, to, order, rule, what it is for)
CHANGES = {
    "m": ("", "m", "Hazlo menor", "Baja la 3ª un traste.", "Suena más triste u oscuro."),
    "M": ("m", "", "Hazlo mayor", "Sube la ♭3 un traste.", "Suena más abierto y alegre."),
    "sus2": ("", "sus2", "Hazlo sus2", "Quita la 3ª y pon la 2ª, dos trastes más abajo.", "Sin 3ª no es mayor ni menor: queda abierto."),
    "sus4": ("", "sus4", "Hazlo sus4", "Quita la 3ª y pon la 4ª, un traste más arriba.", "Crea tensión y pide volver al acorde mayor."),
    "7": ("", "7", "Ponle la séptima (7)", "Añade la ♭7: está dos trastes por debajo de la raíz.", "Es el sonido del blues, y empuja hacia el acorde siguiente."),
    "maj7": ("", "maj7", "Ponle la séptima mayor (maj7)", "Añade la 7ª mayor: está un traste por debajo de la raíz.", "Suena suave. A veces la llaman «7 aumentada», pero se escribe maj7."),
    "m7": ("m", "m7", "Ponle la séptima (m7)", "Añade la ♭7 al menor: dos trastes por debajo de la raíz.", "Un menor más blando, típico de funk y soul."),
    "6": ("", "6", "Ponle la sexta (6)", "Añade la 6ª: está dos trastes por encima de la 5ª.", "Color clásico, de swing y rockabilly."),
    "add9": ("", "add9", "Añádele la novena (add9)", "Añade la 9ª, que es la 2ª: dos trastes por encima de la raíz. Sin séptima.", "Da brillo a un acorde mayor normal, muy de pop."),
    "9": ("7", "9", "Ponle la novena (9)", "Al acorde 7 le añades la 9ª: dos trastes por encima de la raíz.", "Funk y blues. «9» a secas siempre lleva la ♭7."),
    "maj9": ("maj7", "maj9", "Ponle la novena (maj9)", "Al maj7 le añades la 9ª: dos trastes por encima de la raíz.", "Un maj7 aún más abierto."),
    "m9": ("m7", "m9", "Ponle la novena (m9)", "Al m7 le añades la 9ª: dos trastes por encima de la raíz.", "Neo soul y baladas."),
    "7#9": ("7", "7#9", "Ponle la novena aumentada (7♯9)", "Al acorde 7 le añades la ♯9: tres trastes por encima de la raíz.", "El «acorde Hendrix»: mayor y menor a la vez."),
    "7b9": ("7", "7b9", "Ponle la novena menor (7♭9)", "Al acorde 7 le añades la ♭9: un traste por encima de la raíz.", "Mucha tensión: suele resolver en un menor."),
    "dim": ("m", "dim", "Hazlo disminuido", "Al menor le bajas la 5ª un traste.", "Inestable: sirve de paso entre dos acordes."),
    "aug": ("", "aug", "Hazlo aumentado", "Sube la 5ª un traste.", "Inestable: sube hacia el acorde siguiente."),
    "7#5": ("7", "7#5", "Auméntale la quinta (7♯5)", "En el acorde 7, sube la 5ª un traste.", "Un 7 con más tensión. También se llama 7 aumentado."),
    "m7b5": ("m7", "m7b5", "Hazlo semidisminuido (m7♭5)", "Al m7 le bajas la 5ª un traste.", "Es el segundo acorde de las tonalidades menores."),
    "dim7": ("m7b5", "dim7", "Hazlo disminuido con séptima (dim7)", "Al m7♭5 le bajas la séptima un traste más.", "Se repite igual cada tres trastes."),
}
SETS = (("Básicos", ("m", "M", "sus2", "sus4")), ("Séptimas", ("7", "maj7", "m7", "6")), ("Novenas", ("add9", "9", "maj9", "m9", "7#9", "7b9")),
        ("Alterados", ("dim", "aug", "7#5", "m7b5", "dim7")), ("Todos", tuple(CHANGES)))
X = None
# root string -> quality -> frets of strings 6..1 counted from the root's fret
SHAPES = {
    6: {"": (0, 2, 2, 1, 0, 0), "m": (0, 2, 2, 0, 0, 0), "7": (0, 2, 0, 1, 0, 0), "maj7": (0, 2, 1, 1, 0, 0), "m7": (0, 2, 0, 0, 0, 0), "sus4": (0, 2, 2, 2, 0, 0),
        "6": (0, 2, 2, 1, 2, 0), "add9": (0, 2, 2, 1, 0, 2), "9": (0, 2, 0, 1, 0, 2), "m7b5": (0, X, 0, 0, -1, X), "aug": (0, 3, 2, 1, 1, 0)},
    5: {"": (X, 0, 2, 2, 2, 0), "m": (X, 0, 2, 2, 1, 0), "7": (X, 0, 2, 0, 2, 0), "maj7": (X, 0, 2, 1, 2, 0), "m7": (X, 0, 2, 0, 1, 0), "sus2": (X, 0, 2, 2, 0, 0),
        "sus4": (X, 0, 2, 2, 3, 0), "6": (X, 0, 2, 2, 2, 2), "add9": (X, 0, 2, 4, 2, 0), "9": (X, 0, -1, 0, 0, 0), "maj9": (X, 0, -1, 1, 0, X), "m9": (X, 0, -2, 0, 0, 0),
        "7#9": (X, 0, -1, 0, 1, X), "7b9": (X, 0, -1, 0, -1, X), "dim": (X, 0, 1, 2, 1, X), "aug": (X, 0, 3, 2, 2, X), "7#5": (X, 0, 3, 0, 2, X),
        "m7b5": (X, 0, 1, 0, 1, X), "dim7": (X, 0, 1, -1, 1, X)},
    4: {"": (X, X, 0, 2, 3, 2), "m": (X, X, 0, 2, 3, 1), "7": (X, X, 0, 2, 1, 2), "maj7": (X, X, 0, 2, 2, 2), "m7": (X, X, 0, 2, 1, 1), "sus2": (X, X, 0, 2, 3, 0),
        "sus4": (X, X, 0, 2, 3, 3), "6": (X, X, 0, 2, 0, 2), "dim": (X, X, 0, 1, 3, 1), "aug": (X, X, 0, 3, 3, 2), "m7b5": (X, X, 0, 1, 1, 1), "dim7": (X, X, 0, 1, 0, 1)},
}
SEMIS = (0, 2, 4, 5, 7, 9, 11)  # major scale


def degrees(qual): return QUAL[qual][1].split()


def semis(deg):
    """"♭3" -> 3 semitones above the root, inside one octave."""
    return (SEMIS[(int(deg.lstrip("♭♯")) - 1) % 7] + deg.count("♯") - deg.count("♭")) % 12


def pcs_of(root, qual): return [(root + semis(d)) % 12 for d in degrees(qual)]


def spell(root, deg):
    """Name of a degree: the ♯9 of Do is Re#, its ♭3 is Mib."""
    i = (sc.SOLF.index(drills.root_name(root).rstrip("#b")) + int(deg.lstrip("♭♯")) - 1) % 7
    return sc.SOLF[i] + sc._acc((root + semis(deg)) % 12 - sc.NATPC[i])


def name(root, qual): return drills.root_name(root) + QUAL[qual][0]


def shape(root, qual, string, up=0):
    """chords.Chord with its root on `string` (`up` = 12 for the octave), or None if it does not fit on the neck."""
    rel = SHAPES[string].get(qual)
    fret = (root - tr.TUNING[string - 1]) % 12 + up
    if rel is None:
        return None
    frets = tuple(None if f is None else f + fret for f in rel)
    used = [f for f in frets if f is not None]
    return chords.Chord("", root, qual, frets) if min(used) >= 0 and max(used) <= 15 else None


def both(cid, root, string):
    """The two shapes of a change in the same place of the neck, the lowest that fits; None if there is none."""
    for up in (0, 12):
        ab = [shape(root, q, string, up) for q in CHANGES[cid][:2]]
        if all(ab):
            return ab


def pairs(cid, root=None):
    """[(root, string)] where both chords of a change can be played on the same strings."""
    return [(r, s) for r in (range(12) if root is None else (root,)) for s in SHAPES if both(cid, r, s)]


def new_degree(cid):
    a, b = CHANGES[cid][:2]
    have = {semis(d) for d in degrees(a)}
    return next(d for d in degrees(b) if semis(d) not in have)


def judge(st, root, qual):
    """Strum -> (ok, why not). In chords of four notes or more the natural 5th may be left out."""
    pcs = set(pcs_of(root, qual))
    names = {(root + semis(d)) % 12: spell(root, d) for d in degrees(qual)}
    call = lambda p: names.get(p) or drills.note_in(root, p)  # noqa: E731
    ok, why = chords.verdict(st, pcs, call)
    if not ok and len(pcs) > 3 and "5" in degrees(qual):
        ok = chords.verdict(st, pcs - {(root + 7) % 12}, call)[0]
    return ok, "" if ok else why


class Build(Drill):
    ID, NAME = "build", "Transformar"
    EXERCISES = ("Cambia el acorde", "La nota nueva", "Nota a nota", "Ponle nombre", "Explicación")
    READ, NEXT_MS = 5, 1800  # long enough to look at the answer
    HELPS = ("Rasguea el acorde ya cambiado, en la postura que quieras. Si no sabes, pulsa «No sé hacerlo».", "Toca solo la nota que el primer acorde no tenía, en cualquier cuerda.",
             "Toca las notas del acorde de una en una, empezando por la raíz. Vale cualquier octava.", "Mira la postura, escúchala y di qué acorde es.",
             "La nota nueva lleva un aro. Los puntos pequeños son las notas que ya no se tocan.")

    @property
    def HELP(self): return self.HELPS[self.exercise - 1]

    def _reset(self):
        super()._reset()
        self.i = 0

    def universe(self): return [f"c:{c}" for c in CHANGES]

    def options(self):
        if self.reading:
            return [self.opt("change", [f"{name(0, a)} → {name(0, b)}" for a, b, *_ in CHANGES.values()]), self.opt("root", drills.NAMES), self.opt("label", ("Notas", "Grados"))]
        return [self.opt("set", [n for n, _ in SETS])]

    @property
    def wants_chords(self): return self.exercise == 1

    # ---- question
    def _pair(self, cid, root, string):
        a, b = CHANGES[cid][:2]
        ca, cb = both(cid, root, string)
        return {"key": f"c:{cid}", "cid": cid, "root": root, "from": a, "to": b, "a": ca, "b": cb, "told": False}

    def question(self):
        self.i = 0
        ids = SETS[self.get("set", 0, len(SETS))][1]
        cid = self.draw([f"c:{c}" for c in ids])[2:]
        q = self._pair(cid, *self.rng.choice([p for p in pairs(cid) if p[0] != 1]))  # Do# chords are full of Mi# and Si#
        if self.exercise == 4:
            others = sorted({x for c in ids for x in CHANGES[c][:2]} - {q["to"]})
            q["opts"] = self.rng.sample(others, min(3, len(others))) + [q["to"]]
            self.rng.shuffle(q["opts"])
            self.later(250, self.sound)
        return q

    def topic(self):
        """What the explanation tab shows."""
        cid = list(CHANGES)[self.get("change", 0, len(CHANGES))]
        root = self.get("root", 0, 12)
        at = min(pairs(cid, root), key=lambda p: max(f for f in both(cid, *p)[1].frets if f is not None))
        return self._pair(cid, *at)

    def sound(self, both=False):
        q = self.topic() if self.reading else self.q
        if q:
            seq = [q["a"], q["b"]] if both else [q["b"]] if self.exercise == 4 else [q["a"]]
            self.player.play(synth.render([e for k, c in enumerate(seq) for e in synth.strum(c.midis, 1.8 * k, 1.7, 0.7)], 1.8 * len(seq)))

    def actions(self):
        if self.reading:
            return [{"id": "again", "label": "Escuchar los dos (R)"}]
        if not self.running:
            return []
        return [{"id": "again", "label": "Escuchar (R)"}] + ([] if self.q and self.q["told"] else [{"id": "hint", "label": "No sé hacerlo (H)"}])

    def act(self, what):
        if self.reading:
            return self.sound(True) if what == "again" else None
        if not self.running or self.wait or not self.q:
            return
        if what == "again":
            self.sound(self.q["told"] and self.exercise != 4)
        elif what == "hint" and not self.q["told"]:
            self.q["told"] = True
            self.wrong("")  # told answers come back later
            self.fb = {"kind": "info", "text": "Ahora hazlo tú"}
            self.changed.emit()
            self.sound(self.exercise != 4)

    # ---- judging
    def strummed(self, st, onset):
        q = self.q
        if self.exercise != 1 or not q or self.player.sounding or onset < q["t"] - 0.05:
            return
        ok, why = judge(st, q["root"], q["to"])
        if ok:
            return self.right(f"{name(q['root'], q['to'])}: eso es")
        self.wrong(f"Ese es {name(q['root'], q['from'])}, el de partida: falta el cambio" if judge(st, q["root"], q["from"])[0] else why)

    def heard(self, midi, onset):
        q = self.q
        if self.exercise not in (2, 3) or not q or onset < q["t"]:
            return
        pc, root = midi % 12, q["root"]
        if self.exercise == 2:
            deg = new_degree(q["cid"])
            if pc == (root + semis(deg)) % 12:
                self.judged.emit(midi)
                return self.right(f"{spell(root, deg)}, la {deg}")
            self.ring(midi)
            old = next((d for d in degrees(q["from"]) if (root + semis(d)) % 12 == pc), None)
            return self.wrong(f"{spell(root, old)} ya estaba: es la {old}" if old else f"{drills.note_in(root, pc)} no es. Busca la {deg}")
        want = pcs_of(root, q["to"])
        if pc == want[self.i]:
            self.i, self.rings = self.i + 1, []
            self.judged.emit(midi)
            return self.right(f"{name(root, q['to'])} completo") if self.i == len(want) else self.changed.emit()
        if self.i and pc == want[self.i - 1]:
            return  # the same string ringing on
        self.ring(midi)
        self.wrong(f"{drills.note_in(root, pc)} no: ahora toca la {degrees(q['to'])[self.i]}")

    def choices(self):
        return [name(self.q["root"], o) for o in self.q["opts"]] if self.exercise == 4 and self.running and self.q else []

    def answer(self, i):
        q = self.q
        if self.exercise != 4 or not q or self.wait or not 0 <= i < len(q["opts"]):
            return
        o = q["opts"][i]
        if o == q["to"]:
            return self.right(f"{name(q['root'], o)}: {QUAL[o][2]}")
        missing = next((d for d in degrees(o) if semis(d) not in {semis(x) for x in degrees(q["to"])}), None)
        self.wrong(f"No: {name(q['root'], o)} tendría {spell(q['root'], missing)} ({missing})" if missing else f"No: aquí hay más notas que en {name(q['root'], o)}")

    # ---- view
    def open_(self):
        """The answer may be seen."""
        return self.reading or bool(self.q and (self.q["told"] or self.wait))

    def card(self):
        if self.reading:
            q = self.topic()
            return {"title": f"{name(q['root'], q['from'])}  →  {name(q['root'], q['to'])}", "sub": f"{CHANGES[q['cid']][2]} · acorde {QUAL[q['to']][2]}"}
        q = self.q
        if not q:
            return {"title": self.EXERCISES[self.exercise - 1], "sub": ("Te doy un acorde y tú tocas el que sale al cambiarlo", "¿Qué nota hay que meter para cambiar el acorde?",
                                                                       "Monta el acorde de memoria, nota a nota", "Te enseño una postura y dices qué acorde es")[self.exercise - 1]}
        if self.wait:
            return {"title": self.fb["text"], "sub": ""}
        a, b, do = name(q["root"], q["from"]), name(q["root"], q["to"]), CHANGES[q["cid"]][2]
        title = (f"{a}: {do[0].lower()}{do[1:]}", f"{a}  →  {b}: toca la nota nueva", f"Monta {b}", "¿Qué acorde es?")[self.exercise - 1]
        return {"title": title, "sub": f"{self.i} de {len(degrees(q['to']))} notas" if self.exercise == 3 and not q["told"] else ""}

    def body(self):
        if self.reading:
            return " ".join(CHANGES[self.topic()["cid"]][3:])
        return CHANGES[self.q["cid"]][3] if self.q and self.q["told"] and self.exercise != 4 and not self.wait else ""

    def chips(self):
        q = self.topic() if self.reading else self.q
        if not q:
            return []
        qual = q["to"] if self.open_() or self.exercise == 3 else q["from"]
        if self.exercise == 4 and not self.open_():
            return []
        degs, new = degrees(qual), new_degree(q["cid"])
        if self.exercise == 3 and not self.open_():
            degs = degs[:self.i]
        return [{"text": f"{spell(q['root'], d)} {d}", "on": d == new and qual == q["to"]} for d in degs]

    def marks(self):
        q = self.topic() if self.reading else self.q
        if not q or (self.exercise == 3 and not self.open_()):
            return []
        c = q["b"] if self.open_() or self.exercise == 4 else q["a"]
        degs = {semis(d): d for d in degrees(c.qual)}
        new = semis(new_degree(q["cid"])) if self.open_() else None
        by_deg = self.reading and self.get("label", 0, 2)

        def mark(s, f, kind=None):
            d = (tr.note_at(s, f) - q["root"]) % 12
            return {"s": s, "f": f, "kind": kind or ("root" if d == 0 else "scale"), "root": d == 0, "shared": kind is None and d == new,
                    "label": "" if kind else degs[d] if by_deg else spell(q["root"], degs[d])}
        gone = [p for p in q["a"].notes if p not in c.notes] if self.reading else []
        return [mark(*p) for p in c.notes] + [mark(*p, "out") for p in gone]

    def targets(self):
        return [{"s": s, "f": f, "kind": "ring"} for s, f in self.rings]
