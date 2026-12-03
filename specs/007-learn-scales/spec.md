# 007 — Learn: lesson map, stable tuner readout, Scales block

Status: **draft, waiting for the user's OK**. Builds on 006 (commit ae3d206). Design: `design.md`. Tasks: `tasks.md`.

## Problem
User feedback on 006 (2026-12-02): "el medidor de nota se mueve demasiado a veces", the "Aprender" tab
should look better, and the next learning block should be scales. Today:
- `bridge.TrainerView._frame` pushes a raw readout every hop (HOP 1024 @ 48 kHz ≈ 47/s) with no smoothing:
  the note name flickers between neighbours on attacks/decays and the cents bar jitters.
- The tab is a text-heavy rail + card + small bar; feedback is sentences ("Has tocado La 3, era Sol").
- There is nothing beyond neck notes; the user wants to learn the neck, scales, techniques, composing.

## Goal
1. **Stable readout** (pure, tested): note name switches only after ~60 ms stable; needle smoothed;
   after a judged note the readout holds briefly. Shown as a big **tuner-style dial** with a smooth needle.
2. **Lesson map**: "Aprender" opens on a path of six blocks (Mástil, Escalas, Acordes, Técnicas, Oído,
   Componer) with progress; Mástil and Escalas open, the rest "Pronto". Replaces the side rail as entry.
3. **Less text, more visual**: right/wrong is shown on the neck (colour + glyph + a short pop/shake),
   not as sentences. Sentences stay only as accessible names/descriptions.
4. **Scales block**: key + scale picker, scale notes on the neck (root marked, optional note names or
   degrees), position boxes, four exercises judged from note events: box up+down (order), box to a
   metronome (early/late per note), "play degree N", connect two adjacent boxes. Progress in
   `trainer.json` under a new `scales` key.
5. **Rendered neck** (separate phase C): Blender fretboard (rosewood, nickel frets, inlays, nut,
   strings) in `app/assets/render/`, positions from the manifest; the QML-drawn neck stays as fallback.

## Phases
- **A — Restyle + readout** (Mástil): `ReadoutFilter`, tuner dial, lesson map, Mástil page without rail,
  visual feedback on the neck. No new exercises.
- **B — Escalas**: pure scale/box/degree logic, `Scales` model, metronome, scales page, progress.
- **C — Rendered neck**: `tools/render/rig.py neck` job, manifest `neck` entry, `Neck.qml` reads fret/
  string coordinates from `R.neck` when present.
Each phase is shippable alone; B does not need C.

## Out of scope
- Writing anything to the pedal (no MIDI; `Pedal`, `Workbench`, `bin/gp200` untouched).
- Legato detection (hammer-on/pull-off notes don't fire: onset-only events stay; that is the Técnicas block).
- Acordes, Técnicas, Oído, Componer content (only their "Pronto" nodes on the map).
- Free improvisation scoring, backing tracks, tab import (005), arbitrary scales/tunings, left-handed view.
- Metronome sounds beyond one synthesized tick (+ accented tick); tap tempo; subdivisions beyond
  negras/corcheas.
- Blender-rendered dots/markers (dots stay QML: they are live parts).

## Acceptance criteria

### Screenshots (`specs/007-learn-scales/shots/`, offscreen, fake listener fed synthetic audio, 1440×900 unless said)
Phase A
- **L1-map.png** (empty `trainer.json`): "Aprender" tab shows the lesson map: six nodes on a two-row
  path in order Mástil → Escalas → Acordes → Técnicas → Oído → Componer; Mástil and Escalas full
  opacity with a 0 % progress ring; the other four dim with a lock glyph and "Pronto"; no side rail.
- **L2-map-progress.png** (filled fixture): Mástil ring at the fixture's % (e.g. 62 %), Escalas 8 %,
  "Continuar: Escalas" button pointing at the last-used block.
- **N1-neck.png**: Mástil page: top strip ("‹" back to map, block title, exercise segmented pill, zone /
  notes / strings controls), question card on the left (huge "Sol" + small "G" + "3ª"), tuner dial on
  the right, neck full width below. No rail, no feedback sentence.
- **N2-right.png**: right answer: the hit position on the neck is an `ok` dot with the check glyph
  (frame captured mid-pop), card note turns `ok`.
- **N3-wrong.png**: wrong note: played positions as `danger` rings with the error glyph; the asked
  string/dot still highlighted; card unchanged except a `danger` underline under the note.
- **R1-tuner.png**: dial reading "La 2", needle at +4 c, in-tune arc shaded; Hz small under the note.
- **R2-held.png**: right after a judged note: dial shows the judged note with the hold marker (ring
  around the note) even though the fake source now plays another pitch.
- **R3-noaudio.png**: dial greyed, "Sin audio" + "Reintentar"; exercise start disabled with tooltip.
Phase B
- **S1-scales.png**: Escalas page, La menor pentatónica, caja 1: all scale notes in the zone as dots,
  root dots square in `root` colour, box 1 dots full opacity, outside-box dots at `neck_out_op`, box
  bracket over frets 5–8; labels "Notas" mode (La, Do, Re, Mi, Sol + letters on hover only).
- **S1b-box-step.png**: caja 2 selected after stepping from 1: band + bracket "Caja 2" over its span,
  caja 3's span as a faint outline, shared notes between 2 and 3 double-ringed; selector segment 1
  shows a filled clean-run mark, segment 2 a hollow "tried" mark.
- **S1c-flat-key.png**: key "Solb" picked from "Fa# / Solb": card reads "Solb mayor: Solb Lab Sib Dob Reb
  Mib Fa"; same dots as Fa# mayor.
- **S2-degrees.png**: same with labels "Grados" (1, ♭3, 4, 5, ♭7 inside dots).
- **S3-run.png**: "Caja arriba y abajo" half way: played dots filled `ok`, the next expected dot pulsing
  `accent` outline, a step counter "7 / 22" as the only text on the card.
- **S4-wrong.png**: wrong note in the run: `danger` ring on played position(s), the expected dot keeps
  pulsing, error count shows 1.
- **S5-metro.png**: "Con metrónomo" at 80 BPM: beat light in the card, timing lane under the neck with
  one mark per played note (left of centre = pronto, right = tarde, colour + side), dots on the neck with
  a notch on the early/late side.
- **S6-degree.png**: "Encuentra el grado": card shows "♭7" huge and "en La menor"; after the hit, every
  position of Sol in the zone flashes `ok`.
- **S7-connect.png**: "Une dos cajas" caja 2 → 3: both boxes drawn, the shared notes double-ringed.
- **S8-done.png**: summary on the card: "22 de 22", "0 fallos", "a tiempo 86 %" (metro), best BPM.
- **S9-compact.png** (880×600): top strip wraps to two rows; card and dial stack side by side at
  reduced size; neck scrolls horizontally; nothing overlaps.
- **S10-calibrate.png**: first metronome use: "Calibrar" step ("Toca en cada clic", 8 beat lights).
Phase C
- **C1-neck-render.png** and **C2-neck-render-scales.png**: rendered fretboard (wood grain, nickel frets
  with real-guitar taper, cream inlays, bone nut, wound/plain strings), QML dots aligned to fret centres
  and strings within 2 px at 1440 and 1100 wide; zone dimming and active string overlay still visible.

### Behaviour (guitar into the pedal)
- Readout: holding a note, the note name never changes; the needle moves smoothly (no visible jumps
  > 5 c between frames on a steady note); plucking a new note switches the name within ~100 ms; after
  an exercise answer the dial holds the judged note 500 ms. Open A still reads "La 2" within ±3 c of a
  reference tuner (smoothing must not bias it).
- Onset-only events: a ringing note never fires twice; hammer-ons/pull-offs don't count (scales help
  line "Púa en cada nota").
- Box up+down: playing the 12 (pentatonic) / 18 (7-note) notes up then down in order completes the run;
  any other note = 1 error, does not advance; repeating the previous right note is ignored.
- Metronome: tick audible from the default sink, accented tick on beat 1, 4-beat count-in; after
  calibration, notes played on the click are judged "a tiempo" (|offset| ≤ 50 ms) ≥ 80 % of the time
  by the user; deliberately early/late notes (~150 ms) are marked pronto/tarde.
- With the wireless headset as default sink: Metrónomo cannot start until calibrated; calibration
  stores `lat_ms` + `lat_dev`; "Recalibrar" replaces them; switching the default output device makes
  the next metronome run ask for calibration again; metronome stops within 1 audible tick when
  "Parar" / Esc / leaving the page / tab change.
- Degree: any octave of the asked pitch class anywhere in the zone is right; enharmonics equal.
- Connect: run = box k up then box k+1 down; wrap from the last box to box 1 an octave higher (or lower
  if beyond fret 24).
- `trainer.json`: a 006 file (no `scales` key) loads unchanged and 006 progress survives; after a scales
  run the file has `scales` with `box`, `deg`, `meta`; a malformed `scales` → whole file moved to
  `trainer.json.bad` (same rule as 006). Written atomically after every run/answer.
- Audio capture still only while the window is visible and a page that uses audio is shown (Mástil or
  Escalas page; **not** the lesson map). Metronome output only while the metronome exercise runs.
- UI never stalls; DSP + filter per hop < 5 ms (`tests/test_audio.py`).

### Tests
- `tests/test_audio.py`: `ReadoutFilter`: (a) alternating E/F frames every hop → shown note never
  flips; (b) step E→F → switch after ≥ 60 ms and ≤ 110 ms; (c) steady pitch with ±8 c noise → output
  cents std ≤ 2 c and mean within 1 c; (d) `hold(midi)` keeps the note 500 ms against other pitches;
  (e) 250 ms of silence clears. `NoteTracker` events carry the onset time (±25 ms).
- `tests/test_scales.py`: scale pitch classes for all 11 scales in A and C; spelling (La menor = La Si Do
  Re Mi Fa Sol; Fa mayor uses Sib; Fa# mayor uses Mi#; Solb mayor uses Dob; same pitch classes for
  Fa#/Solb); `shared(box k, box k+1)` positions; boxes: A minor pentatonic boxes 1–5 fret tables,
  C major box 1 (3 per string) table; every box note in 0..24; `run_seq` up+down; `judge_seq`;
  `timing(onset, grid)` early/late/on; `degree_pcs`; connect sequence; store validation (006 file,
  good file, malformed `scales`).
- `tests/test_bridge.py`: `ScalesView.marks` kinds for a fixed state; lesson map list.
- `tests/test_app.py`: Main.qml loads with no warnings; new tokens parse.
- All existing tests green: `python3 -m unittest discover tests`.

### Must not change
- `bin/gp200`, `app/model.py`, `app/chat.py`; Presets and Chat tabs; Ctrl+1/2/3/S/B/J.
- 006 judging rules and the weighted draw; `trainer.json` 006 keys (`pos`, `meta`).
- No MIDI traffic. CLI stays stdlib only.

## Constitution change
1. **Audio** rule gains output: "The trainer may play a short metronome tick (two committed WAVs
   synthesized by our own stdlib script `tools/make_tick.py`) through QtMultimedia `QSoundEffect`, only
   while a metronome exercise runs on the shown page." QtMultimedia (already installed with PyQt6) becomes
   an app dependency. Capture wording "only while a view that uses audio is shown" is unchanged.
2. No other change: rendered neck art already fits "Gear art = original renders"; the needle and beat
   light are "live data" under the Motion rule.

## Decisions (user answers, 2026-12-03)
- D1 Boxes = **pitch-walk boxes**: 2 notes per string for pentatonic/blues (= the 5 classic CAGED
  pentatonic boxes), 3 notes per string for 7-note scales (7 boxes, Menor armónica included). Modes
  reuse the same shapes. User adds: "se remarque de alguna manera las cajas para saber como aprender cada
  caja" → each box is clearly delimited and learnable one by one: a tinted band + bracket over the
  active box's fret span with its number ("Caja 2"); in-box notes full-size and labelled, out-of-box
  notes small and dim, unlabelled; stepping 1..N (←/→ or the selector) slides the band and shows the
  neighbour box's span as a faint outline with the **shared notes double-ringed**; each selector segment
  carries a progress mark (none / tried / clean run).
- D2 Key picker shows both spellings on black keys ("Fa# / Solb", each half clickable); the scale is
  spelled from the **picked** spelling (Solb mayor = Solb Lab Sib Dob Reb Mib Fa; Fa# mayor = … Mi#).
  Double accidentals, if a rare key needs them, are written "##" / "bb".
- D3 Scale list (11): Mayor (jónico), Menor natural (eólico), Pentatónica mayor, Pentatónica menor,
  Blues, Dórico, Frigio, Lidio, Mixolidio, Locrio, Menor armónica (kept).
- D4 Metronome = `QSoundEffect` on the **default sink** + committed tick WAVs. The user's default sink is
  a wireless headset (Astro A50): expect 100–300 ms of output latency. **Calibration is required before
  the first metronome exercise** and whenever the default output device changes (`lat_dev` stored with
  `lat_ms`); a "Recalibrar" button is always available on the metronome card. `lat_ms` range 0..600.
  If `QSoundEffect` jitter is audible after calibration, the fallback is a persistent
  `pw-play --raw -` click stream (decided in B9, not built up front).
