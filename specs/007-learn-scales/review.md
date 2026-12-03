CHANGES

# Review 007-learn-scales

Phase B (Escalas, B1-B8): APPROVED in round 2 and committed as c3d8b11. Its section is kept in git history, not repeated here.

# Phase C review (rendered neck, C1-C3)

Reviewer: gp200 app reviewer. Scope: phase C plus the three follow-ups (fret-24 cut rule in design.md D1, negative calibration median rejection, lazy trainer->scales import). B9 remains pending.

## Verdict

CHANGES. One real failure (F1: a bad neck entry drops all gear art) and one documentation gap (F2: design.md still says K = 18). Alignment, fallback without a neck entry, runtime without Blender and the suite (122 OK) all pass.

## Criteria

| Criterion | Result | Evidence |
|---|---|---|
| Overlay and art alignment at 1440 | pass (visual) | C1-neck-render.png: inlay dots sit at fret centres (fret 3 dot at x ~264 between wires ~231 and ~296; fret 12 double dots at x ~797 between ~770 and ~824). Active string highlight (4th string, y ~612) lies on the rendered 4th string. Zone dimming starts exactly at the fret 12 wire (x ~824). C2-neck-render-scales.png: box 2 band 7-10 and caja 3 outline 9-13 start and end on rendered wires. Measured by eye on the shot, not pixel-measured. |
| Overlay and art alignment at 1100 | pass (visual) | C1-neck-render-1100.png and C2-neck-render-scales-1100.png: same relations (fret 12 dots at x ~611 in cell 591-631). No horizontal scrollbar at 1100, as expected: minW = 32 + ceil(32 / 0.0329) ~ 1005 px. |
| Fret math in QML matches the render | pass | Neck.qml reads `art.frets` directly (fx(f) = lab + frets[f] * (cw - lab) / w), so QML and the render use the same numbers by construction. Re-running the rig formula (K = 40, nut 84, w 2800, d = 1 - 2^(-24/40)) reproduces the stored frets to 0.05 px (manifest rounded to 0.1). |
| 1.5x gap | not shot | Image height is 6 * gap and string rows are stored as fractions (s - 0.5) / 6 of the height, so positions scale with the gap. At gap 1.5x the image is stretched vertically about 1.5x more than at gap 1x (aspect ~4.3:1 instead of ~6.5:1). Acceptable visually, see suggestions. Not verified in a shot. |
| Fallback without a `neck` entry | pass | `R.neck` undefined gives `arted` false, QML wires/strings/inlays drawn as before (N1-neck-fallback.png). Fallback is not pixel-exact against N1 because the Mástil layout changed in the same phase; the fallback path itself draws the same structure (wires, inlays, nut, zone). |
| Runtime never needs Blender | pass | `grep -rn bpy app/ tests/` finds nothing. Blender code lives in tools/render/rig.py only; neck.png (2800x432) is committed. |
| Manifest validation | pass for the neck entry, FAIL for its effect on other art (F1) | art.py manifest_errors: requires 25 frets and 6 strings, ascending, frets within w, strings within h. Tests `test_neck_entry_validated` cover those cases. Missing neck is handled. See F1 for an invalid one. |
| Constitution (art rules) | pass | Art is an original procedural render (no downloaded assets); base colours from theme (`TH["neck_wood"]`, `TH["neck_wood_hi"]`); manifest + PNG committed; QML composes and draws the live parts (active string, dots, targets). |
| Suite | pass | `python3 -m unittest discover tests`: Ran 122 tests, OK. |
| Deviation: fret taper K = 40 (not 18) | pass with F2 | Rationale holds: with K = 18 the fret 24 cell would be too narrow for the 32 px minimum at 1100. Design text still says 18. |
| Deviation: min_frac computed in QML | pass | `artMinShare` is computed from `art.frets` and `art.w`, so it cannot drift from the manifest. Not stored in the manifest, so no duplicate value. |
| Deviation: non-uniform image stretch | pass with note | The image is drawn at (cw - lab) x 6 * gap; this is the intended scaling. See suggestions. |
| Deviation: custom rosewood material | pass | Procedural streaks, pores and satin finish, colours from theme; no third-party texture. |

## Failures

### F1: a bad or missing neck file drops all rendered gear art
- Where: `app/art.py` manifest_errors (around lines 55-62, the neck check, and `walk`, which checks `img` file names) and `load_manifest` (lines 81-95). Any error returns `{}`.
- Expected: an invalid or missing `neck` entry or `neck.png` must drop only the neck; the pedal, unit and cabinet art must still load. Today `R` becomes `{}` and every other sprite is lost.
- Fix: validate the `neck` section separately (or drop `m["neck"]` with a stderr message before the whole-manifest check), and add a test that a manifest with a broken neck still returns the other units.

### F2: design.md still specifies K = 18
- Where: `specs/007-learn-scales/design.md:280` (fret spacing line `x_n = L·(1 − 2^(−n/18))`).
- Expected: record the shipped K = 40 and the reason (fret 24 cell stays at least 32 px at 1100 px width), as the coordinator's deviation list says. Documentation only.

## Suggestions (taste, not required)
- neck.png is 1.8 MB for a 2800x432 image. Consider a smaller size or JPEG (the constitution allows both) to keep the repo light.
- At gap 1.5x the wood grain stretches vertically. Consider rendering a second strip, or keep the grain stretch within 1.25x. Take a shot at 1.5x to confirm.
- Shots: C1 and C2 use the same fixture at 1440 and 1100. Adding a 1.5x gap shot would close the "not verified" item above.

## Not verified
- Dot-to-centre distance in pixels (the coordinator's "within 2 px" target); alignment was read by eye from the shots, and the 1.5x gap was not shot.
- Live app run: all shots are offscreen renders.

## Carried over from phase B
- Phase B suggestions (import cycle, calibration negative median rule now implemented, neighbour outline opacity 0.5) are not re-judged here; the lazy import in `trainer._valid` is accepted as a fix for the cycle.

## Orchestrator fixes after phase C review
- F1: `art.load_manifest` now drops only a bad `neck` entry (QML neck fallback) and keeps the rig art; test in `tests/test_render.py::test_load_manifest`.
- F2: design.md fret taper now records K = 40 and why.
Suite 122 OK; app starts offscreen. Phase C accepted; on-guitar checks (A9, B9) stay pending in notes.md.
