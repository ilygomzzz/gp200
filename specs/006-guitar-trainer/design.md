# 006 — Guitar trainer: design (phase 1)

Status: draft for the user's OK. Keeps 003/004 tokens, glass, top bar, `Btn`, `InlineBar`, `StatusPill`.

## Direction
The one bold thing is the **neck**: a full-width rosewood fretboard with nickel frets, cream inlays and
six strings, and the asked note set huge on the card above it. Everything else is 003-quiet glass. The
learning loop must be readable from 1 m away with a guitar in hand: the target note is the biggest text
in the app (`font_hero` 48), the readout second (`font_display` 24), and right/wrong is said in words,
glyph and colour together. No decoration that is not the neck or the question.

## Layout — wide (1440×900; all numbers px)
```
┌──────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ ◉ GP-200JR  ( Presets | Chat general | Aprender )                                   ● Escuchando   h48   │
│┌ rail 288 ────────────────┐12┌ main (flex, 1076) ─────────────────────────────────────────────────────┐│
││ Notas del mástil         │  │┌ card plate (h 168, r_plate) ──────────────────────────────────────────┐││
││ ( ) Nota en cuerda    1  │  ││  Toca                                                         1,8 s   │││
││ (•) Todas las notas   2  │  ││  Sol            en la 3ª cuerda           (font_hero 48 / title 18)   │││
││ ( ) Punto en el mástil 3 │  ││  G                                                                    │││
││                          │  ││  ✓ / ✗ feedback line (font_body)            [Saltar ␣] [Parar Esc]    │││
││ Zona                     │  │└───────────────────────────────────────────────────────────────────────┘││
││ [Hasta el 12 | Todo]     │  │┌ readout row (h 56) ───────────────────────────────────────────────────┐││
││ Notas                    │  ││ Suena  La 2   +4 c   ├────────┼──▮─────┤ -50 … +50 c    110,3 Hz       │││
││ [Naturales | Todas]      │  │└───────────────────────────────────────────────────────────────────────┘││
││                          │  │┌ neck plate (h 264) ───────────────────────────────────────────────────┐││
││ [   Empezar  ⏎   ]       │  ││    0 ║ 1 │ 2 │ 3 │ 4 │ 5 │ … │12 │ … │24 │   fret numbers row h20       │││
││                          │  ││ 1ª ──╫───┼───┼───┼───┼───┼───┼───┼───┼───┼   strings: gap 36, 6 rows    │││
││ Aciertos  Fallos  Racha  │  ││ 2ª ──╫───┼───┼───┼───┼───┼───┼─●─┼───┼───┼   open col 40 (left of nut)  │││
││   12        2       5    │  ││ 3ª ══╬═══╪═══╪═══╪═══╪═══╪═══╪═══╪═══╪═══╪   active string: accent line │││
││ Mejor racha 9            │  ││ 4ª ──╫───┼───┼─◎─┼───┼───┼───┼───┼───┼───┼   dots Ø24                   │││
││                          │  ││ 5ª ──╫───┼───┼───┼───┼───┼───┼───┼───┼───┼                              │││
││ [ Ver progreso  P ]      │  ││ 6ª ──╫───┼───┼───┼───┼───┼───┼───┼───┼───┼                              │││
││                          │  ││          ·       ·       ·       :         inlays 3 5 7 9 12: 15…24:    │││
││ Más adelante             │  │└ frets 1–24 equal width = (W − 40 − 32)/24, min 32 ────────────────────┘││
││  Oído         Pronto     │  │ Help line (dim): "Se comprueba la nota, no la cuerda."                  ││
││  Acordes      Pronto     │  │ StatusPill (errors of the store / audio)                                ││
││  Técnicas     Pronto     │  └─────────────────────────────────────────────────────────────────────────┘│
│└──────────────────────────┘                                                                            │
└──────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```
- Rail = same 288 width and plate style as the slot grid dock. Low E (6ª) at the bottom, nut on the left
  (the player's view looking down at the neck, same as tab).
- Medium (1100–1439): same, main narrows; frets shrink to ≥ 32.
- Compact (< 1100, min 880): rail becomes a 48 px row above the card (exercise combo, zone and notes
  combos, Empezar, Progreso); counters move into the card's right side; neck plate in a horizontal
  `Flickable` when `24·32 + 72 > width`.

## Tokens (`app/theme.py`, exported through `qml_tokens()`)
Reused: `plate`, `plate_border`, `accent` (target/active), `ok` (hit), `danger` (wrong), `dim`,
`ink_soft`/`ink_off` (out of zone, unseen), `metal` (frets, nut), `metal_dark` (wound strings),
`font_display`, `font_title`, `font_body`, `font_small`, `s*`, `r_plate`, `r_pill`, `dur_*`, `glyphs.ok`,
`glyphs.error`, `meter_lo` (cents strip in-tune zone).

New:
| token | value | use |
|---|---|---|
| `neck_wood` | `#3b2619` | fretboard fill (rosewood) |
| `neck_wood_hi` | `#5a3a26` | 1 px top edge / grain stripes (alpha tiles from `make_textures.py` allowed later) |
| `inlay` | `= chassis["cream"]["face"]` (reference, no new hex) | inlay dots |
| `string_plain` | `= metal` (reference) | strings 1–3 (wound 4–6 use `metal_dark`) |
| `font_hero` | `48` | the asked note name |
| `fret_min`, `string_gap`, `open_w`, `dot` | `32`, `36`, `40`, `24` | neck geometry |
| `neck_out_op` | `0.35` | opacity of frets outside the zone |

## States
| state | rail | card | readout | neck |
|---|---|---|---|---|
| **empty** (no exercise chosen) | none checked, Empezar disabled | "Elige un ejercicio" + one dim line per exercise | live | idle neck; click a position → its name in the help line |
| **listening, idle** | normal | "Pulsa Empezar (Intro)" | "Toca una nota" dim until a pitch, then "Suena: La 2 +4 c" | — |
| **running** | exercise radios locked, Empezar → "Parar" | question + timer (counts up, 0,1 s steps) | live | target highlight (string line / dot / found checks) |
| **right** | counters update | feedback "✓ Bien: Sol 3, 3ª cuerda traste 12" in `ok`; next question after 600 ms | — | the hit position stays marked `ok` with a check while the next question is pending (600 ms) |
| **wrong** | Fallos +1 (first wrong only) | "✗ Has tocado La 3, era Sol" in `danger` (exercises 1/2 name the note without octave, exercise 3 adds it: "era Sol 3"); stays | — | played note's position(s) shown as hollow `danger` rings for 1 s |
| **done** (exercise 2 / Parar) | unlocked | summary: "Todas las Sol en 48 s", "11 de 12 a la primera", "Mejor racha 9" | — | all found positions `ok` |
| **no audio** | Empezar disabled + tooltip | unchanged | "Sin audio" `dim` + `Reintentar` | browsable |
| **wet source** (task 1 result) | — | — | readout + hint line "Para practicar, usa un preset limpio (sin delay ni reverb)." | — |
| **silence** (audio OK, nothing played 10 s) | — | — | "Toca una nota" | — |
| **progress** (P or "Ver progreso") | button → "Volver" | "Progreso" + "Más flojas" list (3 lines) + "Borrar progreso" | live | heat map (below) |
| **store error** | — | — | — | `StatusPill` error "No se pudo guardar el progreso: <reason>"; practice continues |
| **busy pedal / dirty preset** | not applicable: the trainer never touches the pedal; works while a write runs in the Presets tab. |

Heat map: each position in zone gets a Ø24 dot coloured `mix(danger, ok, accuracy)`, opacity
`0.35 + 0.65·min(1, attempts/5)`, the accuracy % inside the dot at ≥ 32 px frets (else on focus/tooltip);
unseen = 1 px `ink_off` ring. Colour is never alone: the % text and the "Más flojas" list carry it.

## Interactions
- Tabs: click "Aprender" or **Ctrl+3**. Listening starts when the tab is shown and the window is visible
  and not minimised; stops otherwise (binding in `Main.qml` → `trainer.setListening(bool)`).
- Rail: exercise radios (keys **1/2/3**), zone and notes segmented pills (click / arrows), **Intro** =
  Empezar, **Esc** = Parar, **Espacio** = Saltar, **P** = progreso. Visible focus ring (`accent` 2 px) on
  every control; Tab order rail → card buttons → neck.
- Neck: positions are focusable (arrow keys move; Intro on a position in idle/progress shows its name and
  stats in the help line). Click = same. Context menu on a position (right click / Menu key): "Practicar
  esta posición" (starts exercise 3 with that position first) and "Borrar su progreso". No drag anywhere.
- "Borrar progreso": inline confirm bar (`InlineBar`) "¿Borrar todo el progreso?" [Borrar] [Cancelar].
- Motion: right flash 200 ms, wrong rings fade 400 ms, target dot pulse (opacity 0.6↔1, 400 ms, only in
  exercise 3); all off with `GP200_MOTION=0`.

## Copy (Spanish, exact)
Tab "Aprender". Rail: "Notas del mástil", "Nota en cuerda", "Todas las notas", "Punto en el mástil",
"Zona", "Hasta el 12", "Todo", "Notas", "Naturales", "Todas", "Empezar", "Parar", "Aciertos", "Fallos",
"Racha", "Mejor racha", "Ver progreso", "Volver", "Más adelante", "Oído", "Acordes", "Técnicas", "Pronto".
Card: "Elige un ejercicio", "Pulsa Empezar (Intro)", "Toca {Sol} en la {3ª} cuerda", "Encuentra todas las
{Sol}", "Cuerda {3ª}: {1} de {2}", "Toca el punto", "Bien: {Sol 3}, {3ª} cuerda traste {12}", "Has tocado
{La 3}, era {Sol}" (+ octave in exercise 3), "{Sol 2}: esa no está en la {3ª} cuerda", "Todas las {Sol} en {48} s", "{11} de {12}
a la primera", "Saltar", "Progreso", "Más flojas", "{Fa} en la {2ª}, traste {6}: {1} de {4}", "Aún no has
practicado", "Borrar progreso", "¿Borrar todo el progreso?", "Borrar", "Cancelar".
Readout: "Suena", "{La 2}", "{+4} c", "{110,3} Hz", "Toca una nota", "Sin audio", "Reintentar",
"● Escuchando" (top bar, `ok` dot + text). Tooltips: "Sin audio: no se puede comprobar lo que tocas",
"Se comprueba la nota, no la cuerda." Numbers with `Qt.locale("es_ES")` (decimal comma).
Note names: solfège big + letter small (D1); octave numbers scientific (Mi 2 = low E). Accidentals (D2):
questions pick "Fa#" or "Solb" at random (letter line "F#" / "Gb" to match); readout shows both
"Fa# / Solb 3" and letter "F# / Gb"; feedback uses the spelling that was asked. Wet-source hint (D3, only
if task 1 found the source wet): "Para practicar, usa un preset limpio (sin delay ni reverb)." in `dim`
under the readout.

## Model / view split
```
pw-record (QProcess) ─bytes→ audio.Listener ──frame(f0, conf, rms, onset)──→ trainer.Trainer ──signals──→ bridge.TrainerView ──→ qml/Trainer*.qml
                                  │ pure: yin, note_of, Onset, chroma, chord_match, NoteTracker            │ pure: note_at, positions, judge_*, pick
                                  └ state: on|off|error                                                    └ store: chat.ChatStore(TRAINER)
```
- **`app/audio.py`** (new). Pure, numpy only, no Qt: `yin(x, sr, fmin=70, fmax=1400) -> (f0, conf)`;
  `note_of(f0) -> (midi, cents)`; `Onset` (RMS energy rise ≥ 6 dB over the last 100 ms or note change,
  refractory 80 ms); `NoteTracker.push(f0, conf, rms, t) -> event|None` (one event per onset after the
  pitch is stable 3 hops within ±40 c); `chroma(x, sr) -> 12 floats` (FFT 8192, 70–1400 Hz, log
  magnitude folded to pitch classes, normalised); `chord_match(chroma, root, quality) -> 0..1` (cosine
  vs template root/third/fifth/seventh for qualities `""`, `"m"`, `"7"`, minus out-of-chord energy).
  Qt part: `Listener(QObject)` owns the `QProcess`, fixed args
  `["pw-record", "--target", "gp200_stereo_clean", "--format", "f32", "--rate", "48000", "--channels",
  "2", "--latency", "21ms", "-"]` (exact flags confirmed in task 1), mixes L+R, hop 1024 / window 2048,
  emits `frame(float f0, float conf, float rms, float cents, int midi)` and `played(int midi, float cents)`;
  property-ish `state` + `stateChanged(str)` (`"off"`, `"on"`, `"error"`); `start()`, `stop()`;
  `feed(np.ndarray)` for tests/shots (no process). Error = process fails to start, exits, or no bytes for
  2 s. DSP runs in the `readyRead` slot on the UI thread: measured < 5 ms per hop; if not, move the
  Listener to a `QThread` (constitution: UI thread never blocks > 50 ms).
- **`app/trainer.py`** (new). Pure: `TUNING = [64, 59, 55, 50, 45, 40]` (strings 1..6, MIDI), `FRETS =
  24`, `note_at(s, f)`, `positions(zone, naturals)`, `note_name(midi, flat=False) -> ("Solb", "Gb", 3)` (spelling chosen per question by `rng`, stored in the question; judging compares MIDI only),
  `judge_string(s, pc, midi, zone)`, `judge_every(s, pc, midi, zone, found)`, `judge_dot(s, f, midi)`,
  `pick(cands, stats, last, rng)` (weight = 1 + 3·miss rate + 2 if unseen + 1 if avg time > 3 s).
  `Trainer(QObject)`: exercise state, counters, store I/O, timer (`QElapsedTimer`); slots `choose`,
  `start`, `stop`, `skip`, `setZone`, `setNotes`, `practice(s, f)`, `resetStats(s=None, f=None)`;
  signals `changed()`, `feedback(str kind, str text)`. Listens to `Listener.played`.
- **Store**: `ChatStore(Path.home()/".local/share/gp200/trainer.json")` reused as-is (its load/atomic
  save/`.bad` handling fit; shape keeps every top-level value a dict): `{"pos": {"3:12": {"hit": 4,
  "miss": 1, "ms": 7200, "last": "2026-11-26"}}, "meta": {"best": 9, "zone": 12, "notes": "nat",
  "exercise": 2}}`.
- **`app/bridge.py`**: `TrainerView(QObject)` adapts `Trainer` + `Listener` for QML: properties
  `audio` (state), `readout` (name, octave, cents, hz), `exercise`, `running`, `question`, `elapsed`,
  `wetHint` (bool, constant from a module flag set by task 1), `counters`, `targets` (list of {s, f, kind}), `heat` (list of {s, f, acc, n}), `weakest`, `help`;
  slots forward to `Trainer`/`Listener`, plus `setListening(bool)`. Holds no state of its own.
- **`app/gp200_app.py`**: `Shell` creates `Listener`, `Trainer`, `TrainerView`, sets context property
  `trainer`, stops the listener on `aboutToQuit`.
- **QML** (one component per file): `TrainerPage.qml` (layout + states), `TrainerRail.qml`,
  `ExerciseCard.qml`, `Readout.qml` (also the future tuner's needle strip for 004 phase 3), `Neck.qml`
  (strings, frets, inlays, positions Repeater, heat/targets). `TopBar.qml` gets the third tab and the
  "Escuchando" indicator; `Main.qml` gets `Ctrl+3` and the listening binding. Reuse `Btn`, `InlineBar`,
  `StatusPill`, `Tip`.

## Constitution change
Audio rule: "(from phase 3)" → "(from spec 006)"; add "only while a view that uses audio is shown". No
other change.
