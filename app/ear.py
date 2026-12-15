"""Oído (spec 008 B): the app plays, the user answers on the guitar (note, interval, phrase) or with a button (chord quality)."""
import chords
import synth
import trainer as tr
from drills import NAMES, Drill

INTERVALS = {1: "2ª menor", 2: "2ª mayor", 3: "3ª menor", 4: "3ª mayor", 5: "4ª justa", 6: "tritono", 7: "5ª justa", 8: "6ª menor", 9: "6ª mayor",
             10: "7ª menor", 11: "7ª mayor", 12: "octava"}
INT_SETS = ((5, 7, 12), (3, 4, 5, 7, 12), tuple(INTERVALS))
DO = 60  # the reference of "Encuentra la nota"
NOTE_SETS = ((0, 4, 7), (0, 2, 4, 5, 7), tuple(sorted(tr.NATURAL)), tuple(range(12)))
NOTE_S = 0.9  # seconds per note
QUALS = (("", "Mayor"), ("m", "Menor"), ("7", "Séptima"), ("m7", "Menor 7"), ("maj7", "Mayor 7"))


def near(midi, fret):
    """The position of `midi` closest to a fret, so every candidate stays under one hand."""
    return min(((s, midi - tr.note_at(s, 0)) for s in range(1, 7) if 0 <= midi - tr.note_at(s, 0) <= 15), key=lambda p: (abs(p[1] - fret), p[0]))


class Ear(Drill):
    ID, NAME = "ear", "Oído"
    HELP = "La respuesta es una de las notas marcadas. Si fallas, oyes lo que has tocado y luego lo que buscas. Pista (H) descarta opciones."
    EXERCISES = ("Encuentra la nota", "Intervalos", "Repite la frase", "Tipo de acorde")

    def _reset(self):
        super()._reset()
        self.i = 0

    def universe(self):
        return [f"n:{p}" for p in range(12)] + [f"i:{i}" for i in INTERVALS] + [f"f:{n}" for n in (2, 3, 4, 5)] + [f"q:{q}" for q, _ in QUALS]

    def options(self):
        return [[self.opt("nset", ("Do Mi Sol", "Do a Sol", "Naturales", "Las 12"))], [self.opt("iset", ("4ª, 5ª y octava", "Básicos", "Todos"))],
                [self.opt("plen", ("2 notas", "3 notas", "4 notas", "5 notas"))], [self.opt("quals", ("Mayor / menor", "Más séptima", "Los cinco"))]][self.exercise - 1]

    def question(self):
        """q["midis"] = what to answer (after the given first note in Intervalos); q["cand"] = the notes marked on the neck round q["fret"]."""
        self.i = 0
        ex, rnd = self.exercise, self.rng
        if ex == 1:
            notes = NOTE_SETS[self.get("nset", 0, 4)]
            key = self.draw([f"n:{p}" for p in notes])
            q = {"key": key, "midis": [DO + int(key[2:])], "cand": [DO + p for p in notes], "fret": 6}
        elif ex == 2:
            ints = INT_SETS[self.get("iset", 0, 3)]
            key = self.draw([f"i:{i}" for i in ints])
            low = rnd.randint(50, 58)  # string 5 or 4, frets 3-8: high enough to hear the pitch clearly
            q = {"key": key, "midis": [low, low + int(key[2:])], "cand": [low + i for i in ints], "fret": near(low, 5)[1]}
        elif ex == 3:
            n, root = 2 + self.get("plen", 0, 4), rnd.randint(50, 54)
            scale = [root + o for o in (0, 3, 5, 7, 10, 12, 15)]  # minor pentatonic
            at, midis = rnd.choice((0, 2, 3, 5)), []
            for _ in range(n):
                midis.append(scale[at])
                at = rnd.choice([x for x in (at - 2, at - 1, at + 1, at + 2) if 0 <= x < len(scale)])
            q = {"key": f"f:{n}", "midis": midis, "cand": scale, "fret": root - 45}
        else:
            qual = self.draw([f"q:{k}" for k, _ in self._quals()])[2:]
            q = {"key": f"q:{qual}", "root": rnd.randrange(12), "qual": qual}
            q["midis"] = self._shape(q["root"], qual)
        self.later(250, self.sound)
        return q

    @staticmethod
    def _shape(root, qual):
        low = 52 + (root - 4) % 12
        return [low + o for o in chords.QUAL[qual][0]] + [low + 12]

    def sound(self, instead=None):
        """Plays the question; `instead` = the wrong answer (midi or quality), heard first so both can be compared."""
        q = self.q
        if not q:
            return
        if self.exercise == 4:
            chs = ([self._shape(q["root"], instead)] if instead is not None else []) + [q["midis"]]
            ev = [e for k, c in enumerate(chs) for e in synth.strum(c, 2.2 * k, 2.0, 0.7)]
            return self.player.play(synth.render(ev, 2.2 * len(chs)))
        if self.exercise == 1:
            seq = [DO if instead is None else instead, *q["midis"]]
        elif self.exercise == 2 and instead is not None:
            seq = [q["midis"][0], instead, *q["midis"]]
        else:
            seq = q["midis"]
        self.player.play(synth.render([(k * NOTE_S, m, NOTE_S + 0.2, 0.8) for k, m in enumerate(seq)], NOTE_S * len(seq) + 0.3))

    def actions(self):
        if not self.running:
            return []
        return [{"id": "again", "label": "Repetir (R)"}] + ([{"id": "hint", "label": "Pista (H)"}] if self.exercise < 4 else [])

    def act(self, name):
        if not self.running or self.wait or not self.q:
            return
        if name == "again":
            self.i = 0
            self.sound()
        elif name == "hint" and self.exercise < 4:
            q = self.q
            want = q["midis"][1 if self.exercise == 2 else self.i]
            others = [m for m in q["cand"] if m != want]
            q["show"] = [want] + ([self.rng.choice(others)] if self.exercise < 3 else [])
            return self.wrong("Es una de estas dos" if self.exercise < 3 else "La siguiente es la marcada")  # a hinted answer comes back later
        self.changed.emit()

    # ---- answers
    def _quals(self):
        return QUALS[:(2, 3, 5)[self.get("quals", 0, 3)]]

    def choices(self):
        return [n for _, n in self._quals()] if self.exercise == 4 and self.running else []

    def answer(self, i):
        qs = self._quals()
        if self.exercise != 4 or not self.q or self.wait or not 0 <= i < len(qs):
            return
        if qs[i][0] == self.q["qual"]:
            return self.right(f"Bien: {NAMES[self.q['root']]} {qs[i][1].lower()}")
        self.wrong(f"No es {qs[i][1].lower()}. Oyes ese y luego el que buscas")
        self.sound(qs[i][0])

    def heard(self, midi, onset):
        q = self.q
        if self.exercise == 4 or not q or onset < q["t"]:
            return
        if self.exercise == 3:
            q.pop("show", None)  # the hint was for this note only
        name = NAMES[midi % 12]
        if self.exercise == 1:
            want = q["midis"][0]
            if midi % 12 == want % 12:
                self.judged.emit(midi)
                return self.right(f"Es {name}" + ("" if midi == want else ", en otra octava"))
            self.ring(midi)
            self.wrong(f"{name} no es: la que buscas es más {'aguda' if want > midi else 'grave'}")
            return self.sound(midi)
        want = q["midis"][1:] if self.exercise == 2 else q["midis"]
        if self.exercise == 2 and midi == q["midis"][0]:
            return  # playing the given note first is part of finding the interval
        if midi == want[self.i]:
            self.i, self.rings = self.i + 1, []
            self.judged.emit(midi)
            if self.i == len(want):
                return self.right(f"Bien: {INTERVALS[want[0] - q['midis'][0]]}" if self.exercise == 2 else "Frase completa")
            return self.changed.emit()
        if self.exercise == 3 and self.i and midi == want[self.i - 1]:
            return  # the same string ringing on
        self.ring(midi)
        if self.exercise == 2:
            gap = midi - q["midis"][0]
            self.wrong(f"Eso es {'un tritono' if gap == 6 else 'la octava' if gap == 12 else 'una ' + INTERVALS[gap]}" if gap in INTERVALS else f"Eso es {name}, y buscas una más {'aguda' if want[0] > midi else 'grave'}")
            return self.sound(midi)
        self.wrong(f"{name} no: la nota {self.i + 1} va más {'aguda' if want[self.i] > midi else 'grave'}. Empieza otra vez")
        self.i = 0
        self.sound()
        self.changed.emit()

    # ---- view
    def card(self):
        if not self.q:
            return {"title": self.EXERCISES[self.exercise - 1], "sub": ("Suena un Do y luego otra nota: encuéntrala", "Se dan dos notas: la primera se ve, la segunda la encuentras tú",
                                                                       "La app toca una frase corta y tú la repites", "La app rasguea un acorde y tú dices de qué tipo es")[self.exercise - 1]}
        first = NAMES[self.q["midis"][0] % 12]
        if self.wait:
            return {"title": self.fb["text"], "sub": ""}
        return {"title": ("Primero suena Do. ¿Cuál es la segunda?", f"Desde {first}, toca la segunda nota", f"Repite la frase: empieza en {first}", "¿De qué tipo es?")[self.exercise - 1],
                "sub": f"{self.i} de {len(self.q['midis'])}" if self.exercise == 3 else ""}

    def marks(self):
        q = self.q
        if not q or "cand" not in q:
            return []
        first = DO if self.exercise == 1 else q["midis"][0]
        return [{"s": s, "f": f, "kind": "root" if m == first else "scale", "label": NAMES[m % 12], "root": m == first, "shared": False}
                for m in sorted({*q.get("show", q["cand"]), first}) for s, f in [near(m, q["fret"])]]

    def targets(self):
        return [{"s": s, "f": f, "kind": "ring"} for s, f in self.rings]
