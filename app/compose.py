"""Componer (spec 008 D): chords of a key, improvising over a synthesized backing, aiming for the third of each chord."""
import numpy as np
from PyQt6.QtCore import QTimer

import chords
import drills
import scales as sc
import synth
import trainer as tr
from drills import NAMES, Drill

# degree -> (semitones from the tonic, quality)
DEGREES = {"I": (0, ""), "ii": (2, "m"), "iii": (4, "m"), "IV": (5, ""), "V": (7, ""), "vi": (9, "m"), "V7": (7, "7"), "I7": (0, "7"), "IV7": (5, "7")}
ROMAN = ("I", "ii", "iii", "IV", "V", "vi")
MINOR = {"i": (0, "m"), "III": (3, ""), "iv": (5, "m"), "v": (7, "m"), "VI": (8, ""), "VII": (10, "")}
ALLDEG = {**DEGREES, **MINOR}
PROGS = (("I–V–vi–IV", "I V vi IV", "maj"), ("I–vi–IV–V", "I vi IV V", "maj"), ("ii–V–I", "ii V7 I I", "maj"), ("i–VI–III–VII", "i VI III VII", "min"),
         ("i–iv–v", "i iv v i", "min"), ("Blues de 12", "I7 I7 I7 I7 IV7 IV7 I7 I7 V7 IV7 I7 V7", "blues"), ("Mía", "", "maj"))
EASY_KEYS = (0, 7, 2, 9, 4, 5)  # Do Sol Re La Mi Fa
LOOPS = {"short": 4, "blues": 2}


def backing(chs, beat, loops):
    """Loop of one chord per bar (bass on 1 and 3, strum on 2 and 4) -> float samples. Each bar rings into the next one, the last into the first."""
    bar = round(4 * beat * synth.SR)
    out, made = np.zeros(bar * len(chs)), {}
    for n, (root, qual) in enumerate(chs):
        if (root, qual) not in made:
            low, tones = 40 + (root - 4) % 12, chords.QUAL[qual][0]
            mids = [52 + (root + t - 4) % 12 for t in tones]
            ev = [(0.0, low, 1.8 * beat, 0.9), (2 * beat, low + (7 if 7 in tones else 0), 1.8 * beat, 0.7)]
            ev += synth.strum(sorted(mids), beat, 0.9 * beat, 0.35) + synth.strum(sorted(mids), 3 * beat, 0.9 * beat, 0.35)
            made[(root, qual)] = synth.render(ev, 4 * beat + 0.5)
        s = made[(root, qual)]
        idx = (np.arange(len(s)) + n * bar) % len(out)
        out[idx] += s
    return np.tile(out / max(1.0, np.abs(out).max() / 0.8), loops)


class Compose(Drill):
    ID, NAME = "compose", "Componer"
    EXERCISES = ("Acordes del tono", "Improvisar", "Nota objetivo")
    loops = 4
    CLICK = (2, 3)  # the backing needs the calibrated delay
    HELPS = ("Toca el acorde que ocupa ese grado, en la postura que quieras.", "Improvisa con la escala del mástil. Las notas cuadradas son del acorde que suena.",
             "Cada vez que cambia el acorde, tu primera nota tiene que ser su tercera: es la que más lo define.")

    def _reset(self):
        super()._reset()
        self.tick.setInterval(50)  # the chord on screen follows the backing
        self.bar, self.seen, self.in_scale, self.in_chord, self.total = -1, set(), 0, 0, 0

    @property
    def HELP(self): return self.HELPS[self.exercise - 1]

    @property
    def wants_chords(self): return self.exercise == 1

    def universe(self):
        return [f"d:{d}" for d in ROMAN] + [f"p:{i}" for i in range(len(PROGS) - 1)] + [f"t:{i}" for i in range(len(PROGS) - 1)]

    def options(self):
        if self.exercise == 1:
            return [self.opt("keys", ("Tonos fáciles", "Todos los tonos"))]
        return [self.opt("key", NAMES, 9), self.opt("prog", [p[0] for p in PROGS])]

    # ---- progression
    @property
    def pi(self): return self.get("prog", 0, len(PROGS))

    @property
    def key(self): return self.get("key", 9, 12)

    def degrees(self):
        if self.pi < len(PROGS) - 1:
            return PROGS[self.pi][1].split()
        own = self.meta.get("own", [])
        own = [ROMAN[i] for i in own if 0 <= i < len(ROMAN)] if isinstance(own, list) else []
        return own[:8] or ["I"]

    def chs(self):
        return [((self.key + ALLDEG[d][0]) % 12, ALLDEG[d][1]) for d in self.degrees()]

    def scale(self):
        """(root, scale id): major, natural minor or blues."""
        return self.key, {"maj": "maj", "min": "min", "blues": "blues"}[PROGS[self.pi][2]]

    def choices(self):
        return [*ROMAN, "Borrar"] if self.exercise > 1 and self.pi == len(PROGS) - 1 and not self.running else []

    def answer(self, i):
        if i < 0 or i >= len(self.choices()):
            return
        own = self.meta.get("own", [])
        own = list(own) if isinstance(own, list) else []
        self.put("own", [] if i == len(ROMAN) else (own + [i])[:8])

    def actions(self):
        return [] if self.running or self.exercise == 1 else [{"id": "listen", "label": "Parar" if self.player.sounding else "Escuchar"}]

    def act(self, name):
        if name == "listen" and not self.running and self.exercise > 1:
            if self.player.sounding:
                self.player.stop()
            else:
                self.player.play(backing(self.chs(), 60 / self.bpm, 1))
                QTimer.singleShot(int(len(self.chs()) * 240000 / self.bpm) + 50, self.changed.emit)  # the button goes back to Escuchar
            self.changed.emit()

    # ---- run
    def click(self, bpm):
        """No metronome here: four count-in ticks and then the backing, in one buffer."""
        self.beat_s = 60.0 / bpm
        beat, chs = self.beat_s, self.chs()
        self.loops = LOOPS["blues" if len(chs) > 8 else "short"]
        count = synth.render([(k * beat, 88 if k else 93, 0.08, 0.6) for k in range(4)], 4 * beat)
        self.player.play(np.concatenate((count, backing(chs, beat, self.loops))))
        self.t0 = self.clock() + 4 * beat

    def begin(self):
        if self.exercise == 1:
            return self.ask()
        self.q = {"t": self.clock(), "missed": False}

    def question(self):
        d = self.draw([f"d:{x}" for x in ROMAN])[2:]
        key = self.rng.choice(range(12) if self.get("keys", 0, 2) else EASY_KEYS)
        root, qual = (key + DEGREES[d][0]) % 12, DEGREES[d][1]
        return {"key": f"d:{d}", "deg": d, "ton": key, "chord": chords.shape_of(root, qual), "name": drills.note_in(key, root) + chords.QUAL[qual][1]}

    def _tick(self):
        if self.exercise == 1 or not self.q or self.calibrating:
            return
        # what is heard now left the buffer lat_ms ago
        bar = int((self.clock() - self.t0 - (self.scales.lat_ms or 0) / 1000) // (4 * self.beat_s))
        if bar >= len(self.chs()) * self.loops:
            self.bar = len(self.chs()) * self.loops - 1
            return self.finish()
        if bar != self.bar:
            self.bar = bar
            self.changed.emit()

    def finish(self):
        if self.exercise > 1 and self.total and self.pi < len(PROGS) - 1:
            if self.exercise == 2:
                self.record(f"p:{self.pi}", self.total >= 16 and self.in_scale >= 0.9 * self.total, best=round(100 * self.in_chord / self.total))
            else:
                self.record(f"t:{self.pi}", self.hits >= 0.7 * len(self.chs()) * self.loops, best=self.hits)
        super().finish()

    def score(self):
        if self.exercise == 1:
            return super().score()
        if self.exercise == 2:
            t = max(1, self.total)
            return [f"{self.total} notas", f"{round(100 * self.in_scale / t)} % de la escala", f"{round(100 * self.in_chord / t)} % del acorde que sonaba"]
        return [f"{self.hits} terceras en {max(0, self.bar) + 1} cambios"]

    def stop(self):
        if self.running and self.exercise > 1 and not self.summary and self.total:
            self.summary = self.score()
        super().stop()

    def strummed(self, st, onset):
        if self.exercise != 1 or not self.q or onset < self.q["t"] - 0.05:
            return
        c = self.q["chord"]
        ok, why = chords.verdict(st, {(c.root + t) % 12 for t in chords.QUAL[c.qual][0]}, lambda p: drills.note_in(self.q["ton"], p))
        if ok:
            return self.right(f"{self.q['deg']} de {NAMES[self.q['ton']]} = {self.q["name"]}")
        self.wrong(f"Era {self.q['name']}. {why}")

    def on_played(self, midi, lag=0.0):
        if self.running and not self.calibrating and self.exercise > 1:  # the backing sounds all the time: don't wait for silence
            self.heard(midi, self._when(lag))

    def heard(self, midi, onset):
        chs = self.chs()
        x = (onset - self.t0) / (4 * self.beat_s)
        bar = int((x * 4 + 0.35) // 4)  # a note up to a third of a beat early belongs to the next chord
        if self.exercise == 1 or x < -0.1 or not 0 <= bar < len(chs) * self.loops:
            return
        pc, (root, qual) = midi % 12, chs[bar % len(chs)]
        tones = {(root + t) % 12 for t in chords.QUAL[qual][0]}
        self.total += 1
        self.in_scale += pc in sc.pcs(*self.scale()) or pc in tones
        self.in_chord += pc in tones
        if self.exercise == 3 and bar not in self.seen:
            self.seen.add(bar)
            third = (root + chords.QUAL[qual][0][1]) % 12
            ok = pc == third
            self.n, self.hits = self.n + 1, self.hits + ok
            self.fb = {"kind": "ok" if ok else "wrong", "text": f"{self.named(pc)}: la tercera" if ok else f"{self.named(pc)}, y la tercera era {self.named(third)}"}
            self.judged.emit(midi)
            self.changed.emit()

    # ---- view
    def at(self):
        return max(0, self.bar) % len(self.chs())

    def named(self, pc):
        return drills.note_in(self.key, pc, self.scale()[1] == "min")

    def label(self, ch):
        return self.named(ch[0]) + chords.QUAL[ch[1]][1]

    def card(self):
        if self.exercise == 1:
            return ({"title": f"El {self.q['deg']} de {NAMES[self.q['ton']]} mayor", "sub": self.fb["text"] if self.wait else "Toca el acorde"} if self.q
                    else {"title": "Acordes del tono", "sub": "I, IV y V son mayores; ii, iii y vi son menores"})
        if not self.running:
            return {"title": f"{self.named(self.key)} {sc.SHORT[self.scale()[1]]}", "sub": f"{PROGS[self.pi][0]} a {self.bpm} BPM"}
        if self.bar < 0:
            return {"title": self.label(self.chs()[0]), "sub": "Cuatro clics de entrada"}
        chs, i = self.chs(), self.at()
        return {"title": f"{self.label(chs[i])}  →  {self.label(chs[(i + 1) % len(chs)])}", "sub": f"Vuelta {self.bar // len(chs) + 1} de {self.loops}"}

    def chips(self):
        if self.exercise == 1:
            return []
        return [{"text": f"{d}  {self.label(c)}", "on": self.running and self.bar >= 0 and i == self.at()} for i, (d, c) in enumerate(zip(self.degrees(), self.chs()))]

    def marks(self):
        if self.exercise == 1:
            if not self.q or not (self.q["missed"] or self.wait):
                return []
            c = self.q["chord"]
            return [{"s": s, "f": f, "kind": "root" if tr.note_at(s, f) % 12 == c.root else "scale", "root": tr.note_at(s, f) % 12 == c.root, "shared": False,
                     "label": drills.note_in(self.q["ton"], tr.note_at(s, f) % 12)} for s, f in c.notes]
        root, qual = self.chs()[self.at()]
        tones = [(root + t) % 12 for t in chords.QUAL[qual][0]]
        aim = {tones[1]} if self.exercise == 3 else set(tones)
        both = set(sc.pcs(*self.scale())) | set(tones)
        return [{**m, "kind": "root" if tr.note_at(m["s"], m["f"]) % 12 in aim else "scale" if self.exercise == 2 else "out", "root": tr.note_at(m["s"], m["f"]) % 12 in aim}
                for m in drills.marks_for(both, root, 0, 24, self.named)]

