"""Ruta (spec 013): what to learn and in which order. Each step points at an exercise with its settings; whether it is done is read from the stats
the lessons already keep. Only the steps the learner marks as known are stored."""
from dataclasses import dataclass, field

import chords
import scales as sc
import trainer as tr


@dataclass(frozen=True)
class Step:
    id: str  # stored: never rename
    lesson: str
    ex: int
    title: str
    why: str
    unit: str  # what is counted: "3 de 4 intervalos"
    keys: tuple  # stats that count
    need: int
    opts: dict = field(default_factory=dict)
    best: int = 0  # 0 = `trainer.known`; n = a record of at least n; -1 = done once
    read: dict | None = None  # settings of the lesson's explanation page


PARTS = {"scales": "otra caja", "chords": "otra pareja de acordes", "check": "toca algo tuyo"}  # steps made of several separate runs: what the next run is


def part(step): return PARTS.get(step.lesson) if step.lesson in ("scales", "check") or step.id == "swap" else None


def _neck(strings, natural=True): return tuple(tr.key(s, f) for s, f in tr.positions(12, natural, strings))
def _k(prefix, items): return tuple(f"{prefix}:{i}" for i in items)


def _check(i):
    """Last step of a stage (spec 014): the test without help passed and one free take played."""
    return Step(f"check{i + 1}", "check", 1, "Control: sin ayuda y tocando algo tuyo", "Para ver qué puedes sacar de esta etapa. Escucho lo que tocas y te digo qué cambiaría.", "partes",
                (f"u:{i}", f"m:{i}"), 2, {"stage": i}, best=-1, read={"stage": i})


_open = sorted(c.key for c in chords.BY_SET[0])
PAIRS = tuple(f"{a}>{b}" for i, a in enumerate(_open) for b in _open[i + 1:])

STAGES = (
    ("Situarte", (
        Step("neck65", "neck", 1, "Las notas de la 6ª y la 5ª cuerda", "Ahí está la raíz de casi todos los acordes y escalas: es lo que más vas a usar.", "notas", _neck((5, 6)), 13,
             {"strings": (5, 6), "notes": "nat"}),
        Step("open", "chords", 1, "Acordes abiertos, todas las cuerdas limpias", "Los ocho de siempre. Aquí se busca que no quede ninguna cuerda apagada.", "acordes", tuple(_open), 7, {"set": 0}),
        Step("penta1", "scales", 1, "Pentatónica menor, caja 1", "La escala más usada en rock y blues. Despacio y sin fallos.", "caja limpia", ("pmin:1",), 1, {"scale": "pmin"}),
        Step("eighths", "tech", 3, "Corcheas con el clic a 60", "Tocar a tiempo se nota más que tocar rápido.", "ritmo a 60", ("r:1",), 1, {"fig": 1, "bpm": 60}, best=60),
        Step("ear3", "ear", 1, "De oído: Do, Mi y Sol", "Solo tres notas, para empezar a reconocer sin mirar.", "notas", _k("n", (0, 4, 7)), 3, {"nset": 0}),
    )),
    ("Entender los acordes", (
        Step("int1", "theory", 1, "Encontrar la 3ª, la 4ª y la 5ª", "Con estas distancias sabrás qué dedo mover para cambiar un acorde.", "intervalos", _k("i", (3, 4, 5, 7)), 4, {"ints": 0}, read={"topic": 3}),
        Step("change1", "build", 1, "Mayor, menor y sus", "De un acorde sacas cuatro moviendo una sola nota.", "cambios", _k("c", ("m", "M", "sus2", "sus4")), 4, {"set": 0}, read={"change": 0}),
        Step("swap", "chords", 3, "Cambios rápidos entre acordes abiertos", "30 cambios en un minuto bastan para acompañar casi cualquier canción.", "parejas a 30 por minuto", PAIRS, 3, {"set": 0}, best=30),
        Step("neck43", "neck", 1, "Las notas de la 4ª y la 3ª cuerda", "Completa el centro del mástil, donde están las octavas.", "notas", _neck((3, 4)), 13, {"strings": (3, 4), "notes": "nat"}),
        Step("penta5", "scales", 1, "Pentatónica menor, las cinco cajas", "Las mismas cinco notas por todo el mástil.", "cajas limpias", _k("pmin", range(1, 6)), 5, {"scale": "pmin"}),
    )),
    ("Moverte por el mástil", (
        Step("barre", "chords", 1, "Acordes con cejilla", "Dos formas que, subiendo y bajando, te dan todos los mayores y menores.", "acordes", tuple(c.key for c in chords.BY_SET[1]), 8, {"set": 1}),
        Step("neck21", "neck", 1, "Las notas de la 2ª y la 1ª cuerda", "Donde se tocan casi todos los solos.", "notas", _neck((1, 2)), 13, {"strings": (1, 2), "notes": "nat"}),
        Step("change2", "build", 1, "Séptimas y sexta", "7, maj7, m7 y 6: una nota más sobre lo que ya sabes.", "cambios", _k("c", ("7", "maj7", "m7", "6")), 4, {"set": 1}, read={"change": 4}),
        Step("bend", "tech", 1, "Bends de medio tono y de un tono", "Que la nota llegue afinada, no más o menos cerca.", "bends", _k("b", (1, 2)), 2, {"bend": 0}),
        Step("ear-int", "ear", 2, "De oído: 4ª, 5ª y octava", "Los tres saltos más fáciles de reconocer.", "intervalos", _k("i", (5, 7, 12)), 3, {"iset": 0}),
    )),
    ("Entender las tonalidades", (
        Step("key-notes", "theory", 3, "Las notas de Do, Sol, Re y Fa mayor", "Saber qué notas pegan en una canción.", "tonalidades", _k("k:maj", (0, 7, 2, 5)), 4, {"keys": 0}, read={"topic": 12}),
        Step("key-chords", "theory", 4, "Qué acordes tiene una tonalidad", "Siempre siguen el mismo orden: apréndelo una vez y vale para las doce.", "grados", _k("a:maj", range(1, 7)), 5, {"keys": 0}, read={"topic": 14}),
        Step("degrees", "compose", 1, "Tocar los acordes por su grado", "Lo mismo, pero con la guitarra: si te dicen «el V de Sol», tocas Re.", "grados", _k("d", ("I", "ii", "iii", "IV", "V", "vi")), 5, {"keys": 0}),
        Step("major", "scales", 1, "Escala mayor, tres cajas", "De ella salen los acordes que acabas de ver.", "cajas limpias", _k("maj", range(1, 8)), 3, {"scale": "maj"}),
        Step("ear-qual", "ear", 4, "De oído: mayor o menor", "Oír el cambio que ya sabes hacer.", "tipos", ("q:", "q:m"), 2, {"quals": 0}),
    )),
    ("Tocar con música", (
        Step("syncopa", "tech", 3, "Síncopa con el clic a 70", "El ritmo que hace que un acompañamiento tenga gracia.", "ritmo a 70", ("r:5",), 1, {"fig": 5, "bpm": 70}, best=70),
        Step("penta-click", "scales", 2, "Pentatónica con el clic a 70", "Sin fallos y a tiempo: lo que hace falta para un solo.", "cajas a 70", _k("pmin", range(1, 6)), 2, {"scale": "pmin", "bpm": 70}, best=70),
        Step("vibrato", "tech", 2, "Vibrato regular", "Lo que hace cantar a una nota larga.", "vibrato", ("v",), 1),
        Step("blues", "compose", 2, "Improvisar sobre un blues", "Con base y sin salirte de la escala. No hay notas correctas: prueba.", "vuelta", ("p:5",), 1, {"prog": 5}, best=-1),
        Step("thirds", "compose", 3, "Caer en la nota del acorde", "Apuntar a la 3ª en cada cambio hace que el solo siga a la canción.", "vuelta", ("t:0",), 1, {"prog": 0}, best=-1),
    )),
    ("Más color y soltura", (
        Step("sevenths", "chords", 1, "Acordes de séptima abiertos", "Los que ya sabes construir, ahora con su postura fácil.", "acordes", tuple(c.key for c in chords.BY_SET[2]), 8, {"set": 2}),
        Step("change3", "build", 1, "Novenas, también la aumentada", "9, maj9, m9, add9, 7♯9 y 7♭9.", "cambios", _k("c", ("add9", "9", "maj9", "m9", "7#9", "7b9")), 5, {"set": 2}, read={"change": 12}),
        Step("change4", "build", 1, "Disminuidos y aumentados", "Acordes de paso: crean tensión hacia el siguiente.", "cambios", _k("c", ("dim", "aug", "7#5", "m7b5", "dim7")), 4, {"set": 3}, read={"change": 14}),
        Step("speed", "tech", 4, "Púa alterna a 100", "El tempo sube solo cuando sale limpio.", "récord de 100", ("s",), 1, best=100),
        Step("phrases", "ear", 3, "Repetir frases de tres notas", "Sacar música de oído empieza por aquí.", "frases", ("f:3",), 1, {"plen": 1}),
        Step("neck-all", "neck", 1, "Todo el mástil, con sostenidos y bemoles", "El repaso final: cualquier nota en cualquier cuerda.", "notas", _neck((1, 2, 3, 4, 5, 6), False), 60,
             {"strings": (1, 2, 3, 4, 5, 6), "notes": "all"}),
    )),
)
STAGES = tuple((name, (*group, _check(i))) for i, (name, group) in enumerate(STAGES))
STEPS = tuple(s for _, group in STAGES for s in group)
BY_ID = {s.id: s for s in STEPS}


def valid(d):
    """{"known": [step id]}; ids of steps that no longer exist are harmless."""
    return isinstance(d, dict) and isinstance(d.get("known", []), list) and all(isinstance(x, str) for x in d.get("known", []))


def ready(step, data, key):
    """One stat of a step, reached or not."""
    if step.lesson == "scales":
        b = data.get("scales", {}).get("box", {}).get(key, {})
        return b.get("bpm", 0) >= step.best if step.best else b.get("clean", 0) >= 1
    st = (data.get("pos", {}) if step.lesson == "neck" else data.get(step.lesson, {}).get("stat", {})).get(key, {})
    return tr.known(st) if not step.best else st.get("hit", 0) >= 1 if step.best < 0 else st.get("best", 0) >= step.best


def count(step, data): return min(step.need, sum(ready(step, data, k) for k in step.keys))
def done(step, data): return step.id in data.get("path", {}).get("known", []) or count(step, data) >= step.need
def following(data, after=None):
    """The first step still to learn; with `after`, the next one past that step, then back to the earlier ones (never itself)."""
    i = STEPS.index(after) + 1 if after else 0
    return next((s for s in STEPS[i:] + STEPS[:i] if s is not after and not done(s, data)), None)


def mark(step, data, on):
    """The learner says they know it, or takes it back."""
    ids = [x for x in data.setdefault("path", {}).get("known", []) if x != step.id]
    data["path"]["known"] = ids + [step.id] * on


def apply(step, model, opts=None):
    """Puts the settings of a step (or `opts`) on its lesson, already showing the right exercise."""
    opts = step.opts if opts is None else opts
    if step.lesson == "neck":
        model.setZone(12)
        model.setNotes(opts["notes"])
        for s in sorted(set(opts["strings"]) ^ set(model.strings), key=lambda s: s in model.strings):  # add first: the last string can't be removed
            model.toggleString(s)
        return
    if "bpm" in opts:
        model.setBpm(opts["bpm"])
    if step.lesson == "scales":
        model.setScale(opts["scale"])
        return model.setBox(next((int(k.split(":")[1]) for k in step.keys if not ready(step, model.t.data, k)), 1))
    for name, i in opts.items():
        if name != "bpm":
            model.pick_opt(name, i)
    if step.id == "swap":
        model.act("pair")
