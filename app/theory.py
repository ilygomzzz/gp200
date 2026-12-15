"""Teoría (spec 009): what chord changes rest on. Find an interval, name it, play a key's notes, know the chords of a key; last tab = explanation."""
import drills
import scales as sc
import synth
import trainer as tr
from drills import NAMES, Drill
from ear import INTERVALS

DEG = {1: "♭2", 2: "2", 3: "♭3", 4: "3", 5: "4", 6: "♭5", 7: "5", 8: "♭6", 9: "6", 10: "♭7", 11: "7", 12: "8"}
USE = {1: "La distancia más corta: un traste.", 2: "Dos trastes. Es la misma nota que la 9ª.", 3: "Hace menor un acorde.", 4: "Hace mayor un acorde.", 5: "Es la nota de los acordes sus4.",
       6: "La nota azul del blues, y la 5ª de los acordes disminuidos.", 7: "Con la raíz forma la quinta de rock.", 8: "Es la misma nota que la 5ª aumentada.", 9: "La nota que se añade en los acordes 6.",
       10: "La séptima de los acordes 7 y m7.", 11: "La séptima de los acordes maj7.", 12: "La misma nota, más aguda."}
INT_SETS = (("3ª, 4ª y 5ª", (3, 4, 5, 7)), ("6ª y 7ª", (8, 9, 10, 11)), ("Todos", tuple(range(1, 12))))
FLAT = {"maj": {5, 10, 3, 8, 1}, "min": {2, 7, 0, 5, 10, 3}}  # keys written with flats
MODE = {"maj": "mayor", "min": "menor"}
STEPS = {"maj": "tono, tono, semitono, tono, tono, tono, semitono", "min": "tono, semitono, tono, tono, semitono, tono, tono"}
QUALS = {"maj": ("", "m", "m", "", "", "m", "dim"), "min": ("m", "dim", "", "m", "m", "", "")}
ROMAN = ("I", "II", "III", "IV", "V", "VI", "VII")
KEY_SETS = (("Mayores fáciles", "maj", (0, 7, 2, 5)), ("Menores fáciles", "min", (9, 4, 2, 11)), ("Todas las mayores", "maj", tuple(range(12))), ("Todas las menores", "min", tuple(range(12))))
TOPICS = [f"{n[0].upper()}{n[1:]}" for n in INTERVALS.values()] + ["Escala mayor", "Escala menor", "Acordes de una tonalidad mayor", "Acordes de una tonalidad menor", "Relativo menor"]


def key_notes(root, mode): return [n for n, _ in sc.spell(root, root in FLAT[mode], mode)]


def key_chords(root, mode): return [n + (" dim" if q == "dim" else q) for n, q in zip(key_notes(root, mode), QUALS[mode])]


def partner(s, f, n):
    """Where the note n semitones above (string, fret) is easiest to reach: same string, next one or the one after."""
    to = s - (0 if n <= 2 else 1 if n <= 8 else 2)
    return (to, tr.note_at(s, f) + n - tr.note_at(to, 0)) if to >= 1 else None


def where(n):
    """The same, in words."""
    if n <= 2:
        return f"En la misma cuerda, {n} {'traste' if n == 1 else 'trastes'} más arriba."
    strings, k = (1, n - 5) if n <= 8 else (2, n - 10)
    frets = "en el mismo traste" if k == 0 else f"{abs(k)} {'traste' if abs(k) == 1 else 'trastes'} más {'arriba' if k > 0 else 'abajo'}"
    return f"{'Una cuerda' if strings == 1 else 'Dos cuerdas'} más fina{'s' if strings == 2 else ''}, {frets}. Si pasas de la 3ª a la 2ª cuerda, suma un traste."


def the(n): return f"{'el' if n == 6 else 'la'} {INTERVALS[n]}"


class Theory(Drill):
    ID, NAME = "theory", "Teoría"
    EXERCISES = ("Toca el intervalo", "¿Qué intervalo es?", "Notas de la tonalidad", "Acordes de la tonalidad", "Explicación")
    READ, NEXT_MS = 5, 1500
    HELPS = ("Toca la nota pedida en cualquier cuerda. Es la base para cambiar acordes.", "Mira la distancia desde la raíz, escúchala y elige.",
             "Toca la escala desde la raíz, nota a nota. Vale cualquier octava.", "Cada grado de una tonalidad tiene su acorde: mayor, menor o disminuido.",
             "Elige un tema y una nota. Con «Escuchar» oyes cómo suena.")

    @property
    def HELP(self): return self.HELPS[self.exercise - 1]

    def _reset(self):
        super()._reset()
        self.i = 0

    def universe(self):
        return ([f"{k}:{n}" for k in "ig" for n in range(1, 12)] + [f"k:{m}:{r}" for m in MODE for r in range(12)] + [f"a:{m}:{d}" for m in MODE for d in range(1, 7)])

    def options(self):
        if self.reading:
            return [self.opt("topic", TOPICS, 3), self.opt("root", NAMES)]
        return [self.opt("ints", [n for n, _ in INT_SETS])] if self.exercise < 3 else [self.opt("keys", [n for n, *_ in KEY_SETS])]

    # ---- question
    def question(self):
        self.i, rnd = 0, self.rng
        if self.exercise < 3:
            ns = INT_SETS[self.get("ints", 0, len(INT_SETS))][1]
            key = self.draw([f"{'i' if self.exercise == 1 else 'g'}:{n}" for n in ns])
            n, s = int(key[2:]), rnd.choice((4, 5, 6))
            f = rnd.randint(3, 8)
            q = {"key": key, "n": n, "at": (s, f), "root": tr.note_at(s, f) % 12}
            if self.exercise == 2:
                q["opts"] = sorted(rnd.sample([x for x in ns if x != n], 3) + [n])
                self.later(250, self.sound)
        else:
            _, mode, roots = KEY_SETS[self.get("keys", 0, len(KEY_SETS))]
            if self.exercise == 3:
                key = self.draw([f"k:{mode}:{r}" for r in roots])
                q = {"key": key, "root": int(key.split(":")[2]), "mode": mode}
            else:
                key = self.draw([f"a:{mode}:{d}" for d in range(1, 7)])
                d, root = int(key.split(":")[2]), rnd.choice(roots)
                right, note = key_chords(root, mode)[d], key_notes(root, mode)[d]
                wrong = [note + x for x in ("", "m", " dim") if note + x != right] + [c for i, c in enumerate(key_chords(root, mode)) if i not in (0, d)]
                q = {"key": key, "root": root, "mode": mode, "d": d, "opts": rnd.sample([*wrong[:2], rnd.choice(wrong[2:]), right], 4), "right": right}
        return {**q, "told": False}

    def topic(self):
        """("interval", n) or ("scale" | "chords" | "relative", mode), with the chosen root."""
        t, root = self.get("topic", 3, len(TOPICS)), self.get("root", 0, 12)
        if t < 12:
            return "interval", t + 1, root
        return (*(("scale", "maj"), ("scale", "min"), ("chords", "maj"), ("chords", "min"), ("relative", "maj"))[t - 12], root)

    def sound(self):
        if self.reading:
            kind, x, root = self.topic()
            low = 48 + root
            tones = [low, low + x] if kind == "interval" else [low + i for i in sc.SCALES[x][0]] + [low + 12]
        elif self.q and "n" in self.q:
            low = tr.note_at(*self.q["at"])
            tones = [low, low + self.q["n"]]
        elif self.q:
            low = 48 + self.q["root"]
            tones = [low + i for i in sc.SCALES[self.q["mode"]][0]] + [low + 12]
        else:
            return
        step = 0.8 if len(tones) == 2 else 0.45
        self.player.play(synth.render([(k * step, m, step + 0.2, 0.8) for k, m in enumerate(tones)], step * len(tones) + 0.3))

    def actions(self):
        hear = [{"id": "again", "label": "Escuchar (R)"}]
        if self.reading:
            return hear
        if not self.running:
            return []
        return hear + ([] if self.q and self.q["told"] else [{"id": "hint", "label": "No sé hacerlo (H)"}])

    def act(self, what):
        if what == "again" and (self.reading or (self.running and not self.wait)):
            self.sound()
        elif what == "hint" and self.running and self.q and not self.wait and not self.q["told"]:
            self.q["told"] = True
            self.wrong("")  # told answers come back later
            self.fb = {"kind": "info", "text": "Ahora hazlo tú"}
            self.changed.emit()

    # ---- judging
    def heard(self, midi, onset):
        q = self.q
        if self.exercise not in (1, 3) or not q or onset < q["t"]:
            return
        pc, root = midi % 12, q["root"]
        if self.exercise == 1:
            if pc == root:
                return  # finding the root first is part of it
            if pc == (root + q["n"]) % 12:
                self.judged.emit(midi)
                return self.right(f"{drills.note_in(root, pc)} es {the(q['n'])} de {drills.root_name(root)}")
            self.ring(midi)
            return self.wrong(f"{drills.note_in(root, pc)} es {the((pc - root) % 12)}. Busca {the(q['n'])}")
        want = [(root + i) % 12 for i in sc.SCALES[q["mode"]][0]]
        if pc == want[self.i]:
            self.i, self.rings = self.i + 1, []
            self.judged.emit(midi)
            return self.right("Las siete notas: " + " ".join(key_notes(root, q["mode"]))) if self.i == 7 else self.changed.emit()
        if self.i and pc == want[self.i - 1]:
            return  # the same string ringing on
        self.ring(midi)
        gap = (want[self.i] - want[self.i - 1]) % 12 if self.i else 0
        self.wrong(f"Esa no: {'sube un tono, dos trastes' if gap == 2 else 'sube un semitono, un traste'}" if gap else f"Empieza en {key_notes(root, q['mode'])[0]}")

    def choices(self):
        if self.exercise not in (2, 4) or not self.running or not self.q:
            return []
        return [f"{DEG[n]} · {INTERVALS[n]}" for n in self.q["opts"]] if self.exercise == 2 else self.q["opts"]

    def answer(self, i):
        q = self.q
        if self.exercise not in (2, 4) or not q or self.wait or not 0 <= i < len(q["opts"]):
            return
        o = q["opts"][i]
        if self.exercise == 2:
            return self.right(f"Es {the(q['n'])}") if o == q["n"] else self.wrong(f"No: {the(o)} queda más {'abajo' if o < q['n'] else 'arriba'}")
        self.right(f"{ROMAN[q['d']]} = {o}") if o == q["right"] else self.wrong(f"{o} no es el {ROMAN[q['d']]}")

    # ---- view
    def _key(self, q): return f"{key_notes(q['root'], q['mode'])[0]} {MODE[q['mode']]}"

    def card(self):
        if self.reading:
            kind, x, root = self.topic()
            r = drills.root_name(root)
            if kind == "interval":
                return {"title": f"{INTERVALS[x][0].upper()}{INTERVALS[x][1:]} de {r}: {drills.note_in(root, root + x)}", "sub": f"Grado {DEG[x]} · {x} {'semitono' if x == 1 else 'semitonos'}"}
            tonic = key_notes(root, x)[0]
            if kind == "relative":
                return {"title": f"{tonic} mayor y {key_notes(root, x)[5]} menor", "sub": "Las mismas siete notas con otra nota de reposo"}
            return {"title": f"{'Escala de' if kind == 'scale' else 'Acordes de'} {tonic} {MODE[x]}", "sub": STEPS[x][0].upper() + STEPS[x][1:] if kind == "scale" else "Un acorde por cada nota de la escala"}
        q = self.q
        if not q:
            return {"title": self.EXERCISES[self.exercise - 1], "sub": ("Te doy una nota y una distancia: toca la que sale", "Dos notas en el mástil: di a qué distancia están",
                                                                       "Toca las siete notas de una tonalidad, en orden", "¿Qué acorde toca en cada grado?")[self.exercise - 1]}
        if self.wait:
            return {"title": self.fb["text"], "sub": ""}
        if self.exercise < 3:
            r = drills.root_name(q["root"])
            return {"title": f"Toca {the(q['n'])} de {r}" if self.exercise == 1 else f"¿A qué distancia de {r} está la otra nota?", "sub": ""}
        return {"title": f"Toca las notas de {self._key(q)}" if self.exercise == 3 else f"En {self._key(q)}, ¿qué acorde es el {ROMAN[q['d']]}?", "sub": f"{self.i} de 7" if self.exercise == 3 and not q["told"] else ""}

    def body(self):
        if self.reading:
            kind, x, _ = self.topic()
            if kind == "interval":
                return f"{where(x)} {USE[x]}"
            if kind == "chords":
                return (f"Van siempre en el mismo orden: {', '.join(q or 'M' for q in QUALS[x])} (M = mayor). " + ("Los más usados son I, IV, V y VI." if x == "maj" else "Los más usados son I, IV, VI y VII."))
            if kind == "relative":
                return "El relativo menor es el 6º grado: está tres trastes por debajo de la raíz. Puedes usar la misma escala para los dos."
            return "Un tono son dos trastes y un semitono, uno. Con ese orden sale la escala desde cualquier nota."
        q = self.q
        if not q or not q["told"] or self.wait:
            return ""
        return where(q["n"]) if self.exercise < 3 else STEPS[q["mode"]][0].upper() + STEPS[q["mode"]][1:] + "." if self.exercise == 3 else ""

    def chips(self):
        if self.reading:
            kind, x, root = self.topic()
            if kind == "interval":
                return [{"text": f"{drills.root_name(root)} 1", "on": False}, {"text": f"{drills.note_in(root, root + x)} {DEG[x]}", "on": True}]
            if kind == "chords":
                return [{"text": f"{r} {c}", "on": False} for r, c in zip(ROMAN, key_chords(root, x))]
            return [{"text": n, "on": kind == "relative" and i in (0, 5)} for i, n in enumerate(key_notes(root, x))]
        q = self.q
        if not q or self.exercise < 3:
            return []
        notes = key_notes(q["root"], q["mode"])
        if self.exercise == 3:
            return [{"text": n, "on": i < self.i} for i, n in enumerate(notes) if i < self.i or q["told"] or self.wait]
        return [{"text": f"{r} {n}", "on": i == q["d"]} for i, (r, n) in enumerate(zip(ROMAN, notes))] if q["told"] or self.wait else []

    def _pos(self, s, f, root, label, n=0):
        return {"s": s, "f": f, "kind": "scale" if n % 12 else "root", "root": n % 12 == 0, "shared": n > 0, "label": label}

    def _scale(self, root, mode):
        notes = dict(zip([(root + i) % 12 for i in sc.SCALES[mode][0]], key_notes(root, mode)))
        return drills.marks_for(set(notes), root, label=notes.get)

    def marks(self):
        if self.reading:
            kind, x, root = self.topic()
            if kind != "interval":
                return self._scale(root, x)
            out = []
            for s in (6, 5, 4, 3):
                f = (root - tr.TUNING[s - 1]) % 12
                f += 12 * (partner(s, f, x)[1] < 0)
                out += [self._pos(s, f, root, drills.root_name(root)), self._pos(*partner(s, f, x), root, drills.note_in(root, root + x), x)]
            return list({(m["s"], m["f"]): m for m in out}.values())
        q = self.q
        if not q:
            return []
        if self.exercise >= 3:
            return self._scale(q["root"], q["mode"]) if q["told"] or self.wait else []
        show = q["told"] or self.wait
        out = [self._pos(*q["at"], q["root"], drills.root_name(q["root"]))]
        if self.exercise == 2 or show:
            out.append(self._pos(*partner(*q["at"], q["n"]), q["root"], drills.note_in(q["root"], q["root"] + q["n"]) if show else "?", q["n"]))
        return out

    def targets(self):
        return [{"s": s, "f": f, "kind": "ring"} for s, f in self.rings]
