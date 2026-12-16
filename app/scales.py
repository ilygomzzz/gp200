"""Scales block (spec 007 phase B): pure scale / box / degree logic, the metronome and the `Scales` exercise model. Never touches the pedal."""
import re
import time
from datetime import date
from pathlib import Path
from statistics import median

from PyQt6.QtCore import QObject, QTimer, QUrl, Qt, pyqtSignal

import trainer as tr

ASSETS = Path(__file__).resolve().parent / "assets"
SOLF, ALPHA, NATPC = ("Do", "Re", "Mi", "Fa", "Sol", "La", "Si"), ("C", "D", "E", "F", "G", "A", "B"), (0, 2, 4, 5, 7, 9, 11)
# id -> (intervals, letter index of each note: 7-note scales walk consecutive letters, pentatonics/blues borrow their parent's)
SCALES = {
    "maj": ((0, 2, 4, 5, 7, 9, 11), (0, 1, 2, 3, 4, 5, 6)), "min": ((0, 2, 3, 5, 7, 8, 10), (0, 1, 2, 3, 4, 5, 6)),
    "pmaj": ((0, 2, 4, 7, 9), (0, 1, 2, 4, 5)), "pmin": ((0, 3, 5, 7, 10), (0, 2, 3, 4, 6)),
    "blues": ((0, 3, 5, 6, 7, 10), (0, 2, 3, 4, 4, 6)),
    "dor": ((0, 2, 3, 5, 7, 9, 10), (0, 1, 2, 3, 4, 5, 6)), "phr": ((0, 1, 3, 5, 7, 8, 10), (0, 1, 2, 3, 4, 5, 6)),
    "lyd": ((0, 2, 4, 6, 7, 9, 11), (0, 1, 2, 3, 4, 5, 6)), "mix": ((0, 2, 4, 5, 7, 9, 10), (0, 1, 2, 3, 4, 5, 6)),
    "loc": ((0, 1, 3, 5, 6, 8, 10), (0, 1, 2, 3, 4, 5, 6)), "hmin": ((0, 2, 3, 5, 7, 8, 11), (0, 1, 2, 3, 4, 5, 6)),
}
NAMES = {"maj": "Mayor (jónico)", "min": "Menor natural (eólico)", "pmaj": "Pentatónica mayor", "pmin": "Pentatónica menor", "blues": "Blues",
         "dor": "Dórico", "phr": "Frigio", "lyd": "Lidio", "mix": "Mixolidio", "loc": "Locrio", "hmin": "Menor armónica"}
SHORT = {"maj": "mayor", "min": "menor", "pmaj": "pentatónica mayor", "pmin": "pentatónica menor", "blues": "blues", "dor": "dórico", "phr": "frigio",
         "lyd": "lidio", "mix": "mixolidio", "loc": "locrio", "hmin": "menor armónica"}
BASE_DEG = {0: "1", 1: "♭2", 2: "2", 3: "♭3", 4: "3", 5: "4", 6: "♭5", 7: "5", 8: "♭6", 9: "6", 10: "♭7", 11: "7"}
VIEWS, DEG_RUN, ADVANCE_MS, LAT_MAX, CALIB_BEATS = ("notes", "degrees", "none"), 10, 600, 600, 8
BPM_MIN, BPM_MAX = 40, 200
EXERCISES = {1: "Arriba y abajo", 2: "Metrónomo", 3: "Grado", 4: "Unir cajas"}
DEFAULT_META = {"root": 9, "flat": False, "scale": "pmin", "box": 1, "view": "notes", "bpm": 60, "sub": 1, "lat_ms": None, "lat_dev": "", "exercise": 1}


# ---- pure logic
def pcs(root, scale):
    return [(root + i) % 12 for i in SCALES[scale][0]]


def _acc(d):
    d = (d + 6) % 12 - 6
    return "#" * d if d > 0 else "b" * -d


def spell(root_pc, flat, scale):
    """-> [(solfège, letter)] per scale note, spelled from the picked root letter (D2): Solb mayor = Solb Lab Sib Dob Reb Mib Fa."""
    root_pc %= 12
    if root_pc in NATPC:
        r = NATPC.index(root_pc)
    else:
        r = NATPC.index((root_pc + 1) % 12) if flat else NATPC.index((root_pc - 1) % 12)
    out = []
    for iv, li in zip(*SCALES[scale]):
        i = (r + li) % 7
        a = _acc((root_pc + iv) % 12 - NATPC[i])
        out.append((SOLF[i] + a, ALPHA[i] + a))
    return out


def degree_names(scale):
    names = [BASE_DEG[i] for i in SCALES[scale][0]]
    return [("♯4" if scale == "lyd" and n == "♭5" else n) for n in names]


def degree_pcs(root, scale, deg):
    """pitch class of the degree named `deg` ("♭7", "5"...) in that scale."""
    return pcs(root, scale)[degree_names(scale).index(deg)]


def box_count(scale):
    return 5 if len(SCALES[scale][0]) <= 6 else 7


def _walk(root, scale, k):
    """Unshifted pitch walk of box k in one fixed frame per key (box count + 1 = box 1 an octave up), so neighbours share positions."""
    iv = SCALES["pmin" if scale == "blues" else scale][0]
    n, nps = len(iv), 2 if len(iv) == 5 else 3
    base = 40 + (root - 4) % 12  # pitch of the root on string 6 (fret r)
    out = []
    for j in range(6 * nps):
        t = k - 1 + j
        s = 6 - j // nps
        out.append((s, base + iv[t % n] + 12 * (t // n) - tr.TUNING[s - 1]))
    if scale == "blues":  # the b5 sits a fret above the 4th, on its string
        out = [q for s, f in out for q in ([(s, f), (s, f + 1)] if (tr.note_at(s, f) - root) % 12 == 5 else [(s, f)])]
    return out


def _lift(root, scale):
    """One octave shift for the whole key (never per box, so neighbours keep sharing): up when box 1 would start below the nut."""
    return 12 if min(f for _, f in _walk(root, scale, 1)) < 0 else 0


def _fret_range(root, scale, w):
    sh = _lift(root, scale)  # shortcut: notes past fret 24 are dropped, so the top boxes of some keys are partial; upgrade = an octave-down box variant
    return [(s, f + sh) for s, f in w if 0 <= f + sh <= tr.FRETS]


def box(root, scale, k):
    """Pitch-walk box k (1-based) -> [(s, f)] in ascending pitch order: 2 notes per string for pentatonics/blues, 3 for 7-note scales."""
    return _fret_range(root, scale, _walk(root, scale, k))


def span(b):
    return min(f for _, f in b), max(f for _, f in b)


def shared(a, b):
    return [p for p in a if p in set(b)]


def partner(root, scale, k):
    """Box a connect run joins to box k: k+1; after the last box, box 1 an octave higher (cut at fret 24)."""
    if k < box_count(scale):
        return k + 1, box(root, scale, k + 1)
    return 1, _fret_range(root, scale, _walk(root, scale, k + 1))  # box 1 an octave up, cut at the last fret


def run_seq(b):
    return list(b) + list(reversed(b))[1:]


def connect_seq(root, scale, k):
    a, (_, b) = box(root, scale, k), partner(root, scale, k)
    d = list(reversed(b))
    if tr.note_at(*d[0]) == tr.note_at(*a[-1]):
        d = d[1:]
    return list(a) + d


def judge_seq(seq, i, midi):
    """'hit' (the expected note) | 'repeat' (the previous right note again: a ringing re-trigger, ignored) | 'wrong'."""
    if midi == tr.note_at(*seq[i]):
        return "hit"
    return "repeat" if i > 0 and midi == tr.note_at(*seq[i - 1]) else "wrong"


def timing(t_onset, t0, period, i, lat_ms):
    """Offset (ms, negative = pronto) of note i against the click grid; the click is heard lat_ms after it is played."""
    return (t_onset - lat_ms / 1000.0 - (t0 + i * period)) * 1000.0


ON_MS = 50


def on_time(ms):
    return abs(ms) <= ON_MS


def calibrate(onsets, clicks, period=1.0):
    """Median onset-minus-click offset (ms), or None unless 5 onsets agree within 60 ms of it and they are most of what was heard. Negative = played before the click: the caller rejects it."""
    offs = [((o - clicks[0] + 0.1) % period - 0.1) * 1000 for o in onsets if clicks[0] - 0.1 <= o < clicks[-1] + period - 0.1]
    near = [o for o in offs if abs(o - median(offs)) <= 60]  # a stray or late hit doesn't spoil the rest
    if len(near) < 5 or len(near) <= len(offs) / 2:
        return None
    return min(LAT_MAX, round(median(near)))


def valid(d):
    """Shape check of the `scales` block of trainer.json."""
    if not isinstance(d, dict):
        return False
    box_, deg, meta = d.get("box", {}), d.get("deg", {}), d.get("meta", {})
    if not (isinstance(box_, dict) and isinstance(deg, dict) and isinstance(meta, dict)):
        return False
    ints = lambda v, ks: isinstance(v, dict) and all(type(v.get(x, 0)) is int for x in ks)  # noqa: E731
    lat = meta.get("lat_ms")
    return (all(re.fullmatch(r"[a-z]+:[1-7]", k) and k.split(":")[0] in SCALES and ints(v, ("runs", "clean", "bpm")) for k, v in box_.items())
            and all(re.fullmatch(r"[a-z]+:[♭♯0-9]+", k) and ints(v, ("hit", "miss", "ms")) for k, v in deg.items())
            and type(meta.get("root", 0)) is int and 0 <= meta.get("root", 0) < 12 and type(meta.get("flat", False)) is bool
            and meta.get("scale", "pmin") in SCALES and type(meta.get("box", 1)) is int and 1 <= meta.get("box", 1) <= 7
            and meta.get("view", "notes") in VIEWS and type(meta.get("bpm", 60)) is int and BPM_MIN <= meta.get("bpm", 60) <= BPM_MAX
            and meta.get("sub", 1) in (1, 2) and type(meta.get("exercise", 1)) is int and 0 <= meta.get("exercise", 1) <= 4
            and (lat is None or (type(lat) is int and 0 <= lat <= LAT_MAX)) and isinstance(meta.get("lat_dev", ""), str))


def default_device():
    try:
        from PyQt6.QtMultimedia import QMediaDevices
        return bytes(QMediaDevices.defaultAudioOutput().id()).decode("utf-8", "replace")
    except Exception:  # no multimedia / no sink: calibration stays tied to ""
        return ""


# ---- metronome
class Metronome(QObject):
    """Click on an absolute grid (no drift). `beat(i)` fires at grid time with the click; `light(i)` fires lat_ms later (the headset's delay).
    `play=False` never creates a sound object (tests, shots). The QSoundEffects are created on first start."""
    beat, light, soundError = pyqtSignal(int), pyqtSignal(int), pyqtSignal(str)

    def __init__(self, play=True, clock=time.monotonic):
        super().__init__()
        self.play, self.clock, self.lat_ms, self.t0, self.period, self.next_i, self.gen, self.fx = play, clock, 0, 0.0, 1.0, 0, 0, None
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self._fire)

    @property
    def next_t(self):
        return self.t0 + self.next_i * self.period

    def _later(self, ms, fn):
        QTimer.singleShot(ms, Qt.TimerType.PreciseTimer, fn)

    def _load(self):
        from PyQt6.QtMultimedia import QSoundEffect
        self.fx = []
        for name in ("tick", "tock"):
            e = QSoundEffect(self)
            e.setSource(QUrl.fromLocalFile(str(ASSETS / f"{name}.wav")))
            e.setVolume(0.9)
            e.statusChanged.connect(lambda e=e: e.status() == QSoundEffect.Status.Error and self.soundError.emit("Sin sonido de metrónomo"))
            self.fx.append(e)

    def start(self, bpm):
        """Beat 0 is 100 ms from now; returns its clock time."""
        self.stop()
        if self.play and self.fx is None:
            self._load()
        self.period, self.t0, self.next_i = 60.0 / bpm, self.clock() + 0.1, 0
        self._arm()
        return self.t0

    def _arm(self):
        self.timer.start(max(0, round((self.next_t - self.clock()) * 1000)))

    def _fire(self):
        i = self.next_i
        if self.fx:
            self.fx[0 if i % 4 else 1].play()
        self.next_i += 1
        self._arm()
        self.beat.emit(i)
        g = self.gen
        if self.lat_ms <= 0:
            self.light.emit(i)
        else:
            self._later(self.lat_ms, lambda: g == self.gen and self.light.emit(i))

    def stop(self):
        self.timer.stop()
        self.gen += 1  # pending light timers become no-ops


# ---- exercise model
class Scales(QObject):
    changed = pyqtSignal()
    judged = pyqtSignal(int)  # midi of a judged note: the dial holds it
    HELP = "Púa en cada nota."

    def __init__(self, trainer, metro=None, device=default_device, clock=time.monotonic, rng=None):
        super().__init__()
        self.t, self.metro, self.device, self.clock = trainer, metro or Metronome(play=False), device, clock
        self.rng = rng or trainer.rng
        self.data = trainer.data.setdefault("scales", {})
        for k in ("box", "deg", "meta"):
            self.data.setdefault(k, {})
        self.meta = {**DEFAULT_META, **self.data["meta"]}
        self.error = ""
        self.running = self.calibrating = False
        self._reset()
        self.metro.beat.connect(self._beat)
        self.metro.light.connect(self._light)
        self.metro.soundError.connect(self._sound_error)

    def _reset(self):
        self.seq, self.i, self.errors, self.done, self.rings, self.offsets = [], 0, 0, [], [], []
        self.q, self.dq, self.lit, self.summary, self.onsets, self.clicks, self.calib_msg = None, 0, -1, {}, [], [], ""
        self.t0 = self.period = 0.0
        self.wait = False

    # ---- settings
    def __getattr__(self, name):  # meta fields read as attributes: root, flat, scale, box, view, bpm, sub, lat_ms, lat_dev, exercise
        if name in DEFAULT_META:
            return self.__dict__["meta"][name]
        raise AttributeError(name)

    def _set(self, **kw):
        if self.running:
            return
        self.meta.update(kw)
        self.data["meta"] = dict(self.meta)
        self.t._save()
        self.changed.emit()

    def setKey(self, root, flat):
        self._set(root=root % 12, flat=bool(flat))

    def setScale(self, scale):
        if scale in SCALES:
            self._set(scale=scale, box=min(self.meta["box"], box_count(scale)))

    def setBox(self, k):
        if 1 <= k <= box_count(self.scale):
            self._set(box=k)

    def rest_box(self):
        """The least played box of the scale, lowest first."""
        return min(range(1, box_count(self.scale) + 1), key=lambda k: (self.data["box"].get(f"{self.scale}:{k}", {}).get("runs", 0), k))

    def setView(self, v):
        if v in VIEWS:
            self._set(view=v)

    def setBpm(self, bpm):
        self._set(bpm=max(BPM_MIN, min(BPM_MAX, int(bpm))))

    def setSub(self, sub):
        self._set(sub=2 if sub == 2 else 1)

    def choose(self, ex):
        if ex in EXERCISES:
            self.summary = {}
            self._set(exercise=ex)

    def needs_calibration(self):
        return self.exercise == 2 and self.uncalibrated()

    def uncalibrated(self):
        return self.lat_ms is None or self.lat_dev != self.device()

    def save_latency(self, lat):
        """`calibrate` result -> (accepted, message); shared by every lesson with a click."""
        if lat is None:
            return False, "Repite: un golpe por clic, hacen falta 5 seguros"
        if lat < 0:
            return False, "Repite: tocaste antes del clic"
        self._set(lat_ms=lat, lat_dev=self.device())
        return True, f"Retardo {lat} ms"

    def box_pos(self):
        return box(self.root, self.scale, self.box)

    def seq_for(self):
        return connect_seq(self.root, self.scale, self.box) if self.exercise == 4 else run_seq(self.box_pos())

    # ---- running
    def start(self):
        if self.running:
            return
        self._reset()
        self.running, self.error = True, ""
        if self.exercise == 3:
            self.start_t = self.clock()
            self._next_deg()
        else:
            self.seq = self.seq_for()
            if self.exercise == 2:
                self.metro.lat_ms = 0 if self.needs_calibration() else self.lat_ms
                self.period = 60.0 / self.bpm
                t0 = self.metro.start(self.bpm)
                if self.needs_calibration():
                    self.calibrating, self.clicks = True, [t0 + n * 60.0 / self.bpm for n in range(CALIB_BEATS)]
                    self.metro.lat_ms, self.period = 0, 60.0 / self.bpm
                else:
                    self.period = 60.0 / self.bpm / self.sub
                    self.t0 = t0 + 4 * 60.0 / self.bpm  # 4 count-in clicks (quarters), then note 0
        self.changed.emit()

    def stop(self):
        self.metro.stop()
        was = self.running
        self.running = self.calibrating = False
        self.q, self.lit = None, -1
        if was:
            self.changed.emit()

    def recalibrate(self):
        self._set(lat_ms=None, lat_dev="")

    def _beat(self, i):
        if self.calibrating and i == CALIB_BEATS - 1:
            QTimer.singleShot(1000, self._calib_done)

    def _light(self, i):
        self.lit = i
        self.changed.emit()

    def _sound_error(self, msg):
        self.error = msg
        self.changed.emit()

    def _calib_done(self):
        if not self.calibrating:
            return
        lat = calibrate(self.onsets, self.clicks)
        self.stop()
        self.calib_msg = self.save_latency(lat)[1]
        self.changed.emit()

    def _next_deg(self):
        cands = [(self.scale, d) for d in degree_names(self.scale)]
        sc, d = tr.pick(cands, self.data["deg"], self.q and (self.scale, self.q["deg"]), self.rng)
        self.q = {"deg": d, "pc": degree_pcs(self.root, self.scale, d), "t": self.clock(), "missed": False}
        self.rings, self.done, self.wait = [], [], False

    def advance(self):
        if not (self.running and self.wait):
            return
        self.dq += 1
        if self.dq >= DEG_RUN:
            self._finish()
        else:
            self._next_deg()
        self.changed.emit()

    def on_played(self, midi, cents=0.0, lag=0.0, now=None):
        if not self.running:
            return
        now = self.clock() if now is None else now
        onset = now - lag
        if self.calibrating:
            self.onsets.append(onset)
        elif self.exercise == 3:
            self._degree(midi, now)
        elif self.exercise == 2 and onset < self.t0 - self.period / 2:
            return  # count-in
        else:
            self._step(midi, onset)

    def _wrong(self, midi):
        self.errors += 1
        self.rings = [(s, f) for s in range(1, 7) for f in range(tr.FRETS + 1) if tr.note_at(s, f) == midi]
        self.judged.emit(midi)
        self.changed.emit()

    def _step(self, midi, onset):
        v = judge_seq(self.seq, self.i, midi)
        if v == "repeat":
            return
        if v == "wrong":
            return self._wrong(midi)
        pos = self.seq[self.i]
        self.rings = []
        ms = None
        if self.exercise == 2:
            ms = timing(onset, self.t0, self.period, self.i, self.lat_ms or 0)
            self.offsets.append(ms)
        self.done.append((pos, None if ms is None or on_time(ms) else ("early" if ms < 0 else "late")))
        self.i += 1
        self.judged.emit(midi)
        if self.i >= len(self.seq):
            self._finish()
        self.changed.emit()

    def _degree(self, midi, now):
        if self.wait:
            return
        q, st = self.q, self.data["deg"].setdefault(f"{self.scale}:{self.q['deg']}", {"hit": 0, "miss": 0, "ms": 0})
        if midi % 12 != q["pc"]:
            if not q["missed"]:
                q["missed"] = True
                st["miss"] += 1
                self._save_store()
            return self._wrong(midi)
        st["hit"] += 1
        st["ms"] += round((now - q["t"]) * 1000)
        st["last"] = date.today().isoformat()
        self._save_store()
        self.rings, self.wait = [], True
        self.done = [((s, f), None) for s in range(1, 7) for f in range(tr.FRETS + 1) if tr.note_at(s, f) % 12 == q["pc"]]
        self.judged.emit(midi)
        QTimer.singleShot(ADVANCE_MS, self.advance)
        self.changed.emit()

    def _save_store(self):
        self.data["meta"] = dict(self.meta)
        self.t._save()

    def _finish(self):
        self.metro.stop()
        total = DEG_RUN if self.exercise == 3 else len(self.seq)
        done = self.dq if self.exercise == 3 else self.i
        s = {"total": total, "done": done, "errors": self.errors}
        if self.exercise == 2 and self.offsets:
            s["ontime"] = round(100 * sum(on_time(o) for o in self.offsets) / len(self.offsets))
            s["bpm"] = self.bpm
        if self.exercise != 3:
            keys = [self.box] + ([partner(self.root, self.scale, self.box)[0]] if self.exercise == 4 else [])
            for k in keys:
                b = self.data["box"].setdefault(f"{self.scale}:{k}", {})
                for f in ("runs", "clean", "bpm"):
                    b.setdefault(f, 0)  # stored records may lack fields
                b["runs"] += 1
                b["last"] = date.today().isoformat()
                if self.errors == 0:
                    b["clean"] += 1
                    if self.exercise == 2:
                        b["bpm"] = max(b["bpm"], self.bpm)
            s["best"] = self.data["box"][f"{self.scale}:{self.box}"]["bpm"]
        self.summary, self.running, self.q = s, False, None
        self._save_store()

    def box_mark(self, k):
        """0 never tried, 1 tried (hollow), 2 a clean run (filled), plus the tooltip numbers."""
        b = self.data["box"].get(f"{self.scale}:{k}", {})
        return (2 if b.get("clean", 0) else 1 if b.get("runs", 0) else 0), b.get("runs", 0), b.get("clean", 0)
