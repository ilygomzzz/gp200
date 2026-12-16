"""Control (spec 014): the end of each route stage. What the stage is good for, eight questions without help, and a free take the app listens to:
it says what worked, what to change, and checks that in the next take. `solo` and `comp` are the pure judges of a take."""
import cmath
import math
from collections import Counter

from PyQt6.QtCore import pyqtSignal

import audio
import build
import chords
import compose
import drills
import path
import scales as sc
import synth
import theory
import trainer as tr
from drills import NAMES, Drill

BARS, PASS = 12, 6  # bars of a take; right answers out of Drill.LEN that pass the test
PAUSE = 1.5  # beats between two attacks that make a new phrase

# stage -> what it gives you; the free take: "solo" over a backing or "comp" to the click, key, scale, chords, mission, what to look at first
STAGES = (
    {"can": "Con una escala, dos cuerdas de notas sabidas y ocho acordes ya puedes hacer dos cosas: acompañar canciones sencillas y tocar un solo corto encima. "
            "Para cambiar de tono, busca la raíz en la 6ª cuerda y mueve la caja entera.",
     "kind": "solo", "key": 9, "scale": "pmin", "chs": "i i iv i", "first": "breath", "mission": "Improvisa con la pentatónica menor de La. Frases cortas, como si hablaras."},
    {"can": "Un acorde ya no es una postura fija. Puedes adornarlo cambiando una nota: Re, Resus4, Re. Puedes hacerlo menor para oscurecerlo. "
            "Con tres acordes, un adorno y un ritmo que se repita tienes una canción.",
     "kind": "comp", "key": None, "first": "twist", "mission": "Inventa un acompañamiento con dos o tres acordes y adorna uno: por ejemplo Re, Resus4, Re."},
    {"can": "Ya tienes el mástil entero. La misma frase se puede tocar grave y luego aguda, y cada acorde con cejilla te dice dónde está la raíz. "
            "Con un bend llegas a una nota empujando, y suena a voz.",
     "kind": "solo", "key": 4, "scale": "pmin", "chs": "i VI III VII", "first": "range", "mission": "Improvisa con la pentatónica menor de Mi. Empieza en grave y acaba en agudo."},
    {"can": "Sabes qué acordes pegan entre sí. Elige un tono, usa sus grados I, IV, V y vi en el orden que quieras y sonará bien. "
            "Y sabes con qué escala tocar encima: la del mismo tono.",
     "kind": "comp", "key": 7, "first": "key", "mission": "Compón una vuelta de acordes en Sol mayor: Sol, Lam, Sim, Do, Re y Mim. Acaba en Sol."},
    {"can": "Tocas a tiempo, sobre música y apuntando a las notas del acorde. Eso es improvisar. "
            "Un buen truco: haz una pregunta, deja un silencio y contéstala.",
     "kind": "solo", "key": 9, "scale": "blues", "chs": "I7 I7 I7 I7 IV7 IV7 I7 I7 V7 IV7 I7 V7", "first": "land", "mission": "Haz un solo de blues en La: pregunta, silencio y respuesta."},
    {"can": "Tienes color para cualquier acorde: séptimas y novenas para suavizar o tensar, disminuidos y aumentados para pasar de uno a otro. "
            "Cambia un acorde de una canción que ya toques por su versión con color.",
     "kind": "comp", "key": None, "first": "colour", "mission": "Inventa un acompañamiento con al menos dos acordes de color: 7, maj7, m7, 9…"},
)
BASIC = ("", "m", "sus2", "sus4", "7", "m7", "maj7")


# ---------- judges of a free take (x = beats since the first bar) ----------
def grid(xs):
    """(how tight 0..1, offset in beats) against eighths, triplets or 16ths, whichever fits best."""
    z, d = max(((sum(cmath.exp(2j * math.pi * x * d) for x in xs) / len(xs), d) for d in (2, 3, 4)), key=lambda p: abs(p[0]))
    return abs(z), cmath.phase(z) / (2 * math.pi * d)


def _time(xs, beat_s):
    """A note judged in both kinds of take: (id, ok, text if ok | title, advice)."""
    tight, off = grid(xs)
    ms = round(off * beat_s * 1000)
    if tight < 0.5:
        return "time", False, "Agárrate al pulso", "Los golpes caen a destiempo. Baja el tempo o toca menos, y lleva el pulso con el pie."
    if abs(ms) > 45:
        late = ms > 0
        return "time", False, "No te retrases" if late else "No corras", f"Vas unos {abs(ms)} ms {'tarde' if late else 'pronto'} todo el rato. {'Prepara la mano antes de cada golpe.' if late else 'Espera a oír el pulso antes de atacar.'}"
    return "time", True, "tocas a tiempo", ""


def bars(x):
    n = max(1, round(x / 4))
    return f"{n} {'compás' if n == 1 else 'compases'}"


def solo(notes, chs, inside, beat_s, name):
    """[(x, midi)], chords per bar as pitch class sets with the root first, scale pcs -> [(id, ok, short, advice)], worst first; [] = too little to judge."""
    if len(notes) < 8:
        return []
    xs, ms = [x for x, _ in notes], [m for _, m in notes]
    at = lambda x: chs[int(max(0, x) // 4) % len(chs)]  # noqa: E731
    gaps = [b - a for a, b in zip(xs, xs[1:])]
    cuts = [i + 1 for i, g in enumerate(gaps) if g >= PAUSE]
    phrases = [notes[a:b] for a, b in zip([0, *cuts], [*cuts, len(notes)])]
    out = []

    run = max(p[-1][0] - p[0][0] for p in phrases)
    out.append(("breath", run <= 9, *(("dejas aire entre frases", "") if run <= 9 else
               ("Deja más silencios", f"Has tocado unos {bars(run)} sin parar. Toca una frase de un compás y calla el siguiente."))))
    foreign = Counter(m % 12 for x, m in notes if m % 12 not in inside and m % 12 not in at(x))
    bad = sum(foreign.values()) > 0.15 * len(notes)
    out.append(("out", not bad, *(("te mantienes en la escala", "") if not bad else
               ("No te salgas de la escala", f"Han sonado {sum(foreign.values())} notas de fuera, sobre todo {name(foreign.most_common(1)[0][0])}. Si era de paso, no te quedes en ella."))))
    out.append(_time(xs, beat_s))
    up = longest = 0  # signed length of the current stair
    for a, b in zip(ms, ms[1:]):
        d = b - a
        up = (max(up, 0) + 1 if d > 0 else min(up, 0) - 1) if 0 < abs(d) <= 4 else 0
        longest = max(longest, abs(up) + 1)
    out.append(("stairs", longest < 7, *(("no suena a ejercicio de escala", "") if longest < 7 else
               ("Que no suene a escala", f"Has subido o bajado {longest} notas seguidas en orden. Salta alguna, repite otra o cambia de dirección antes."))))
    steps = [tuple(b - a for a, b in zip(ms[i:], ms[i + 1:i + 4])) for i in range(len(ms) - 3)]
    again = any(s in steps[i + 4:] and min(s) < max(s) and not (min(s) > 0 or max(s) < 0) for i, s in enumerate(steps))
    out.append(("idea", again, *(("repites una idea, y eso engancha", "") if again else
               ("Repite una idea", "Ninguna frase vuelve a salir. Toca cuatro notas, repítelas igual y la tercera vez cambia solo el final."))))
    ends = [p[-1] for p in phrases if len(p) > 1]
    if len(ends) > 1:
        good = sum(m % 12 in at(x) for x, m in ends)
        out.append(("land", good >= 0.5 * len(ends), *(("terminas las frases en notas del acorde", "") if good >= 0.5 * len(ends) else
                   ("Termina mejor las frases", f"Solo {good} de {len(ends)} frases acaban en una nota del acorde. Prueba a acabar en {name(chs[0][0])}, la raíz: suena a final."))))
    same = Counter(round(g * 4) for g in gaps).most_common(1)[0][1] / len(gaps)
    out.append(("rhythm", same < 0.8, *(("mezclas notas largas y cortas", "") if same < 0.8 else
               ("Mezcla largas y cortas", "Casi todas las notas van igual de separadas. Alarga la última de cada frase y junta dos rápidas antes."))))
    wide = max(ms) - min(ms)
    out.append(("range", wide >= 10, *(("usas buena parte del mástil", "") if wide >= 10 else
               ("Muévete por el mástil", "Todo ha pasado en menos de una octava. Repite tu mejor frase más arriba o más abajo."))))
    return out


def guess(st, quals, used=()):
    """Strum strengths -> (root, quality) of the chord that fits best, None if nothing does. Roots already heard win: Resus2 and Lasus4 are the same notes."""
    best = None
    for q in quals:
        for r in range(12):
            pcs = set(build.pcs_of(r, q))
            for p in ([pcs, pcs - {(r + 7) % 12}] if len(pcs) > 3 else [pcs]):
                if audio.chord_check(st, p)[0]:
                    fit = round(min(st[x] for x in p) - max(st[x] for x in range(12) if x not in p), 3)
                    best = max(best or (-9,), (fit, r in used, r, q))
                    break
    return best and best[2:]


def comp(strums, hits, beat_s, key=None, first=""):
    """[(x, (root, quality) | None)], attack times, key as a root or None -> same as `solo`."""
    heard = [c for _, c in strums if c]
    if len(hits) < 6 or len(heard) < 3:
        return []
    out, kinds = [], list(dict.fromkeys(heard))
    miss = len(strums) - len(heard)
    out.append(("clear", miss <= 0.3 * len(strums), *(("los acordes suenan claros", "") if miss <= 0.3 * len(strums) else
               ("Que suene cada cuerda", f"En {miss} de {len(strums)} rasgueos no distingo el acorde. Cambia más despacio y pisa pegado al traste."))))
    out.append(_time(hits, beat_s))
    out.append(("chords", len(kinds) > 1, *((f"usas {len(kinds)} acordes", "") if len(kinds) > 1 else
               ("Cambia de acorde", f"Solo he oído {build.name(*kinds[0])}. Con dos acordes, uno cada dos compases, ya hay movimiento."))))
    if first == "twist":
        ok = len({r for r, _ in kinds}) < len(kinds)
        r, q = Counter(heard).most_common(1)[0][0]
        out.append(("twist", ok, *(("adornas un acorde cambiando una nota", "") if ok else
                   ("Adorna un acorde", f"No he oído ninguno cambiado. Donde tocas {build.name(r, q)}, mete {build.name(r, 'sus4' if q != 'sus4' else '')} medio compás y vuelve."))))
    elif first == "colour":
        n = sum(q not in ("", "m") for _, q in kinds)
        r, q = next((c for c in kinds if c[1] in ("", "m")), kinds[0])
        out.append(("colour", n > 1, *(("pones color a los acordes", "") if n > 1 else
                   ("Ponles más color", f"He oído {n} {'acorde' if n == 1 else 'acordes'} de color. Cambia {build.name(r, q)} por {build.name(r, 'm7' if q[:1] == 'm' and q[:3] != 'maj' else 'maj7')}."))))
    if key is not None:
        pcs = set(sc.pcs(key, "maj"))
        odd = [c for c in heard if not set(build.pcs_of(*c)) <= pcs]
        out.append(("key", len(odd) <= 0.2 * len(heard), *((f"todo encaja en {NAMES[key]} mayor", "") if len(odd) <= 0.2 * len(heard) else
                   ("Vuelve al tono", f"{build.name(*Counter(odd).most_common(1)[0][0])} no es de {NAMES[key]} mayor. Úsalo solo si buscabas esa sorpresa."))))
        home = heard[-1][0] == key
        out.append(("end", home, *((f"acabas en {NAMES[key]}, y suena a final", "") if home else
                   ("Acaba en casa", f"Has terminado en {build.name(*heard[-1])} y queda en el aire. Termina en {NAMES[key]}."))))
    pats = {}
    for x in hits:
        e = round(x * 2)  # nearest eighth: an early 1 belongs to its own bar
        pats.setdefault(e // 8, set()).add(e % 8)
    thin = len(hits) < 2 * len(pats)
    even = sum(len(p) > 2 and len({(b - a) % 8 for a, b in zip(sorted(p), sorted(p)[1:] + sorted(p)[:1])}) == 1 for p in pats.values())
    flat = even >= 0.8 * len(pats)
    out.append(("flat", not (flat or thin), *(("tu ritmo tiene huecos y movimiento", "") if not (flat or thin) else
               ("Dale más ritmo", "Hay compases con un solo golpe. Añade otro en el 2 y en el 4, más flojos.") if thin else
               ("Deja huecos en el ritmo", "Todos los golpes van igual de separados. Quita uno, por ejemplo el del 3, y apaga las cuerdas ahí."))))
    top = Counter(map(frozenset, pats.values())).most_common(1)[0][1]
    steady = len(pats) < 5 or top >= 0.3 * len(pats)
    out.append(("steady", steady, *(("mantienes un patrón de ritmo", "") if steady else
               ("Elige un ritmo y repítelo", "Cada compás lleva un ritmo distinto. Quédate con uno que te guste y cambia solo el cuarto compás."))))
    return out


def advice(found, first, before):
    """(title, text, ids that failed): one good thing (better if it was a fault in the take before) and at most two to change."""
    found = sorted(found, key=lambda f: f[0] != first)
    bad, good = [f for f in found if not f[1]], [f for f in found if f[1]]
    fixed = [f for f in good if f[0] in before]
    lines = [f"{'Corregido' if fixed else 'Bien'}: {' y '.join(f[2] for f in (fixed or good)[:2])}."] if good else []
    lines += [f[3] if not i else f"También: {f[2][0].lower()}{f[2][1:]}. {f[3]}" for i, f in enumerate(bad[:2])]
    if not bad:
        lines.append("Súbele 10 al tempo o intenta contar otra cosa con las mismas notas.")
    return bad[0][2] if bad else "Muy bien, no te corrijo nada", "\n".join(lines), {f[0] for f in bad}


# ---------- questions without help, one maker per route step ----------
def _pc(p): return frozenset(m for m in range(28, 100) if m % 12 == p % 12)
def _strum(ch): return synth.strum(ch.midis, 0, 1.8, 0.7)


def _neck(step, rng):
    s, f = map(int, rng.choice(step.keys).split(":"))
    pc = tr.note_at(s, f) % 12
    return {"title": f"Toca {NAMES[pc]} en la {tr.ordinal(s)} cuerda", "want": [frozenset(tr.note_at(s, x) for x in range(25) if tr.note_at(s, x) % 12 == pc)],
            "answer": f"Estaba en el traste {(pc - tr.TUNING[s - 1]) % 12}"}


def _chord(title, root, qual, shape=None, **kw):
    """`shape` is only shown after a miss."""
    return {"title": title, "chord": (root, qual), "shape": shape, "answer": f"{build.name(root, qual)} se toca así", **kw}


def _seq(title, pcs, names):
    return {"title": title, "want": [_pc(p) for p in pcs], "answer": "Era: " + " ".join(names)}


def _scale(scale, what):
    def make(step, rng):
        root = rng.choice((9, 4, 2, 7, 0))
        pcs = sc.pcs(root, scale)
        return _seq(f"Toca {what} de {NAMES[root]}, subiendo", pcs, [n for n, _ in sc.spell(root, False, scale)])
    return make


def _by_key(step, rng):
    key = rng.choice(step.keys)
    c = next(c for g in chords.BY_SET for c in g if c.key == key)
    return _chord(f"Toca {c.name}" + (f" ({c.tag})" if c.tag else ""), c.root, c.qual, c)


def _change(step, rng):
    cid = rng.choice(step.keys)[2:]
    root, string = rng.choice([p for p in build.pairs(cid) if p[0] in (0, 2, 4, 7, 9)])
    a, b, do = build.CHANGES[cid][:3]
    return _chord(f"{build.name(root, a)}: {do[0].lower()}{do[1:]}", root, b, build.both(cid, root, string)[1])


def _interval(step, rng):
    n, root = int(rng.choice(step.keys)[2:]), rng.choice((0, 2, 4, 5, 7, 9))
    return {"title": f"Toca {theory.the(n)} de {NAMES[root]}", "want": [_pc(root + n)], "free": _pc(root), "answer": f"Era {drills.note_in(root, root + n)}"}


def _third(step, rng):
    root, qual = rng.choice((9, 2, 4, 7, 0)), rng.choice(("7", "m"))
    pc = build.pcs_of(root, qual)[1]
    return {"title": f"Suena {build.name(root, qual)}: toca su tercera", "want": [_pc(pc)], "answer": f"Era {drills.note_in(root, pc)}"}


def _notes(step, rng):
    root = int(rng.choice(step.keys).split(":")[2])
    names = theory.key_notes(root, "maj")
    return _seq(f"Toca las notas de {names[0]} mayor, subiendo", sc.pcs(root, "maj"), names)


def _easy(root, qual):
    """Like chords.shape_of, also for the sevenths that have no open shape."""
    return chords.shape_of(root, qual) if qual != "7" else (next((c for c in chords.SEVENTH if (c.root, c.qual) == (root, qual)), None)
                                                            or min(filter(None, (build.shape(root, qual, s) for s in build.SHAPES)), key=lambda c: max(f for f in c.frets if f is not None)))


def _degree(degs):
    def make(step, rng):
        key, d = rng.choice((0, 7, 2, 9)), rng.choice(degs)
        off, qual = compose.DEGREES[d]
        root = (key + off) % 12
        return _chord(f"Toca el {d} de {'un blues en ' if d[-1] == '7' else ''}{NAMES[key]}{'' if d[-1] == '7' else ' mayor'}", root, qual, _easy(root, qual))
    return make


def _ear_note(step, rng):
    pc = rng.choice((0, 4, 7))
    return {"title": "Suena un Do y otra nota: toca la segunda", "want": [_pc(pc)], "sound": [(0, 60, 0.9, 0.8), (1, 60 + pc, 1.2, 0.8)], "answer": f"Era {NAMES[pc]}"}


def _ear_interval(step, rng):
    root, n = rng.choice((0, 2, 4, 7, 9)), rng.choice((5, 7, 12))
    return {"title": f"Suena {NAMES[root]} y otra nota: toca la segunda", "want": [_pc(root + n)], "sound": [(0, 48 + root, 0.9, 0.8), (1, 48 + root + n, 1.2, 0.8)],
            "answer": f"Era {drills.note_in(root, root + n)}, {theory.the(n)}"}


def _ear_chord(step, rng):
    root, qual = rng.choice((9, 4, 2)), rng.choice(("", "m"))
    c = chords.shape_of(root, qual)
    return _chord(f"Suena un acorde de {NAMES[root]}, mayor o menor: tócalo", root, qual, c, sound=_strum(c))


def _phrase(step, rng):
    pcs = [0, *rng.choices((0, 2, 4, 7, 9), k=2)]
    return {**_seq("Escucha tres notas, la primera es Do: repítelas", pcs, [NAMES[p] for p in pcs]), "sound": [(0.6 * i, 60 + p, 0.6, 0.8) for i, p in enumerate(pcs)]}


ASK = {"neck65": _neck, "open": _by_key, "penta1": _scale("pmin", "la pentatónica menor"), "ear3": _ear_note,
       "int1": _interval, "change1": _change, "neck43": _neck, "penta5": _scale("pmin", "la pentatónica menor"),
       "barre": _by_key, "neck21": _neck, "change2": _change, "ear-int": _ear_interval,
       "key-notes": _notes, "degrees": _degree(("I", "ii", "IV", "V", "vi")), "major": _scale("maj", "la escala mayor"), "ear-qual": _ear_chord,
       "penta-click": _scale("pmin", "la pentatónica menor"), "blues": _degree(("I7", "IV7", "V7")), "thirds": _third,
       "sevenths": _by_key, "change3": _change, "change4": _change, "phrases": _phrase, "neck-all": _neck}


def steps(stage): return [s for s in path.STAGES[stage][1] if s.id in ASK]


class Check(Drill):
    review = pyqtSignal(str)  # route step to open again
    ID, NAME = "check", "Control"
    EXERCISES = ("Qué sacas de aquí", "Sin ayuda", "Toca algo tuyo")
    READ, FREE, CLICK = 1, 3, (3,)
    LEN, NEXT_MS = 8, 1200
    HELPS = ("Primero una prueba corta sin ayudas. Después tocas algo tuyo y te digo qué ha ido bien y qué cambiar.",
             "Sin posturas ni notas en el mástil. Tienes dos intentos en cada pregunta.", "No hay notas correctas. Son doce compases: al acabar te digo qué probaría.")

    def __init__(self, *a, **kw):
        self.before, self.focus = {}, {}  # last take of each stage: what failed, and what to try now (this session only)
        super().__init__(*a, **kw)

    def _reset(self):
        super()._reset()
        self.tick.setInterval(50)
        self.i = self.bad = 0
        self.todo, self.failed = [], []
        self.notes, self.strums, self.bar, self.text, self.told = [], [], -1, "", ""

    @property
    def HELP(self): return self.HELPS[self.exercise - 1]

    @property
    def bpm(self): return max(drills.BPM_MIN, min(drills.BPM_MAX, self.get("bpm", 80)))

    @property
    def stage(self): return self.get("stage", 0, len(STAGES))

    @property
    def take(self): return STAGES[self.stage]

    @property
    def solo(self): return self.take["kind"] == "solo"

    @property
    def wants_chords(self): return not self.solo if self.exercise == self.FREE else bool(self.q and "chord" in self.q)

    def options(self):
        return [self.opt("show", ("De memoria", "Ver la escala"))] if self.exercise == self.FREE and self.solo else []

    def pick_opt(self, name, i):
        if name == "stage":  # only the route picks it
            return self.put(name, i)
        super().pick_opt(name, i)

    def chs(self): return [((self.take["key"] + compose.ALLDEG[d][0]) % 12, compose.ALLDEG[d][1]) for d in self.take["chs"].split()]

    # ---- without help
    def begin(self):
        if self.exercise == self.FREE:
            self.q = {"t": self.clock()}
        else:
            self.ask()

    def question(self):
        self.i = self.bad = 0
        if not self.todo:
            self.todo = steps(self.stage)
            self.rng.shuffle(self.todo)
        s = self.todo.pop()
        q = {"key": s.id, **ASK[s.id](s, self.rng)}
        if "sound" in q:
            self.later(250, self.sound)
        return q

    def sound(self):
        if self.q and "sound" in self.q:
            self.player.play(synth.render(self.q["sound"]))

    def heard(self, midi, onset):
        q = self.q
        if self.exercise == self.FREE:
            self.notes.append((onset, midi))
            return
        if not q or "want" not in q or onset < q["t"]:
            return
        want = q["want"]
        if midi in want[self.i]:
            self.i += 1
            self.judged.emit(midi)
            return self.right("Eso es") if self.i == len(want) else self.changed.emit()
        if midi in q.get("free", ()) or (self.i and midi in want[self.i - 1]):
            return  # looking for the root, or the same string ringing on
        self.judged.emit(midi)
        self._miss(f"Esa es {NAMES[midi % 12]}")

    def strummed(self, st, onset):
        if self.exercise == self.FREE:
            self.strums.append((onset, guess(st, tuple(build.QUAL) if self.take["first"] == "colour" else BASIC, {c[0] for _, c in self.strums if c})))
        elif self.q and "chord" in self.q and onset >= self.q["t"] - 0.05:
            ok, why = build.judge(st, *self.q["chord"])
            self.right("Eso es") if ok else self._miss("No es ese acorde, o no suenan todas sus notas")

    def _miss(self, why):
        self.bad += 1
        if self.bad < 2:
            self.fb = {"kind": "info", "text": f"{why}. Te queda un intento"}
            return self.changed.emit()
        self._fail()

    def _fail(self):
        self.wrong(self.q["answer"])
        self.failed.append(self.q["key"])
        self.n, self.wait = self.n + 1, True
        self.changed.emit()
        self.later(3 * self.NEXT_MS, self.ask)

    def skip(self):
        if self.running and self.q and "key" in self.q and not self.wait:
            self.failed.append(self.q["key"])
        super().skip()

    def weak(self):
        """Route steps to review, the one that failed most first."""
        return [path.BY_ID[k] for k, _ in Counter(self.failed).most_common()]

    def finish(self):
        if self.exercise == self.FREE:
            self._judge()
        else:
            self.record(f"u:{self.stage}", self.hits >= PASS)
        super().finish()

    def score(self):
        if self.exercise != self.FREE:
            return [f"{self.hits} de {self.n} sin ayuda"]
        return [f"{len(self.notes)} notas oídas"] if self.solo else [f"{len(self.strums)} rasgueos oídos", ", ".join(dict.fromkeys(build.name(*c) for _, c in self.strums if c))]

    # ---- free take
    def click(self, bpm):
        if self.solo:
            compose.Compose.click(self, bpm)  # count-in and backing in one buffer
        else:
            super().click(bpm)
            self.t0 += 4 * self.beat_s  # bar 1 comes after four clicks

    loops = 0  # Compose.click sets it

    def on_played(self, midi, lag=0.0):
        if self.exercise == self.FREE:  # the backing sounds all the time: don't wait for silence
            if self.running and not self.calibrating:
                self.heard(midi, self._when(lag))
        else:
            super().on_played(midi, lag)

    def hit(self, onset):
        if self.exercise == self.FREE:
            self.onsets.append(onset)

    def _tick(self):
        if self.exercise != self.FREE or not self.q or self.calibrating:
            return
        now = self.clock() - self.t0 - (self.scales.lat_ms or 0) / 1000
        if now >= BARS * 4 * self.beat_s + 0.4:  # a strum is known 250 ms late
            return self.finish()
        bar = min(BARS - 1, int(now // (4 * self.beat_s)))
        if bar != self.bar:
            self.bar = bar
            self.changed.emit()

    def _judge(self):
        self.metro.stop()
        x = lambda t: (t - self.t0) / self.beat_s  # noqa: E731
        kept = lambda items: [(x(t), v) for t, v in items if -0.3 <= x(t) < 4 * BARS]  # noqa: E731
        self.notes, self.strums, hits = kept(self.notes), kept(self.strums), [h for h, _ in kept([(t, 0) for t in self.onsets])]
        s, take = self.stage, self.take
        if self.solo:
            found = solo(self.notes, [build.pcs_of(*c) for c in self.chs()], set(sc.pcs(take["key"], take["scale"])), self.beat_s, self.named)
        else:
            found = comp(self.strums, hits, self.beat_s, take["key"], take["first"])
        if not found:
            self.told = "No te he oído lo suficiente"
            self.text = ("He oído golpes, pero pocas notas claras. Prueba con un sonido más limpio y una nota cada vez." if self.solo and len(hits) > 12 else
                         "He oído golpes, pero no distingo los acordes. Prueba con un sonido más limpio y deja sonar cada acorde." if not self.solo and len(hits) > 6 else
                         "Toca durante los doce compases. Si has tocado, mira que la guitarra llegue al ordenador y sube el volumen.")
            return
        self.told, self.text, self.before[s] = advice(found, take["first"], self.before.get(s, ()))
        self.focus[s] = self.told if self.before[s] else ""
        self.record(f"m:{s}", True)

    def named(self, pc): return drills.note_in(self.take["key"], pc, self.take["scale"] == "pmin")

    # ---- view
    def card(self):
        name = path.STAGES[self.stage][0]
        if self.reading:
            return {"title": f"Etapa «{name}»", "sub": "Esto es lo que ya puedes hacer con lo que has aprendido"}
        if self.exercise != self.FREE:
            if self.q:
                return {"title": self.q["title"], "sub": f"{self.i} de {len(self.q['want'])} notas" if len(self.q.get("want", ())) > 1 else ""}
            if self.ended:
                return {"title": "Prueba superada" if self.hits >= PASS else "Todavía no del todo", "sub": ""}
            return {"title": f"Etapa «{name}», sin ayuda", "sub": f"{self.LEN} preguntas. Con {PASS} bien está superada"}
        if self.told and not self.running:
            return {"title": self.told, "sub": ""}
        now = f"Esta vez: {self.focus[self.stage].lower()}" if self.focus.get(self.stage) else ""
        if self.running:
            where = "Cuatro clics de entrada" if self.bar < 0 else f"Compás {self.bar + 1} de {BARS}"
            return {"title": self.chord_now() if self.solo else "Toca tu acompañamiento", "sub": f"{where} · {now}" if now else where}
        return {"title": "Toca algo tuyo", "sub": now}

    def chord_now(self):
        c, i = self.chs(), max(0, self.bar)
        return f"{build.name(*c[i % len(c)])}  →  {build.name(*c[(i + 1) % len(c)])}"

    def body(self):
        if self.reading:
            return self.take["can"]
        if self.exercise == self.FREE:
            return self.text if self.told and not self.running else self.take["mission"]
        if not self.ended:
            return ""
        if not self.failed:
            return "Todo a la primera o a la segunda. Ahora toca algo tuyo con esto."
        todo = "; ".join(s.title for s in self.weak()[:2])
        return f"Lo que más te ha costado: {todo}. " + ("Puedes seguir y repasarlo otro día." if self.hits >= PASS else "Repásalo y vuelve a intentarlo.")

    def missed_shape(self): return self.q["shape"] if self.q and self.wait and self.fb["kind"] == "wrong" and self.q.get("shape") else None

    def chips(self):
        c = self.missed_shape()
        return [{"text": c.diagram, "on": False}] if c else []

    def marks(self):
        if c := self.missed_shape():
            names = {(c.root + build.semis(d)) % 12: build.spell(c.root, d) for d in build.degrees(c.qual)}
            return [{"s": s, "f": f, "kind": "root" if pc == c.root else "scale", "root": pc == c.root, "shared": False, "label": names[pc]}
                    for s, f in c.notes for pc in [tr.note_at(s, f) % 12]]
        if self.exercise != self.FREE or not self.solo or not self.get("show", 0, 2):
            return []
        key, scale = self.take["key"], self.take["scale"]
        return drills.marks_for(sc.pcs(key, scale), key, 0, 24, self.named)

    def actions(self):
        if self.reading:
            return []
        if self.running:
            if self.exercise == self.FREE or not self.q:
                return []
            return ([{"id": "again", "label": "Escuchar (R)"}] if "sound" in self.q else []) + ([] if self.wait else [{"id": "hint", "label": "No me acuerdo (H)"}])
        return [{"id": "review", "label": f"Repasar: {self.weak()[0].title}"}] if self.ended and self.failed else []

    def act(self, what):
        if what == "review" and not self.running and self.failed:
            self.review.emit(self.weak()[0].id)
        elif self.running and self.exercise == 2 and self.q and not self.wait:
            if what == "again":
                self.sound()
            elif what == "hint":
                self._fail()
