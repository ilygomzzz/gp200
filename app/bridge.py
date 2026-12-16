"""QML view-models (spec 004): `Board` over Workbench/Pedal, `ChatView` over ChatHub. No pedal state of their own; QML never sees Device."""
import copy

from PyQt6.QtCore import QObject, QVariant, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

import audio
import path
import scales as sc
import trainer as tr
from chords import Chords
from checkpoint import Check
from build import Build
from compose import Compose
from ear import Ear
from routine import Routine
from technique import Technique
from theory import Theory
from art import art_for, cable_path, unit_key
from chat import system_prompt
from model import effects_for, free_slots, g, slot_matches, snap_label

DLY_NOTE = "Time: lo fija el tempo del preset (120 BPM = 500 ms); aún no se puede cambiar."


# ---------- pure helpers ----------
def catalog(block, effect):
    """Catalog info of an effect, or None for '#0x…' / another module's effect (seen in factory presets)."""
    try:
        return g.find_effect(block, effect)[1]
    except SystemExit:
        return None


def _fmt(v):
    return str(int(v)) if float(v) == int(v) else f"{v:.1f}"


def rack_display(block, params):
    """The 2 main values a rack unit shows (`params` = [(name, value)] of knob params) -> (full, short):
    ["500 ms", "Mix 35"] and ["500", "35"] (the stage display is small)."""
    want = {"DLY": ("time", "mix"), "RVB": ("decay", "mix"), "MOD": ("rate", "depth")}.get(block, ())
    out = []
    for w in want:
        hit = next(((n, v) for n, v in params if w in n.lower() and (n, v) not in out), None)
        if hit:
            out.append(hit)
    out = (out + [p for p in params if p not in out])[:2]
    return ([f"{_fmt(v)} ms" if "time" in n.lower() else f"{n.strip()} {_fmt(v)}" for n, v in out],
            [f"{_fmt(v)} ms" if "time" in n.lower() else f"{n.strip()} {_fmt(v)}" for n, v in out])


def unit_view(preset, block):
    """What a board unit shows: effect name, on, desc, art (kind/family/speakers), `mini` = normalised (0..1) values of
    its first 3 knob params, `knobs`/`labels` = up to 8, `display` = the rack's 2 values."""
    blk = preset["blocks"][block]
    info = catalog(block, blk["effect"])
    mini, knobs, labels, named = [], [], [], []
    for p in (info or {"params": []})["params"]:
        if p["type"] == "knob" and len(knobs) < 8:
            v = blk["params"].get(p["name"], p["default"])
            span = (p["max"] - p["min"]) or 1
            knobs.append(max(0.0, min(1.0, (v - p["min"]) / span)))
            labels.append(p["name"].strip())
            named.append((p["name"], v))
    mini = knobs[:3]
    desc = (info or {}).get("desc", "")
    art = art_for(block, blk["effect"], desc)
    return {"effect": blk["effect"], "on": bool(blk["on"]), "desc": desc, "mini": mini, "knobs": knobs, "labels": labels,
            "display": rack_display(block, named)[0], "displayShort": rack_display(block, named)[1], **art,
            "key": unit_key(art["kind"], art["family"], art["speakers"], block)}


def chain_view(preset):
    return {"order": list(preset.get("order", g.BLOCKS)), "units": {b: unit_view(preset, b) for b in g.BLOCKS}}


def params_view(block, effect):
    """Catalog params of the selected effect for the knob delegates (no values: those live in `Board.values`)."""
    info = catalog(block, effect)
    out = []
    for p in (info or {"params": []})["params"]:
        out.append({"name": p["name"], "label": p["name"].strip(), "type": p["type"], "default": p["default"],
                    "min": p.get("min", 0), "max": p.get("max", 1), "step": p.get("step") or 1,
                    "options": p.get("options", []), "locked": block == "DLY" and p["name"] == "Time"})
    return out


# ---------- Board ----------
def _prop(typ, name, sig):
    return pyqtProperty(typ, lambda self: getattr(self, "_" + name), notify=sig)


class Board(QObject):
    stateChanged, chainChanged, selectedChanged = pyqtSignal(), pyqtSignal(), pyqtSignal()
    paramsChanged, valuesChanged, effectsChanged = pyqtSignal(), pyqtSignal(), pyqtSignal()

    def __init__(self, wb):
        super().__init__()
        self.wb, self.pedal = wb, wb.pedal
        self.names, self._key = {}, None
        self._open, self._loading, self._guard, self._busy = False, False, "", ""
        self._status, self._statusError, self._scanStatus, self._scanError = "", False, "Leyendo la pedalera…", False
        self._order, self._units, self._params, self._values, self._effects, self._effectKeys = list(g.BLOCKS), {}, [], {}, [], []
        self._selected, self._name, self._slot, self._slotLabel = wb.selected_block, "", -1, ""
        p = self.pedal
        p.slot_name.connect(self.names.__setitem__)
        p.scan_done.connect(lambda: self._scan(self._scanStatus if self._scanError else "Listo", self._scanError))
        p.failed.connect(lambda area, m: area == "scan" and self._scan(m.removeprefix("⚠ "), True))
        wb.loading.connect(self._on_loading)
        wb.loaded.connect(self._refresh)
        wb.changed.connect(self._refresh)
        wb.block_selected.connect(lambda _: self._refresh(wb.working))
        wb.dirty_changed.connect(lambda _: self.stateChanged.emit())
        wb.status.connect(self._on_status)
        wb.guard.connect(self._on_guard)
        wb.busy_changed.connect(self._on_busy)

    # --- properties ---
    open, loading, guard, busy = _prop(bool, "open", stateChanged), _prop(bool, "loading", stateChanged), _prop(str, "guard", stateChanged), _prop(str, "busy", stateChanged)
    status, statusError = _prop(str, "status", stateChanged), _prop(bool, "statusError", stateChanged)
    scanStatus, scanError = _prop(str, "scanStatus", stateChanged), _prop(bool, "scanError", stateChanged)
    slot, slotLabel, name = _prop(int, "slot", stateChanged), _prop(str, "slotLabel", stateChanged), _prop(str, "name", stateChanged)
    order, units = _prop(QVariant, "order", chainChanged), _prop(QVariant, "units", chainChanged)
    selected, params = _prop(str, "selected", selectedChanged), _prop(QVariant, "params", paramsChanged)
    values, effects = _prop(QVariant, "values", valuesChanged), _prop(QVariant, "effects", effectsChanged)
    effectKeys = _prop(QVariant, "effectKeys", effectsChanged)  # unit_key of each picker row, parallel to `effects`

    @pyqtProperty(bool, notify=stateChanged)
    def dirty(self):
        return self.wb.dirty

    @pyqtProperty(bool, notify=stateChanged)
    def factory(self):
        return self.wb.factory

    @pyqtProperty(QVariant, notify=stateChanged)
    def freeSlots(self):
        return [{"slot": s, "label": g.slot_label(s)} for s in free_slots(self.names)]

    @pyqtProperty(QVariant, constant=True)
    def blocks(self):
        return list(g.BLOCKS)

    @pyqtProperty(str, constant=True)
    def dlyNote(self):
        return DLY_NOTE

    # --- model -> view ---
    def _scan(self, text, err):
        self._scanStatus, self._scanError = text, err
        self.stateChanged.emit()

    def _on_loading(self, slot):
        self._open, self._loading, self._guard = True, True, ""
        self._slot, self._slotLabel, self._name, self._units = slot, g.slot_label(slot), "", {}
        self.stateChanged.emit()
        self.chainChanged.emit()

    def _on_status(self, text, err):
        self._status, self._statusError = text.removeprefix("⚠ "), err
        self.stateChanged.emit()

    def _on_guard(self, label):
        self._guard = label
        self.stateChanged.emit()

    def _on_busy(self, what):
        self._busy = what or ""
        if what == "claude":
            self._status, self._statusError = "Claude está usando la pedalera…", False
        self.stateChanged.emit()

    def _refresh(self, preset):
        if preset is None:
            return
        wb, st = self.wb, False
        self._open, self._loading, self._slot, self._slotLabel = True, False, wb.slot, wb.label
        self._name = preset["name"]
        view = chain_view(preset)
        if (view["order"], view["units"]) != (self._order, self._units):
            self._order, self._units = view["order"], view["units"]
            self.chainChanged.emit()
        if wb.selected_block != self._selected:
            self._selected = wb.selected_block
            self.selectedChanged.emit()
        blk = preset["blocks"][self._selected]
        key = (self._selected, blk["effect"])
        if key != self._key:  # delegates survive drags: params/effects only change with block or effect
            self._key = key
            self._params = params_view(*key)
            ef = effects_for(self._selected)
            self._effects = [snap_label(e, i) for e, i in ef]
            self._effectKeys = [unit_key(**{k: a[k] for k in ("kind", "family", "speakers")}, block=self._selected) for a in (art_for(self._selected, i["name"], i.get("desc", "")) for _, i in ef)]
            self.paramsChanged.emit()
            self.effectsChanged.emit()
        if blk["params"] != self._values or not self._values:
            self._values = dict(blk["params"])
            self.valuesChanged.emit()
        self.stateChanged.emit()

    # --- view -> model ---
    @pyqtSlot(float, float, float, float, int, "QVariantList", result="QVariantList")
    def cable(self, x0, y0, x1, y1, lane, rects):
        return [[x, y] for x, y in cable_path((x0, y0), (x1, y1), [tuple(r) for r in rects], lane)]

    @pyqtSlot(int)
    def openSlot(self, slot): self.wb.request_open(slot)

    @pyqtSlot(str)
    def select(self, block): self.wb.select_block(block)

    @pyqtSlot(str)
    def toggle(self, block): self.wb.toggle(block)

    @pyqtSlot(str, int)
    def move(self, block, delta): self.wb.move(block, delta)

    @pyqtSlot(str, int)
    def moveTo(self, block, index): self.wb.move_to(block, index)

    @pyqtSlot(str, float)
    def setParam(self, name, value): self.wb.set_param(self._selected, name, value)

    @pyqtSlot(str)
    def setEffect(self, name): self.wb.set_effect(self._selected, name)

    @pyqtSlot(str, result=bool)
    def rename(self, name):
        ok = self.wb.rename(name)
        self._refresh(self.wb.working)
        return ok

    @pyqtSlot()
    def save(self): self.wb.save()

    @pyqtSlot(int)
    def saveAs(self, slot): self.wb.save_as(slot)

    @pyqtSlot()
    def discard(self): self.wb.discard()

    @pyqtSlot()
    def confirmSwitch(self):
        self._guard = ""
        self.stateChanged.emit()
        self.wb.confirm_switch()

    @pyqtSlot()
    def cancelSwitch(self):
        self._guard = ""
        self.stateChanged.emit()
        self.wb.cancel_switch()

    @pyqtSlot()
    def rescan(self):
        self._scan("Leyendo la pedalera…", False)
        self.pedal.scan(range(g.NSLOTS))

    @pyqtSlot(str, str, str, result=bool)
    def matches(self, label, name, query): return slot_matches(label, name or None, query)

    @pyqtSlot(str, result=float)
    def defaultOf(self, name):
        return next((p["default"] for p in self._params if p["name"] == name), 0.0)


# ---------- chat ----------
def chat_hint(session, global_ctx, empty):
    if session is None:
        return "Elige un slot de la lista para ver su cadena y charlar sobre él."
    if global_ctx:
        return ""
    return ("Pregúntale a Claude por este preset: qué hace cada bloque, cómo acercarlo a un sonido, qué pastilla usar." if empty
            else "Conversación anterior · se continúa" if session.restored else "")


class ChatView(QObject):
    """One chat panel: the slot chat rebinds on every slot open, the global one is fixed."""
    titleChanged, htmlChanged, lockedChanged = pyqtSignal(), pyqtSignal(), pyqtSignal()

    def __init__(self, hub, wb, global_ctx=False):
        super().__init__()
        self.hub, self.wb, self.global_ctx, self.session, self.key = hub, wb, global_ctx, None, None
        hub.running_changed.connect(lambda _: self.lockedChanged.emit())
        wb.busy_changed.connect(lambda _: self.lockedChanged.emit())
        if global_ctx:
            self._bind("global")
        else:
            wb.loading.connect(lambda s: self._bind(g.slot_label(s)))
            wb.loaded.connect(lambda _: self.titleChanged.emit())

    def _bind(self, key):
        if self.session:
            self.session.line.disconnect(self.htmlChanged)
            self.session.cleared.disconnect(self.htmlChanged)
        self.key, self.session = key, self.hub.session(key)
        self.session.line.connect(self.htmlChanged)
        self.session.cleared.connect(self.htmlChanged)
        self.titleChanged.emit()
        self.htmlChanged.emit()
        self.lockedChanged.emit()

    @pyqtProperty(str, notify=titleChanged)
    def title(self):
        if self.global_ctx:
            return "Chat general"
        name = f" {self.wb.working['name']}" if self.wb.working else ""
        return f"Chat · {self.key}{name}" if self.key else "Chat"

    @pyqtProperty(str, notify=htmlChanged)
    def html(self): return self.session.html if self.session else ""

    @pyqtProperty(str, notify=htmlChanged)
    def hint(self): return chat_hint(self.session, self.global_ctx, not (self.session and self.session.html.strip()))

    @pyqtProperty(str, notify=lockedChanged)
    def locked(self):
        return ("Espera a que termine de guardar" if self.wb.busy == "save" else
                "Claude está respondiendo…" if self.hub.active else "")

    @pyqtProperty(bool, notify=titleChanged)
    def bound(self): return self.session is not None

    @pyqtProperty(str, notify=titleChanged)
    def placeholder(self):
        return "Pide un sonido, un cambio… (Enter)" if self.global_ctx else f"Pregunta o pide un cambio sobre {self.key}… (Enter)"

    @pyqtProperty(bool, notify=lockedChanged)
    def running(self): return self.hub.active is not None

    @pyqtSlot(str)
    def send(self, text):
        text = text.strip()
        if text and self.session and not self.locked:
            p = self.wb.working if self.key != "global" else None
            self.hub.send(self.key, text, system_prompt(self.key if p else None, p, self.wb.dirty))

    @pyqtSlot()
    def reset(self):
        if self.session and not self.locked:
            self.hub.reset(self.key)


LESSONS = (("neck", "Mástil"), ("scales", "Escalas"), ("chords", "Acordes"), ("build", "Transformar"), ("theory", "Teoría"), ("tech", "Técnicas"), ("ear", "Oído"), ("compose", "Componer"))
NAMES = {**dict(LESSONS), Check.ID: Check.NAME}  # the control of each stage has a page but no place on the map: only the route opens it
PAGES = tuple(NAMES)


class TrainerView(QObject):
    """Spec 006/007: QML adapter over `audio.Listener` + `trainer.Trainer`. Holds only view state (map/page, progress toggle, readout filter, last feedback)."""
    changed, readoutChanged, lessonChanged = pyqtSignal(), pyqtSignal(), pyqtSignal()
    HELP = "Se comprueba la nota, no la cuerda."

    def __init__(self, listener, trainer):
        super().__init__()
        self.l, self.t = listener, trainer
        self._progress, self._readout, self._fb, self._help = False, {}, {"kind": "", "text": ""}, self.HELP
        self._lesson, self._judged, self.filter, self.scales = "", False, audio.ReadoutFilter(), None  # scales: set by the Shell (spec 007 B)
        self.drills, self.routine = {}, None  # {lesson: Drill}, Routine: set by wire_lessons (spec 008)
        listener.stateChanged.connect(self._state)
        listener.frame.connect(self._frame)
        listener.played.connect(self._played)
        trainer.changed.connect(self.changed)
        trainer.feedback.connect(self._feedback)

    def _state(self, _):
        self.filter = audio.ReadoutFilter()  # the listener's clock restarts with each capture
        self._show({})
        self.changed.emit()

    def _show(self, r):
        """r = filter output (None = unchanged) -> the readout dict the QML dial binds to."""
        if r is None:
            return
        if r:
            n = tr.note_name(r["midi"])
            sharp = n[0][-1] == "#"
            alt = tr.note_name(r["midi"], True) if sharp else n
            r = {"name": f"{n[0]} / {alt[0]}" if sharp else n[0], "letter": f"{n[1]} / {alt[1]}" if sharp else n[1], "octave": n[2],
                 "cents": r["cents"], "hz": r["hz"], "held": r["held"]}
        if r != self._readout:
            self._readout = r
            self.readoutChanged.emit()

    def _frame(self, f0, conf, rms, cents, midi):
        self._show(self.filter.push(f0, conf, rms, self.l.t))

    def _played(self, midi, cents, lag):
        self._judged = False
        if self._lesson == "scales" and self.scales:  # Scales emits `judged`; ScalesView holds the dial
            return self.scales.on_played(midi, cents, lag)
        if self._lesson in self.drills:
            return self.drills[self._lesson].on_played(midi, lag)
        self.t.on_played(midi, cents, lag)
        if self._judged:  # right or wrong: the dial keeps the judged note for 500 ms
            self._show(self.filter.hold(midi, self.l.t))

    def _feedback(self, kind, text):
        self._judged = self._judged or kind in ("ok", "wrong")
        self._fb = {"kind": kind, "text": text, "n": self._fb.get("n", 0) + 1}
        self.changed.emit()

    @pyqtProperty(str, notify=changed)
    def audio(self): return self.l.state

    @pyqtProperty("QVariantMap", notify=readoutChanged)
    def readout(self): return self._readout

    @pyqtProperty(str, notify=lessonChanged)  # own signal: Main.qml's `listening` binding must not re-run on every audio state change
    def lesson(self): return self._lesson  # "" = lesson map

    @pyqtProperty(str, notify=changed)
    def lastLesson(self): return self.t.lesson if self.t.lesson in PAGES else ""

    @pyqtProperty("QVariantList", notify=changed)
    def lessons(self):
        pct = tr.lesson_pct(self.t.data)
        return [{"id": i, "name": n, "open": i in PAGES, "pct": self.drills[i].pct() if i in self.drills else pct.get(i, 0)} for i, n in LESSONS]

    @pyqtSlot(str)
    def openLesson(self, lesson):
        if lesson in PAGES:
            self._stop_all()
            self._lesson = lesson
            if lesson != Check.ID:  # nothing to continue from the map
                self.t.setLesson(lesson)
            self.lessonChanged.emit()
            self.changed.emit()

    def open_at(self, lesson, ex):
        """Opens a lesson on one exercise -> its model."""
        self.openLesson(lesson)
        model = self.t if lesson == "neck" else self.scales if lesson == "scales" else self.drills[lesson]
        model.choose(ex)
        return model

    def _stop_all(self):
        self.t.stop()
        for d in (self.scales, *self.drills.values()):
            if d:
                d.stop()

    @pyqtSlot()
    def back(self):
        if self._lesson:
            self._stop_all()
            self._lesson, self._progress = "", False
            self.lessonChanged.emit()
            self.changed.emit()

    @pyqtProperty(bool, constant=True)
    def wetHint(self): return tr.WET_SOURCE

    @pyqtProperty(int, notify=changed)
    def exercise(self): return self.t.exercise

    @pyqtProperty(bool, notify=changed)
    def running(self): return self.t.running

    @pyqtProperty(int, notify=changed)
    def zone(self): return self.t.zone

    @pyqtProperty(str, notify=changed)
    def notes(self): return self.t.notes

    @pyqtProperty("QVariantList", notify=changed)
    def strings(self): return self.t.strings

    @pyqtProperty(bool, notify=changed)
    def progress(self): return self._progress

    @pyqtProperty(str, notify=changed)
    def summary(self): return self.t.summary

    @pyqtProperty(str, notify=changed)
    def error(self): return self.t.error

    @pyqtProperty("QVariantMap", notify=changed)
    def feedbackLine(self): return self._fb

    @pyqtProperty(float, notify=changed)
    def elapsed(self): return self.t.elapsed()

    @pyqtProperty("QVariantMap", notify=changed)
    def counters(self): return {"hits": self.t.hits, "misses": self.t.misses, "streak": self.t.streak, "best": self.t.best}

    @pyqtProperty("QVariantMap", notify=changed)
    def question(self):
        q = self.t.q
        if not q:
            return {}
        out = {"ex": q["ex"], "name": q["name"][0], "letter": q["name"][1], "s": q["s"], "ord": tr.ordinal(q["s"]), "wait": q["wait"]}
        if q["ex"] == 2:
            out["count"] = f"Cuerda {tr.ordinal(q['s'])}: {len(q['found'])} de {len(q['need'])}"
        return out

    @pyqtProperty(int, notify=changed)
    def activeString(self):
        q = self.t.q
        return q["s"] if q and q["ex"] in (1, 2) else 0

    @pyqtProperty("QVariantList", notify=changed)
    def targets(self):
        q, out = self.t.q, []
        if q and q["ex"] == 3:
            out.append({"s": q["s"], "f": q["f"], "kind": "dot"})
        if q and q["ex"] == 2:
            for s in q["done"]:
                out += [{"s": s, "f": f, "kind": "found"} for f in range(self.t.zone + 1) if tr.note_at(s, f) % 12 == q["pc"]]
            out += [{"s": q["s"], "f": f, "kind": "found"} for f in q["found"]]
        if q and q.get("wait") and q.get("hit"):
            out.append({"s": q["hit"][0], "f": q["hit"][1], "kind": "found"})
        if not q:
            out += [{"s": s, "f": f, "kind": "found"} for s, f in self.t.done_found]
        out += [{"s": s, "f": f, "kind": "ring"} for s, f in self.t.rings]
        return out

    @pyqtProperty("QVariantList", notify=changed)
    def heat(self): return self.t.heat() if self._progress else []

    @pyqtProperty("QVariantList", notify=changed)
    def weakest(self): return self.t.weakest()

    @pyqtProperty(str, notify=changed)
    def help(self): return self._help

    @pyqtSlot(int)
    def choose(self, ex): self.t.choose(ex)

    @pyqtSlot()
    def start(self):
        self._progress, self._fb = False, {"kind": "", "text": "", "n": self._fb.get("n", 0)}
        self.t.start()

    @pyqtSlot()
    def stop(self): self.t.stop()

    @pyqtSlot()
    def skip(self): self.t.skip()

    @pyqtSlot(int)
    def setZone(self, z): self.t.setZone(z)

    @pyqtSlot(str)
    def setNotes(self, n): self.t.setNotes(n)

    @pyqtSlot(int)
    def toggleString(self, s): self.t.toggleString(s)

    @pyqtSlot(int, int)
    def practice(self, s, f):
        self._progress = False
        self.t.practice(s, f)

    @pyqtSlot(int, int)
    def resetStats(self, s=0, f=0): self.t.resetStats(s, f)

    @pyqtSlot()
    def toggleProgress(self):
        if not self.t.running:
            self._progress = not self._progress
            self.changed.emit()

    @pyqtSlot(int, int)
    def posInfo(self, s, f):
        n, st = tr.note_name(tr.note_at(s, f)), self.t.stats.get(tr.key(s, f))
        extra = f": {st['hit']} de {st['hit'] + st['miss']}" if st and st["hit"] + st["miss"] else ""
        self._help = f"{n[0]} {n[2]} ({n[1]}), {tr.ordinal(s)} cuerda traste {f}{extra}"
        self.changed.emit()

    @pyqtSlot()
    def retry(self):
        self.l.stop()
        self.l.start()

    @pyqtSlot(bool)
    def setListening(self, on):
        self.l.start() if on else self.l.stop()
        if not on:  # metronome, backing and run end with the tab / window
            for d in (self.scales, *self.drills.values()):
                if d:
                    d.stop()
        if self.routine:
            self.routine.timer.start() if on else self.routine.timer.stop()
            self.routine.save()


LANE_MS = 200  # = theme lane_ms
KEY_ROWS = [[{"label": n, "pc": pc, "flat": fl} for n, fl in ((a, False), (b, True))] if a != b else [{"label": a, "pc": pc, "flat": False}]
            for pc, (a, b) in enumerate((("Do", "Do"), ("Do#", "Reb"), ("Re", "Re"), ("Re#", "Mib"), ("Mi", "Mi"), ("Fa", "Fa"), ("Fa#", "Solb"),
                                         ("Sol", "Sol"), ("Sol#", "Lab"), ("La", "La"), ("La#", "Sib"), ("Si", "Si")))]


class ScalesView(QObject):
    """Spec 007 phase B: QML adapter over `scales.Scales` (context `scalesView`). View state only; neck marks are derived here from the pure logic."""
    changed = pyqtSignal()

    def __init__(self, scales, tview):
        super().__init__()
        self.s, self.tv = scales, tview
        scales.changed.connect(self.changed)
        scales.judged.connect(lambda m: tview._show(tview.filter.hold(m, tview.l.t)))
        tview.changed.connect(self.changed)

    # ---- settings
    @pyqtProperty("QVariantList", constant=True)
    def keyRows(self): return KEY_ROWS

    @pyqtProperty("QVariantList", constant=True)
    def scaleList(self): return [{"id": k, "name": v} for k, v in sc.NAMES.items()]

    @pyqtProperty(int, notify=changed)
    def root(self): return self.s.root

    @pyqtProperty(bool, notify=changed)
    def flat(self): return self.s.flat

    @pyqtProperty(str, notify=changed)
    def scale(self): return self.s.scale

    @pyqtProperty(str, notify=changed)
    def scaleName(self): return sc.NAMES[self.s.scale]

    @pyqtProperty(str, notify=changed)
    def keyName(self): return sc.spell(self.s.root, self.s.flat, self.s.scale)[0][0]

    @pyqtProperty(int, notify=changed)
    def box(self): return self.s.box

    @pyqtProperty(int, notify=changed)
    def boxCount(self): return sc.box_count(self.s.scale)

    @pyqtProperty(str, notify=changed)
    def view(self): return self.s.view

    @pyqtProperty(int, notify=changed)
    def exercise(self): return self.s.exercise

    @pyqtProperty(int, notify=changed)
    def bpm(self): return self.s.bpm

    @pyqtProperty(int, notify=changed)
    def sub(self): return self.s.sub

    @pyqtProperty(bool, notify=changed)
    def running(self): return self.s.running

    @pyqtProperty(bool, notify=changed)
    def calibrating(self): return self.s.calibrating

    @pyqtProperty(bool, notify=changed)
    def needsCalibration(self): return self.s.needs_calibration()

    @pyqtProperty(int, notify=changed)
    def latMs(self): return -1 if self.s.lat_ms is None else self.s.lat_ms

    @pyqtProperty(str, notify=changed)
    def calibMsg(self): return self.s.calib_msg

    @pyqtProperty(str, notify=changed)
    def error(self): return self.s.error or self.s.t.error

    @pyqtProperty(bool, notify=changed)
    def noAudio(self): return self.tv.audio == "error"

    @pyqtProperty(int, notify=changed)
    def lit(self):
        """Beat light = the click delayed by lat_ms (Metronome.light); -1 = none."""
        return self.s.lit

    @pyqtProperty(str, constant=True)
    def help(self): return sc.Scales.HELP

    # ---- card
    @pyqtProperty(str, notify=changed)
    def title(self): return f"{self.keyName} {sc.SHORT[self.s.scale]}"

    @pyqtProperty("QVariantList", notify=changed)
    def notes(self):
        sp, dg = sc.spell(self.s.root, self.s.flat, self.s.scale), sc.degree_names(self.s.scale)
        return [{"name": n, "letter": le, "deg": d, "root": i == 0} for i, ((n, le), d) in enumerate(zip(sp, dg))]

    @pyqtProperty(str, notify=changed)
    def stepText(self):
        s = self.s
        return f"{s.dq if s.exercise == 3 else s.i} / {sc.DEG_RUN if s.exercise == 3 else len(s.seq)}" if s.running and not s.calibrating else ""

    @pyqtProperty(int, notify=changed)
    def errors(self): return self.s.errors

    @pyqtProperty("QVariantMap", notify=changed)
    def question(self):
        q = self.s.q
        return {"deg": q["deg"], "in": f"en {self.keyName} {sc.SHORT[self.s.scale]}", "wait": self.s.wait} if q else {}

    @pyqtProperty("QVariantList", notify=changed)
    def summaryText(self):
        m = self.s.summary
        if not m:
            return []
        out = [f"{m['done']} de {m['total']}", f"{m['errors']} fallos"]
        if "ontime" in m:
            out.append(f"a tiempo {m['ontime']} %")
        if m.get("best"):
            out.append(f"Mejor: {m['best']} BPM")
        return out

    @pyqtProperty("QVariantList", notify=changed)
    def boxMarks(self):
        out = []
        for k in range(1, self.boxCount + 1):
            m, runs, clean = self.s.box_mark(k)
            out.append({"mark": m, "tip": f"Caja {k}: {runs} vueltas, {clean} limpia"})
        return out

    @pyqtProperty("QVariantList", notify=changed)
    def lane(self):
        return [{"ms": max(-LANE_MS, min(LANE_MS, o)), "kind": "ok" if sc.on_time(o) else "early" if o < 0 else "late"} for o in self.s.offsets]

    @pyqtProperty(str, notify=changed)
    def about(self):
        """What a box is, while nothing runs."""
        s = self.s
        if s.running or s.exercise == 3:
            return ""
        lo, hi = sc.span(sc.box(s.root, s.scale, s.box))
        return (f"La escala recorre el mástil en {self.boxCount} cajas: las mismas notas, cada caja en otra zona. "
                f"Estás en la {s.box} (trastes {lo} a {hi}). Cambia con los números o con ← →.")

    @pyqtProperty(int, notify=changed)
    def nextBox(self):
        """The box to go on with after a run; 0 = nothing to offer."""
        s = self.s
        return s.box % self.boxCount + 1 if s.summary and not s.running and s.exercise != 3 else 0

    @pyqtSlot()
    def goOn(self):
        if self.nextBox:
            self.s.setBox(self.nextBox)
            self.start()

    # ---- neck
    def _boxes(self):
        s = self.s
        if s.exercise == 3:
            return None, None, ""
        a = sc.box(s.root, s.scale, s.box)
        if s.exercise == 4:
            k, b = sc.partner(s.root, s.scale, s.box)
        else:
            k = s.box + 1 if s.box < self.boxCount else s.box - 1
            b = sc.box(s.root, s.scale, k)
        return a, b, k

    @pyqtProperty("QVariantMap", notify=changed)
    def boxInfo(self):
        a, b, k = self._boxes()
        if a is None:
            return {}
        (lo, hi), (nlo, nhi) = sc.span(a), sc.span(b)
        return {"lo": lo, "hi": hi, "label": f"Caja {self.s.box}", "nlo": nlo, "nhi": nhi, "nlabel": f"caja {k}"}

    @pyqtProperty("QVariantList", notify=changed)
    def marks(self):
        s = self.s
        a, b, _ = self._boxes()
        if a is None:
            return []
        inbox = set(a) | (set(b) if s.exercise == 4 else set())
        both = set(sc.shared(a, b))
        sp, dg = sc.spell(s.root, s.flat, s.scale), sc.degree_names(s.scale)
        label = {p: (sp[i][0] if s.view == "notes" else dg[i] if s.view == "degrees" else "") for i, p in enumerate(sc.pcs(s.root, s.scale))}
        nxt = s.seq[s.i] if s.running and not s.calibrating and s.i < len(s.seq) else None
        out = []
        for st in range(1, 7):
            for f in range(tr.FRETS + 1):
                pc = tr.note_at(st, f) % 12
                if pc not in label:
                    continue
                kind = "next" if (st, f) == nxt else ("root" if pc == s.root else "scale") if (st, f) in inbox else "out"
                out.append({"s": st, "f": f, "kind": kind, "label": label[pc] if kind != "out" else "", "root": pc == s.root, "shared": (st, f) in both})
        return out

    @pyqtProperty("QVariantList", notify=changed)
    def targets(self):
        s = self.s
        out = [{"s": p[0], "f": p[1], "kind": "found", "notch": k or ""} for p, k in s.done]
        return out + [{"s": st, "f": f, "kind": "ring"} for st, f in s.rings]

    # ---- slots
    @pyqtSlot(int, bool)
    def setKey(self, pc, flat): self.s.setKey(pc, flat)

    @pyqtSlot(str)
    def setScale(self, v): self.s.setScale(v)

    @pyqtSlot(int)
    def setBox(self, k): self.s.setBox(k)

    @pyqtSlot(int)
    def stepBox(self, d): self.s.setBox(self.s.box + d)

    @pyqtSlot(str)
    def setView(self, v): self.s.setView(v)

    @pyqtSlot()
    def cycleView(self): self.s.setView(sc.VIEWS[(sc.VIEWS.index(self.s.view) + 1) % 3])

    @pyqtSlot(int)
    def setBpm(self, v): self.s.setBpm(v)

    @pyqtSlot(int)
    def nudgeBpm(self, d): self.s.setBpm(self.s.bpm + d)

    @pyqtSlot(int)
    def setSub(self, v): self.s.setSub(v)

    @pyqtSlot(int)
    def choose(self, ex): self.s.choose(ex)

    @pyqtSlot()
    def start(self):
        if self.tv.audio != "error":
            self.s.start()

    @pyqtSlot()
    def stop(self): self.s.stop()

    @pyqtSlot()
    def recalibrate(self): self.s.recalibrate()

    @pyqtSlot(int, int)
    def boxHere(self, st, f):
        """Context menu: set the box that contains this position (the first one found, lowest number)."""
        for k in range(1, self.boxCount + 1):
            if (st, f) in sc.box(self.s.root, self.s.scale, k):
                return self.s.setBox(k)


class DrillView(QObject):
    """Spec 008: one QML adapter (context `drill`) for the open `drills.Drill` lesson."""
    changed, goalChanged = pyqtSignal(), pyqtSignal()

    def __init__(self, tview):
        super().__init__()
        self.tv = tview
        tview.lessonChanged.connect(self._sync)
        tview.changed.connect(self.changed)
        tview.l.struck.connect(lambda: self.d and self.d.on_struck())
        tview.l.chord.connect(lambda st, lag: self.d and self.d.on_chord(st, lag))
        tview.l.frame.connect(self._frame)
        for d in tview.drills.values():
            d.changed.connect(self._sync)
            d.judged.connect(lambda m: tview._show(tview.filter.hold(m, tview.l.t)))

    @property
    def d(self):
        return self.tv.drills.get(self.tv._lesson)

    def _sync(self):
        self.tv.l.want_chords = bool(self.d and self.d.running and self.d.wants_chords)
        self.changed.emit()
        self.goalChanged.emit()

    def _frame(self, f0, conf, rms, cents, midi):
        if self.d and self.d.running:
            self.d.on_frame(f0, conf, rms, self.tv.l.t)
            if self.d.ID == "tech" and self.d.exercise <= 2:
                self.goalChanged.emit()

    @pyqtProperty("QVariantMap", notify=changed)
    def v(self):
        """Everything the page shows; {} while another kind of page is open."""
        d = self.d
        if not d:
            return {}
        card = d.card()
        total = d.n if d.exercise in d.CLICK or (d.ID == "chords" and d.exercise == 3) else d.LEN
        return {"id": d.ID, "name": d.NAME, "help": d.HELP, "exercises": list(d.EXERCISES), "exercise": d.exercise, "options": d.options(), "running": d.running,
                "wait": d.wait, "calibrating": d.calibrating, "heard": len(d.onsets), "needsCalibration": d.needs_calibration(), "click": d.exercise in d.CLICK, "bpm": d.bpm, "lit": d.lit,
                "title": card["title"], "sub": card["sub"], "body": d.body(), "reading": d.reading, "chips": d.chips(), "choices": d.choices(), "actions": d.actions(),
                "fb": d.fb, "step": f"{d.n} de {total}" if d.running and total == d.LEN and not d.more() else "", "summary": d.summary, "note": d.note,
                "error": d.t.error or d.scales.error, "canSkip": bool(d.running and d.q and "key" in d.q),
                "lane": [{"ms": max(-LANE_MS, min(LANE_MS, o)), "kind": "ok" if sc.on_time(o) else "early" if o < 0 else "late"} for o in d.offsets[-32:]],
                "hasLane": d.exercise in d.CLICK and d.ID not in ("compose", Check.ID)}

    @pyqtProperty("QVariantList", notify=changed)
    def marks(self): return self.d.marks() if self.d else []

    @pyqtProperty("QVariantList", notify=changed)
    def targets(self): return self.d.targets() if self.d else []

    @pyqtProperty("QVariantMap", notify=goalChanged)
    def goal(self): return self.d.goal() if self.d and self.d.ID == "tech" else {}

    @pyqtSlot(int)
    def choose(self, ex): self.d and self.d.choose(ex)

    @pyqtSlot(str, int)
    def setOption(self, name, i): self.d and self.d.pick_opt(name, i)

    @pyqtSlot(int)
    def nudgeBpm(self, by): self.d and self.d.exercise in self.d.CLICK and self.d.setBpm(self.d.bpm + by)

    @pyqtSlot()
    def toggle(self):
        if self.d and self.d.running:
            self.d.stop()
        elif self.d and (self.tv.audio != "error" or self.d.choices()):
            self.d.start()

    @pyqtSlot()
    def stop(self): self.d and self.d.stop()

    @pyqtSlot()
    def skip(self): self.d and self.d.skip()

    @pyqtSlot(str)
    def act(self, name): self.d and self.d.act(name)

    @pyqtSlot(int)
    def answer(self, i): self.d and self.d.answer(i)


class TodayView(QObject):
    """Spec 008 E: QML adapter (context `today`) over `routine.Routine`."""
    changed = pyqtSignal()

    def __init__(self, tview):
        super().__init__()
        self.tv, self.r = tview, tview.routine
        self.r.changed.connect(self.changed)
        self.r.opened.connect(self._open)
        tview.lessonChanged.connect(self.changed)

    def _ex(self, lesson, n):
        names = list(tr.EXERCISES.values()) if lesson == "neck" else list(sc.EXERCISES.values()) if lesson == "scales" else self.tv.drills[lesson].EXERCISES
        return {"lesson": dict(LESSONS)[lesson], "ex": names[n - 1]}

    def _open(self, lesson, ex):
        self.tv.open_at(lesson, ex)
        if lesson == "scales":
            self.tv.scales.setBox(self.tv.scales.rest_box())  # each session moves on along the neck

    @pyqtProperty("QVariantList", notify=changed)
    def plan(self): return [self._ex(*b) for b in (self.r.blocks or self.r.plan())]

    @pyqtProperty("QVariantMap", notify=changed)
    def now(self):
        r = self.r
        if not r.blocks:
            return {}
        return {"i": r.i + 1, "n": len(r.blocks), "left": f"{r.left // 60}:{r.left % 60:02d}", **self._ex(*r.blocks[r.i])}

    @pyqtProperty(str, notify=changed)
    def line(self):
        m, s = self.r.minutes(), self.r.streak()
        done = "Sesión terminada. " if self.r.done else ""
        return done + (f"Hoy llevas {m} min" if m else "Hoy aún no has tocado") + (f" · {s} {'día' if s == 1 else 'días'} seguidos" if s > 1 else "")

    @pyqtSlot()
    def start(self): self.r.start()

    @pyqtSlot()
    def next(self):
        self.r.next()
        if not self.r.blocks:
            self.tv.back()

    @pyqtSlot()
    def end(self): self.r.end()


class PathView(QObject):
    """spec 013: QML adapter (context `route`) over `path`: the ordered steps, the next one and the one being practised."""
    changed, stepsChanged = pyqtSignal(), pyqtSignal()
    MAX = 30  # questions in a row on one step: then it is left for another day and the route goes on
    END_MS, GO_MS = 500, 4000  # the last answer stays on screen (shorter than the wait for the next question), then time to read what comes next

    def __init__(self, tview):
        super().__init__()
        self.tv, self.cur, self.opening = tview, None, False
        self.got = 0  # parts of the open step already celebrated
        for d in tview.drills.values():
            d.more = self._more
        self.was, self.leaving = False, ""  # was: the step needs no "done" any more; leaving: "" | "end" (stopping the run) | "go" (counting down)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self._tick)
        tview.lessonChanged.connect(self._moved)
        tview.routine.changed.connect(self.changed)
        for m in (tview, tview.scales, *tview.drills.values()):
            m.changed.connect(self.changed)
            m.changed.connect(self._check)

    @property
    def data(self): return self.tv.t.data

    def _running(self): return any(m.running for m in (self.tv.t, self.tv.scales, *self.tv.drills.values()))

    def _drill(self):
        """The open step's lesson, unless the learner changed what is asked. Never a control: it is left by hand, to read the advice and try again."""
        if self._control():
            return None
        s, d = self.cur, self.cur and self.tv.drills.get(self.cur.lesson)
        return d if d and not self.tv.routine.blocks and d.exercise == s.ex and all(d.meta.get(k) == v for k, v in s.opts.items()) else None

    def _control(self): return bool(self.cur and self.cur.lesson == Check.ID)

    def _tested(self):
        """The test of a control has just been passed and its free take is still to play."""
        return self.tv.drills[Check.ID].exercise == 2 and not path.done(self.cur, self.data)

    def _more(self):
        """A run of the open step goes on until its goal, up to MAX questions."""
        d = self._drill()
        return bool(d and d.n < self.MAX and not path.done(self.cur, self.data))

    def _target(self):
        """Where the route goes from here: the first step still to learn, or past this one if it is being left for later."""
        return path.following(self.data, None if path.done(self.cur, self.data) else self.cur)

    def _check(self):
        """The goal of the open step has just been reached: end the run and go to the next one. Same for one part of it (a scale box, a pair of chords)."""
        if self.leaving == "go" and self._running():  # they started again: they want to stay
            self.stay()
        elif self.cur and not (self._control() or self.was or self.leaving or self.opening or self.tv.routine.blocks) and path.done(self.cur, self.data):
            self.was, self.leaving = True, "end"
            self.timer.start(self.END_MS)
        elif not self.leaving and (d := self._drill()) and d.ended and not d.running and self._target():  # a whole run without the goal, or a review: go on too
            d.ended, self.was, self.leaving = False, True, "go"
            self.timer.start(self.GO_MS)
            self.changed.emit()
        elif (self.cur and path.part(self.cur) and not (self.was or self.leaving or self.opening or self.tv.routine.blocks or self._running())
              and (n := path.count(self.cur, self.data)) > self.got and (not self._control() or self._tested())):
            self.got, self.leaving = n, "go"
            self.timer.start(self.GO_MS)
            self.changed.emit()

    def _tick(self):
        if self.leaving == "go":
            return self.go()
        self.tv._stop_all()
        self.leaving = "go" if self._target() else ""
        if self.leaving:
            self.timer.start(self.GO_MS)
        self.changed.emit()

    @pyqtSlot()
    def go(self):
        """What the bar announces: the next step, or the next part of this one."""
        self.goOn() if self.was else self.open(self.cur.id)

    def _coming(self):
        if self.leaving != "go":
            return ""
        head = "¡Paso conseguido!" if path.done(self.cur, self.data) else "Por hoy basta, este paso volverá a salir."
        return f"{head} Pasamos a: {self._target().title}" if self.was else f"¡Conseguido! Ahora, {path.part(self.cur)}"

    @pyqtSlot()
    def stay(self):
        self.timer.stop()
        if d := self._drill():
            d.ended = False
        self.leaving = ""
        self.changed.emit()

    def _moved(self):
        self.timer.stop()
        self.leaving = ""
        if not self.opening:
            self.cur = None
        self.stepsChanged.emit()
        self.changed.emit()

    def _row(self, s):
        marked = s.id in self.data.get("path", {}).get("known", [])
        return {"id": s.id, "title": s.title, "why": s.why, "lesson": NAMES[s.lesson], "glyph": s.lesson, "done": path.done(s, self.data), "read": s.read is not None,
                "count": "Ya te lo sabes" if marked else f"{path.count(s, self.data)} de {s.need} {s.unit}", "marked": marked}

    @pyqtProperty("QVariantList", notify=stepsChanged)
    def steps(self):
        out = []
        for n, (name, group) in enumerate(path.STAGES, 1):
            rows = [self._row(s) for s in group]
            out += [{**r, "n": len(out) + i, "stage": f"{n}. {name}  ·  {sum(x['done'] for x in rows)} de {len(rows)}" if i == 1 else ""} for i, r in enumerate(rows, 1)]
        return out

    @pyqtProperty("QVariantMap", notify=stepsChanged)
    def next(self):
        """The first step still to learn; {} = all done."""
        s = path.following(self.data)
        return {**self._row(s), "i": path.STEPS.index(s), "total": len(path.STEPS)} if s else {}

    @pyqtProperty("QVariantMap", notify=changed)
    def now(self):
        """The step being practised; {} outside the route."""
        if not self.cur or self.tv.routine.blocks:
            return {}
        d = self.tv.drills.get(self.cur.lesson)
        return {**self._row(self.cur), "reading": bool(d and d.reading), "to": self._coming(), "free": self._control() and not d.running}

    def _open(self, s, ex, opts=None):
        self.tv.routine.end()  # one guide at a time
        self.cur, self.opening, self.was, self.got = s, True, path.done(s, self.data), path.count(s, self.data)
        path.apply(s, self.tv.open_at(s.lesson, ex), opts)
        self.opening = False
        self.changed.emit()

    @pyqtSlot(str)
    def open(self, i):
        s = path.BY_ID.get(i)
        if s and s.lesson == Check.ID:  # what the stage is good for, then the test, then the free take
            tested = path.ready(s, self.data, s.keys[0])
            return self._open(s, Check.FREE if tested else 2) if tested or s is self.cur else self.read(i)
        if s:
            self._open(s, s.ex)

    @pyqtSlot(str)
    def read(self, i):
        s = path.BY_ID.get(i)
        if s and s.read is not None:
            self._open(s, self.tv.drills[s.lesson].READ, s.read)

    @pyqtSlot()
    def goOn(self):
        s = self._target()
        self.open(s.id) if s else self.tv.back()

    @pyqtSlot(str, bool)
    def mark(self, i, on):
        if i in path.BY_ID:
            path.mark(path.BY_ID[i], self.data, on)
            self.tv.t._save()
            self.stepsChanged.emit()
            self.changed.emit()


def wire_lessons(tview, player):
    """Builds the spec 008 lessons and their views: shared by the Shell and the QML smoke test. Needs tview.scales."""
    tview.drills = {c.ID: c(tview.t, tview.scales, player) for c in (Chords, Build, Theory, Technique, Ear, Compose, Check)}
    count = {"neck": len(tr.EXERCISES), "scales": len(sc.EXERCISES), **{k: len(d.EXERCISES) - bool(d.READ) for k, d in tview.drills.items() if k != Check.ID}}
    models = {"neck": tview.t, "scales": tview.scales, **tview.drills}
    cur = lambda: (tview._lesson, models[tview._lesson].exercise, models[tview._lesson].running) if tview._lesson else ("", 0, False)  # noqa: E731
    tview.routine = Routine(tview.t, count, lambda: {x["id"]: x["pct"] for x in tview.lessons}, cur)
    route = PathView(tview)
    tview.drills[Check.ID].review.connect(route.open)
    return DrillView(tview), TodayView(tview), route
