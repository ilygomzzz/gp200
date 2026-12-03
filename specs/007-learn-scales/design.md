# 007 — Learn: design

Status: draft for the user's OK. User decisions D1–D4 (boxes, spelling, Menor armónica, wireless sink) are in `spec.md` → Decisions. Keeps 003/004 glass, top bar, `Btn`, `Seg`, `InlineBar`, `StatusPill`,
`StringPicker`, `Tip`, and 006's `Trainer`/`Listener`/`TrainerView` patterns.

## Direction
The guitar neck is the page. Text shrinks to labels; meaning moves onto the dots (colour + glyph +
shape + a short pop/shake). Two things are big: the question (or scale name) and the tuner dial, both
readable at 1 m with a guitar in hand. The lesson map is a quiet path, not a dashboard: six round
stations joined by a string-like line (`metal`, 2 px), like a fret marker trail; progress is the
station's ring, nothing else.

## Lesson map (phase A) — 1440×900
```
┌ top bar h48: ◉ GP-200JR ( Presets | Chat general | Aprender )                         ─────────────┐
│                                                                                                     │
│   Aprender                                             (font_title 18, left, s6 margin)            │
│                                                                                                     │
│        ╭──────╮            ╭──────╮            ╭──────╮                                             │
│        │  ⌁   │────────────│  ≡   │────────────│  🔒  │       stations Ø120 (map_node),            │
│        ╰──────╯            ╰──────╯            ╰──────╯       gap 160, ring 6 px (progress arc)     │
│         Mástil              Escalas             Acordes                                             │
│          62 %                 8 %               Pronto        name font_title, % font_body         │
│                                                    │                                                │
│        ╭──────╮            ╭──────╮            ╭──────╮       row 2 runs right→left (path turns)   │
│        │  🔒  │────────────│  🔒  │────────────│  🔒  │                                             │
│        ╰──────╯            ╰──────╯            ╰──────╯                                             │
│        Componer              Oído              Técnicas                                             │
│         Pronto              Pronto              Pronto                                              │
│                                                                                                     │
│   [ Continuar: Escalas  ⏎ ]                           (only if meta.lesson set)                    │
└─────────────────────────────────────────────────────────────────────────────────────────────────────┘
```
- Grid centred in the page; path line between centres (2 px `metal`, opacity 0.5; the segment between two
  open stations at 1.0). Compact (< 1100): 2 columns × 3 rows, stations Ø96, same order serpentine.
- Station = `LessonNode.qml`: plate circle, glyph (`theme.glyphs[lesson]`, 40 px), progress ring
  (`ok` arc on `ink_off` track, drawn with `Shape`/`PathAngleArc`), name, % or "Pronto".
- Locked stations: opacity `ink_soft`, lock glyph replaces the block glyph, not focusable for activation
  (focusable for tooltip "Pronto").

## Mástil page (phase A) — 1440×900
```
┌ top bar ──────────────────────────────────────────────────────────────────────────────────────────┐
│ ┌ strip h48 ───────────────────────────────────────────────────────────────────────────────────┐ │
│ │ [‹] Mástil   ( Nota en cuerda | Todas | Punto )   Zona(12|24)  Notas(Nat|Todas)  6 5 4 3 2 1  [▶ Empezar] │
│ └──────────────────────────────────────────────────────────────────────────────────────────────┘ │
│ ┌ card (flex, h 220) ─────────────────────────────────┐ ┌ tuner 320×220 ────────────────────────┐ │
│ │                                     1,8 s           │ │        ╭───────── ─────────╮          │ │
│ │   Sol            3ª                                 │ │      ╱  -50   ▮in-tune   +50 ╲        │ │
│ │   G       (hero 64 / title 24)                      │ │     ╱          │needle         ╲       │ │
│ │                                                     │ │            La 2                      │ │
│ │   ✓ 12   ✗ 2   ⚡5      (glyph+number, font_title)  │ │            A   110,3 Hz  +4 c        │ │
│ └─────────────────────────────────────────────────────┘ └───────────────────────────────────────┘ │
│ ┌ neck plate (full width, h 264; phase C: rendered fretboard) ─────────────────────────────────┐ │
│ │ (006 neck; dots carry all feedback)                                                           │ │
│ └───────────────────────────────────────────────────────────────────────────────────────────────┘ │
│  help line (dim, one short line, only on focus/click of a position)                                │
└────────────────────────────────────────────────────────────────────────────────────────────────────┘
```
- Strip = 006 `TrainerRail` compact row, reused on every width (the 288 px column mode is deleted),
  plus a back button `‹` (tooltip "Volver al mapa", Alt+← / Backspace) and the block title.
- Counters = glyph + number (✓ aciertos, ✗ fallos, racha glyph), tooltips carry the words.
- Progress view (P) unchanged in content; it opens in the card area.

## Scales page (phase B) — 1440×900
```
┌ strip h48 ─────────────────────────────────────────────────────────────────────────────────────────┐
│ [‹] Escalas  [La ▾] [Pentatónica menor ▾]  Caja (1|2|3|4|5)  Ver(Notas|Grados|Nada)  ( Arriba y abajo | Metrónomo | Grado | Unir ) │
├────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ ┌ card (flex, h 220) ──────────────────────────────┐ ┌ tuner 320×220 ─┐                            │
│ │  La menor pentatónica          caja 1            │ │  (same dial)   │                            │
│ │  La Do Re Mi Sol   (scale notes row, root boxed) │ │                │                            │
│ │                                                  │ │                │                            │
│ │  7 / 22      ✗ 1        ● ● ○ ○  80 BPM [− +]    │ │                │  beat light (metro only)  │
│ │                                  [▶ Empezar]     │ └────────────────┘                            │
│ └──────────────────────────────────────────────────┘                                              │
│ ┌ neck ─────────────────────────────────────────────────────────────────────────────────────────┐ │
│ │       ┌──── caja 1 ────┐  (bracket above frets of the box, accent 2 px, label font_small)       │ │
│ │  1ª ──┼─■──┼────┼──●─┼──   ■ root = square dot, `root` colour, ink_dark label                │ │
│ │  2ª ──┼─●──┼────┼──●─┼──   ● scale note in box: `scale_dot` fill                              │ │
│ │  3ª ──┼─●──┼────┼─●──┼──   ◌ scale note outside box: same at neck_out_op                      │ │
│ │  …                                                                                              │ │
│ └───────────────────────────────────────────────────────────────────────────────────────────────┘ │
│ ┌ timing lane h40 (metronome only) ─────────────────────────────────────────────────────────────┐ │
│ │ pronto  ▮  ▮ ▮|▮  ▮▮ |  ▮       tarde      one mark per note, x = offset (±200 ms), centre = 0  │ │
│ └───────────────────────────────────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────────────────────────────────────────┘
```
- Key picker (D2): opaque popup (003 style) with a 12-row grid; white keys one cell ("Do"), black keys two
  clickable halves ("Do#" | "Reb", "Re#" | "Mib", "Fa#" | "Solb", "Sol#" | "Lab", "La#" | "Sib"); the closed
  button shows the picked spelling. The scale is spelled by `scales.spell(root_pc, flat, scale)` from the
  picked root letter, consecutive letters ("Solb mayor: Solb Lab Sib Dob Reb Mib Fa"); "##"/"bb" if needed.
- Box selector (D1): `Seg` with 5 or 7 segments "1".."N"; under each a 6 px progress mark: nothing =
  never tried, hollow `ok` ring = tried, filled `ok` dot = at least one clean run (tooltip "Caja {2}:
  {3} vueltas, {1} limpia").

### Box learning on the neck (D1)
```
        ┌────── Caja 2 ──────┐┄┄┄┄ caja 3 ┄┄┄┄┐      bracket: 2 px accent + label font_body bold;
  1ª ───┼──●───┼──────┼──◎───┼──────┼──●───┼──     band: accent at box_band_op (0.12) behind the
  2ª ───┼──●───┼──────┼──◎───┼──────┼──●───┼──     span, rounded r_card; neighbour: 1 px ink_soft
  3ª ───┼──■───┼──────┼──●───┼──────┼──────┼──     outline (no band) + "caja 3" font_small dim
  …        · out-of-box notes: Ø12, scale_dot at neck_out_op, no label
           ● in-box: Ø dot (24), label; ■ root; ◎ shared with the neighbour = second ring 1 px ink_soft
```
- Span = min..max fret of the box ± half a fret, over all six strings.
- Stepping (←/→, selector, or context menu "Empezar la caja desde aquí") moves the band with an x
  transform (`dur_m`, off with `GP200_MOTION=0`); the neighbour shown is k+1 (k−1 for the last box), so
  stepping 1→N walks every overlap once.
- Only the active box is labelled and full-size; this is the same in all four exercises (degree mode
  uses the whole zone, so its band is hidden).
- Card "scale notes row": each note as a small chip, root chip with `root` border; degrees under it when
  Ver = Grados.
- Running card shows only: step counter, error count, (metro) BPM + beat light, Parar.
- **Beat light latency**: the click leaves through the default sink (headset: 100–300 ms late), so the beat light is
  delayed by the calibrated `lat_ms` after the grid time (`Metronome` emits `beat` at grid time for the sound and
  judging; `ScalesView.beat` is fed by a `lat_ms` single-shot). Uncalibrated / calibration run: no delay. Judging
  (`timing`) already subtracts `lat_ms` from played onsets, unchanged.

## Tuner dial (phase A, `Readout.qml` rewritten, same file)
```
            ╭──────── 240 ────────╮
          ╱  ·   ·   ·  ▮▮▮  ·   ·   · ╲      ticks every 10 c, ±50 c over ±60°
         ╱             ▮ok▮              ╲    in-tune zone ±5 c filled `meter_lo` 0.5
                         │  needle 2×96, rotation = cents·1.2°, Behavior 100 ms (dur_s)
                      La 2                    font_hero (64), bold; hold = 2 px `accent` ring around it
                  A    110,3 Hz   +4 c        font_body dim; cents `ok` when |c| ≤ 5
```
- Size 320×220 plate; compact 240×176 (note font_display_l 48).
- States: silence = needle parked at 0, `ink_off`, note "—" dim; no audio = everything `dim`,
  "Sin audio" + `Reintentar`; held = note ring; voiced = live.
- Needle and note colour only: rotation + colour transitions, ≤ 100 ms, off with `GP200_MOTION=0`.

## Readout stabiliser (pure, `audio.ReadoutFilter`)
`f = ReadoutFilter(); f.push(f0, conf, rms, t) -> dict | None` (None = unchanged), `f.hold(midi, t)`.
- Voiced hop: `conf ≥ 0.8 and f0 > 0 and rms ≥ 0.004` (same gates as `NoteTracker`).
- Note name: a candidate MIDI replaces the shown one only after it has been the candidate continuously
  for ≥ `STABLE_S = 0.064` (4 hops). Shown note starts empty; the first stable note shows after ~64 ms.
- Cents: relative to the shown MIDI; median of the last 5 voiced hops of that MIDI, then EMA
  `α = 0.35`; clamped ±50; reset when the shown note changes. Hz follows the same median.
- Silence: shown note kept 250 ms after the last voiced hop, then output `{}`.
- `hold(midi, t)`: for `HOLD_S = 0.5` the shown note is forced to `midi` (needle still moves if the
  heard pitch is that MIDI, else parks at 0); output carries `held: true`.
- Emits only when `(midi, round(cents), held, empty)` changes → ≤ 47/s, typically 10–20/s on a note.
- `TrainerView._frame` becomes: `r = self.filter.push(...)`; if r is not None → `_readout = r` + signal.
  `Trainer.feedback("ok"/"wrong")` and `Scales` judged events call `filter.hold(midi, t)` via the view.

## Visual feedback (phase A for Mástil, reused by Escalas)
| event | neck | card | duration |
|---|---|---|---|
| right | hit dot `ok` + check glyph, scale 1→1.25→1 | note colour → `ok` | 200 ms pop (`dur_m`) |
| wrong | `danger` rings + error glyph on every position of the played pitch; fade to 0.4 opacity (ring stays as the answer record) | `danger` 3 px underline under the asked note, x-shake ±6 px | 400 ms (`dur_l`) |
| next target (scales) | expected dot: `accent` 2 px outline, opacity 0.6↔1 | — | 400 ms loop (live) |
| early / late (metro) | dot notch: 4×10 px bar on the left (pronto, `early`) or right (tarde, `late`) | timing lane mark | static |
| on time | dot `ok`, no notch | — | — |
The sentence that used to appear goes into `Accessible.description` of the card (screen readers) and the
help line on demand (click/Enter on a position). Colour is never alone: glyph, notch side or ring shape.

## Tokens (`app/theme.py`, exported via `qml_tokens()`)
Reused: plate, plate_border, accent, ok, danger, warn, dim, ink_soft, ink_off, ink_dark, metal,
meter_lo, meter_hi, neck_*, inlay, dot, string_gap, fret_min, open_w, neck_out_op, dur_*, s*, r_*.
New:
| token | value | use |
|---|---|---|
| `font_jumbo` | `64` | asked note / degree, tuner note (wide) |
| `font_hero` | stays `48` | compact jumbo |
| `map_node`, `map_node_c`, `map_gap`, `map_ring` | `120`, `96`, `160`, `6` | lesson map stations |
| `tuner_w`, `tuner_h`, `tuner_w_c`, `tuner_h_c` | `320`, `220`, `240`, `176` | dial plate |
| `in_tune_c`, `on_time_ms`, `lane_ms` | `5`, `50`, `200` | thresholds shown in UI (judging constants live in Python and are the same numbers) |
| `root` | `= meter_hi` (reference) | root dots/chips |
| `dot_small`, `box_band_op` | `12`, `0.12` | out-of-box notes; active box band alpha |
| `scale_dot` | `= inlay` (reference) | scale notes |
| `early` | `= meter_lo` (reference) | pronto notch/mark |
| `late` | `= warn` (reference) | tarde notch/mark |
| glyphs `neck`, `scales`, `chords`, `tech`, `ear`, `compose`, `back`, `streak`, `beat` | nf-md codepoints read from the installed font (as the existing glyphs) | stations, strip, counters |
No new hex: new colours are references to existing tokens.

## States
| state | map | Mástil / Escalas page |
|---|---|---|
| empty (no `trainer.json`) | all 0 %, no "Continuar" | idle: card shows the scale/exercise; Empezar enabled if audio on |
| loading | n/a (store load is synchronous, < 5 ms) | dial "—" until the first frame |
| no audio | map works (no capture on the map) | dial "Sin audio" + Reintentar; Empezar disabled, tooltip "Sin audio: no se puede comprobar lo que tocas" |
| running | — | strip controls locked (dimmed); Empezar → "Parar" |
| metro count-in | — | 4 beat lights fill, neck dims except the first note |
| calibration needed | — | Metrónomo with no `lat_ms` or `lat_dev` ≠ current default output: Empezar becomes "Calibrar"; card "Toca en cada clic" + 8 beat lights; result "Retardo {180} ms" + "Recalibrar" always on the metronome card (D4) |
| done | % updates on return | summary numbers on the card (no sentences beyond labels) |
| store error | — | `StatusPill` "No se pudo guardar el progreso: <reason>" |
| busy pedal / dirty preset | not applicable: the learn pages never talk to the pedal | same |
| sound error (metronome WAV fails to load) | — | inline `StatusPill` "Sin sonido de metrónomo"; the exercise still runs with the beat light only |

## Interactions
- Map: click station / Enter on focused station opens it; arrows move focus along the path; locked
  stations show tooltip "Pronto". "Continuar" = Enter when nothing focused.
- Pages: `‹` / Alt+← / Backspace (when no text field focused) back to the map (stops any run and the
  metronome). Keys kept from 006: 1–4 exercise, Intro start/stop, Esc stop, Espacio skip, P progress.
  Escalas adds: ←/→ change box (idle), `-`/`+` BPM ±5 (40–200), G toggles Ver (Notas→Grados→Nada).
- Neck (both pages): click / Enter on a position = info in the help line; context menu: Mástil keeps 006
  items; Escalas: "Empezar la caja desde aquí" (sets the box containing that position) and "Mostrar
  grados". No drag.
- Combos open with Space/Enter/click; Esc closes.

## Copy (Spanish, exact)
Map: "Aprender", "Mástil", "Escalas", "Acordes", "Técnicas", "Oído", "Componer", "Pronto", "{62} %",
"Continuar: {Escalas}". Tooltips: "Pronto", "Volver al mapa", "Aciertos", "Fallos", "Racha", "Errores".
Mástil strip: "Nota en cuerda", "Todas", "Punto", "Zona", "Hasta el 12", "Todo", "Notas", "Naturales",
"Todas", "Cuerdas", "Empezar", "Parar".
Escalas strip: "Tono", "Escala", "Caja", "Ver", "Notas", "Grados", "Nada", "Arriba y abajo",
"Metrónomo", "Grado", "Unir cajas". Scales: "Mayor (jónico)", "Menor natural (eólico)",
"Pentatónica mayor", "Pentatónica menor", "Blues", "Dórico", "Frigio", "Lidio", "Mixolidio", "Locrio",
"Menor armónica". Card: "{La} {menor pentatónica}", "caja {1}", "caja {2} → {3}", "{7} / {22}",
"{80} BPM", "Calibrar", "Recalibrar", "Toca en cada clic", "Retardo {180} ms", "Caja {2}", "caja {3}",
"Caja {2}: {3} vueltas, {1} limpia", "Mostrar caja", "Do#", "Reb" (etc., both halves), "Negras", "Corcheas", "en {La menor}" (degree), "{22} de {22}",
"{0} fallos", "a tiempo {86} %", "Mejor: {80} BPM". Degrees: "1 ♭2 2 ♭3 3 4 ♯4 ♭5 5 ♭6 6 ♭7 7".
Lane: "pronto", "tarde". Help line: "Púa en cada nota." Errors: "Sin audio", "Reintentar",
"Sin sonido de metrónomo", "No se pudo guardar el progreso: {reason}". Numbers via `Qt.locale("es_ES")`.

## Scales logic (pure, `app/scales.py`)
- `SCALES = {"maj": (0,2,4,5,7,9,11), "min": (0,2,3,5,7,8,10), "pmaj": (0,2,4,7,9), "pmin": (0,3,5,7,10),
  "blues": (0,3,5,6,7,10), "dor":…, "phr":…, "lyd":…, "mix":…, "loc":…, "hmin": (0,2,3,5,7,8,11)}` +
  Spanish names.
- `spell(root_pc, flat, scale) -> [(solfège, letter)]`: root letter from the picked spelling (D2), then
  consecutive letters for 7-note scales; pentatonics/blues take their parent (maj/min) spelling; blues
  ♭5 spelled as ♭5 of the minor key; "##"/"bb" when a letter needs two accidentals.
- `span(box) -> (f_lo, f_hi)`; `shared(box_a, box_b) -> [(s, f)]` (positions in both).
- `box(root, scale, k) -> [(s, f)]` ascending pitch order: start = the k-th scale note (k = 1 → root) at
  its lowest fret ≥ 0 on string 6 (≥ root fret − 1 so boxes go up the neck); walk scale notes upward,
  placing `nps` notes per string (2 for 5-note, 3 for 7-note), each on the current string at the fret
  that gives that pitch; next string after `nps`. Blues = minor-pentatonic box with ♭5 inserted on the
  string of the preceding 4th. One fixed frame per key so neighbouring boxes always share notes (box 1 lifted +12 only when it would start below the nut); notes past fret 24 are cut (the top boxes of some keys are partial), never shifted per box. The wrap partner of the last box is box 1 an octave up, cut the same way.
- `run_seq(box) = asc + desc[1:]`; `connect_seq(k) = asc(box k) + desc(box k+1)[1 if shared top]`.
- `judge_seq(seq, i, midi) -> "hit" | "wrong" | "repeat"` (repeat = the previous right note again, ignored).
- `timing(t_onset, t0, beat_s, i, lat_ms) -> ms offset` (negative = pronto); `on_time = abs ≤ 50`.
- `degree_pcs(root, scale, deg)`; `DEGREES` per scale; degree draw reuses `trainer.pick` with keys
  `"{scale}:{deg}"`.
- Store under `data["scales"]`: `{"box": {"pmin:1": {"runs": 5, "clean": 2, "bpm": 80, "last": "…"}},
  "deg": {"min:b7": {"hit", "miss", "ms", "last"}}, "meta": {"root": 9, "flat": false, "scale": "pmin", "box": 1,
  "view": "notes", "bpm": 60, "sub": 1, "lat_ms": null, "lat_dev": "", "exercise": 1}}`. `_valid` accepts a
  missing `scales`; when present checks the three dicts, key patterns, int fields, `flat` bool,
  `lat_ms` int|None in 0..600, `lat_dev` str. Per-box progress marks read `box["{scale}:{k}"]`.
- Calibration (D4): 8 clicks at 60 BPM, onsets matched to the nearest click, median offset → `lat_ms`;
  rejected (stays uncalibrated, card "Repite: no se oyeron 6 golpes") if fewer than 6 onsets or spread
  > 60 ms. `lat_dev` = `QMediaDevices.defaultAudioOutput().id()` as text; a different id at start →
  calibration required again.
- Progress %: Mástil = positions (all 150) with ≥ 3 tries and ≥ 80 % hits; Escalas = boxes (scale×box,
  71 total) with ≥ 1 clean run; `meta.lesson` = last opened block.

## Model / view split
```
pw-record ─→ audio.Listener ─frame─→ TrainerView.filter (ReadoutFilter) ─→ readout (shared)
                           └─played(midi, cents, t_onset)─┬→ trainer.Trainer   (Mástil, unchanged rules)
                                                           └→ scales.Scales    (Escalas)  ─tick─→ scales.Metronome (QSoundEffect ×2, PreciseTimer)
TrainerView (context `trainer`): readout, lessons, lesson (""|"neck"|"scales"), openLesson(id), back()
ScalesView  (context `scalesView`): key, scale, box, view, exercise, running, step, errors, bpm, beat,
                                    marks [{s, f, kind, label}], lane [{ms}], summary, scaleNotes; slots
```
- `audio.py`: add `ReadoutFilter`; `NoteTracker` returns the onset time; `Listener.played` gains
  `float t_onset_lag` (seconds between onset and emit) so models compute onset clock time. Listener
  only routes `played` to the model of the shown page (`TrainerView.setPage`).
- `scales.py` (new): pure functions + `Scales(QObject)` (state, judging, store via the `Trainer`'s
  `data`/`_save` so one file, one writer) + `Metronome(QObject)` (`QSoundEffect` tick/tock from
  `app/assets/tick.wav`, `tock.wav`; `QTimer` `PreciseTimer` re-armed against an absolute grid from
  `time.monotonic`, so no drift; emits `beat(int i, float t)`).
- `bridge.py`: `TrainerView` gains `lessons`, `lesson`, `openLesson`, `back`, the filter, `setPage`;
  new `ScalesView(QObject)`, no state of its own beyond view toggles.
- `gp200_app.py`: create `Scales`, `ScalesView`; context property `scalesView`; stop metronome on quit.
- `Main.qml`: listening = visible && not minimised && tab 2 && `trainer.lesson !== ""`.
- QML: new `LessonMap.qml`, `LessonNode.qml`, `ScalesPage.qml`, `ScalesStrip.qml`, `TimingLane.qml`;
  changed `TrainerPage.qml` (map ↔ page switch, strip on top), `TrainerRail.qml` (compact row only + back),
  `ExerciseCard.qml` (glyph counters, no sentences), `Readout.qml` (dial), `Neck.qml` (properties
  `targets`, `heat`, `marks`, `zone`, `activeString` instead of reading `trainer` directly; new mark
  kinds `scale`, `root`, `out`, `next`, `early`, `late`; box bracket; phase C: fret/string coordinates
  from `R.neck`).

## Rendered neck (phase C)
- New job `neck` in `tools/render/rig.py` (+ geometry in `models.py`, materials in `materials.py`):
  orthographic top view of a 24-fret fretboard, procedural rosewood (`neck_wood`, `neck_wood_hi`),
  nickel frets (`metal`), cream dot inlays (`inlay`; doubles at 12/24), bone nut (`chassis.cream.face`),
  plain strings `string_plain`, wound `metal_dark`. Same seed/sample conventions as other jobs.
- Fret spacing: real taper softened for readability: `x_n = L·(1 − 2^(−n/40))` normalised so fret 24
  lands at the right edge and the narrowest fret (24) ≥ `fret_min` at 1100 px wide (shipped K = 40:
  K = 18 left fret 24 ≈ 20 px at 1100 px, below `fret_min`; K = 40 keeps it ≥ 32 px).
- Output `neck.png` (2× of 1400×216, alpha), manifest `neck: {img, w, h, nut_x, frets: [x0..x24],
  strings: [y1..y6]}` in image px; `art.manifest_errors` validates it. QML scales to the plate width;
  when `R.neck` is missing, the 006 QML neck draws (equal spacing).
