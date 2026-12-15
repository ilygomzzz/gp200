"""Oído (spec 008 B): the app plays, the user answers on the guitar (note, interval, phrase) or with a button (chord quality)."""
import chords
import synth
import trainer as tr
from drills import NAMES, Drill

INTERVALS = {1: "2ª menor", 2: "2ª mayor", 3: "3ª menor", 4: "3ª mayor", 5: "4ª justa", 6: "tritono", 7: "5ª justa", 8: "6ª menor", 9: "6ª mayor",
             10: "7ª menor", 11: "7ª mayor", 12: "octava"}
EASY = (3, 4, 5, 7, 12)
QUALS = (("", "Mayor"), ("m", "Menor"), ("7", "Séptima"), ("m7", "Menor 7"), ("maj7", "Mayor 7"))
TRIES = 3  # a note found within this many tries counts as right


class Ear(Drill):
    ID, NAME = "ear", "Oído"
    HELP = "Escucha, canta la nota por dentro y búscala. Repetir vuelve a tocarla las veces que quieras."
    EXERCISES = ("Encuentra la nota", "Intervalos", "Repite la frase", "Tipo de acorde")

    def _reset(self):
        super()._reset()
        self.i = 0

    def universe(self):
        return [f"n:{p}" for p in range(12)] + [f"i:{i}" for i in INTERVALS] + [f"f:{n}" for n in (3, 4, 5)] + [f"q:{q}" for q, _ in QUALS]

    def options(self):
        return [[self.opt("notes", ("Naturales", "Todas"))], [self.opt("ints", ("Básicos", "Todos"))], [self.opt("len", ("3 notas", "4 notas", "5 notas"))],
                [self.opt("quals", ("Mayor / menor", "Más séptima", "Los cinco"))]][self.exercise - 1]

    def question(self):
        self.i = 0
        ex, rnd = self.exercise, self.rng
        if ex == 1:
            key = self.draw([f"n:{p}" for p in (range(12) if self.get("notes", 0, 2) else sorted(tr.NATURAL))])
            pc = int(key[2:])
            q = {"key": key, "midis": [rnd.choice([m for m in range(48, 72) if m % 12 == pc])], "tries": 0}
        elif ex == 2:
            key = self.draw([f"i:{i}" for i in (INTERVALS if self.get("ints", 0, 2) else EASY)])
            low = rnd.randint(45, 62)
            q = {"key": key, "midis": [low, low + int(key[2:])]}
        elif ex == 3:
            n, root = 3 + self.get("len", 0, 3), rnd.randint(45, 57)
            scale = [root + o for o in (0, 3, 5, 7, 10, 12, 15)]  # minor pentatonic
            at, midis = rnd.choice((0, 2, 3, 5)), []
            for _ in range(n):
                midis.append(scale[at])
                at = rnd.choice([x for x in (at - 2, at - 1, at + 1, at + 2) if 0 <= x < len(scale)])
            q = {"key": f"f:{n}", "midis": midis}
        else:
            qual = self.draw([f"q:{k}" for k, _ in self._quals()])[2:]
            root, shape = rnd.randrange(12), None
            shape = [52 + (root - 4) % 12 + o for o in chords.QUAL[qual][0]]
            q = {"key": f"q:{qual}", "midis": shape + [shape[0] + 12], "root": root, "qual": qual}
        self.later(250, self.sound)
        return q

    def sound(self):
        q = self.q
        if not q:
            return
        if self.exercise == 4:
            ev, total = synth.strum(q["midis"], 0.0, 1.8, 0.7), 1.9
        else:
            step = 0.75 if self.exercise == 2 else 0.5
            ev, total = [(k * step, m, 0.7 if k < len(q["midis"]) - 1 else 1.0, 0.8) for k, m in enumerate(q["midis"])], step * (len(q["midis"]) - 1) + 1.0
        self.player.play(synth.render(ev, total))

    def actions(self):
        return [{"id": "again", "label": "Repetir (R)"}] if self.running else []

    def act(self, name):
        if name == "again" and self.running and not self.wait:
            self.i = 0
            self.sound()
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
        self.wrong(f"No es {qs[i][1].lower()}. Escúchalo otra vez")
        self.sound()

    def heard(self, midi, onset):
        q = self.q
        if self.exercise == 4 or not q or onset < q["t"]:
            return
        name = NAMES[midi % 12]
        if self.exercise == 1:
            want = q["midis"][0]
            if midi % 12 == want % 12:
                self.judged.emit(midi)
                return self.right(f"Es {name}" + ("" if midi == want else ", en otra octava"))
            self.ring(midi)
            q["tries"] += 1
            text = f"{name} no es: busca más {'agudo' if want > midi else 'grave'}"
            if q["tries"] >= TRIES:
                return self.wrong(text)
            self.fb = {"kind": "wrong", "text": text}
            return self.changed.emit()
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
            return self.wrong(f"Eso es una {INTERVALS[gap]}" if gap in INTERVALS and gap not in (6, 12) else f"Eso es {'un tritono' if gap == 6 else 'la octava' if gap == 12 else name}")
        self.wrong(f"{name} no: la nota {self.i + 1} va más {'aguda' if want[self.i] > midi else 'grave'}. Empieza otra vez")
        self.i = 0
        self.changed.emit()

    # ---- view
    def card(self):
        if not self.q:
            return {"title": self.EXERCISES[self.exercise - 1], "sub": ("La app toca una nota y tú la buscas", "Se dan dos notas: la primera se ve, la segunda la encuentras tú",
                                                                       "La app toca una frase corta y tú la repites", "La app rasguea un acorde y tú dices de qué tipo es")[self.exercise - 1]}
        first = NAMES[self.q["midis"][0] % 12]
        if self.wait:
            return {"title": self.fb["text"], "sub": ""}
        return {"title": ("¿Qué nota es?", f"Desde {first}, toca la segunda nota", f"Repite la frase: empieza en {first}", "¿De qué tipo es?")[self.exercise - 1],
                "sub": f"{self.i} de {len(self.q['midis'])}" if self.exercise == 3 else ""}

    def targets(self):
        out = []
        if self.q and self.exercise in (2, 3):
            m = self.q["midis"][0]
            out = [{"s": s, "f": f, "kind": "dot"} for s in range(1, 7) for f in range(13) if tr.note_at(s, f) == m]
        return out + [{"s": s, "f": f, "kind": "ring"} for s, f in self.rings]
