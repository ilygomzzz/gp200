CHANGES

# 007 Phase A review, round 2 (Mástil, readout, lesson map)

Scope: phase A only (A1–A8). A9 (guitar), docs (D1), phase B and phase C are not judged.
Round 2 re-checks every round-1 finding against the code and the regenerated shots, plus the implementer's extras.

Checks run this round:
- `python3 -m unittest discover tests`: Ran 93 tests, OK.
- Code: `app/audio.py`, `tests/test_audio.py`, `app/qml/Neck.qml`, `app/qml/TrainerPage.qml`, `app/qml/Readout.qml`, `app/qml/LessonMap.qml`, `app/qml/LessonNode.qml`, `app/bridge.py`, `app/theme.py`.
- Shots viewed: N1, N2, N3, R1, R2, R3, L2 (all regenerated 11:10–11:12). L1 was regenerated but its code path is unchanged apart from the Continuar button, so it was only timestamp-checked.

## Verdict

CHANGES. Round-1 findings 1–6 are fixed. One new blocking problem: in the regenerated shots the Mástil strip is no longer at the top. It sits about 110 px lower in N2, R2 and R3 than in N1, leaving a blank band above it. This contradicts "the strip stays pinned at the top". The cause is not confirmed; see item A below.

## Round-1 findings

| # | Finding | Status | Evidence |
|---|---|---|---|
| 1 | Switch time below the 60 ms floor; test bound loosened | fixed | `app/audio.py:109` `STABLE_HOPS = 4`; `tests/test_audio.py:127` `0.06 <= dt <= 0.11`. Measured switch at 64 ms |
| 2 | Hysteresis 0.65 lets the name lag past the nearest note | fixed | `app/audio.py:130` `< 0.55` with the clamp comment; `tests/test_audio.py` `test_name_never_sticks_past_the_nearest_note` (+60 c shows 41, cents never reach 50) passes |
| 3 | Infinite opacity loop on the asked dot | not verified as removed | `app/qml/Neck.qml:134` still has `running: T.motion && p.kind === "dot"; loops: Animation.Infinite`. See item B |
| 4 | N3 asked dot not highlighted | fixed (by exercise change) | shots/N3-wrong.png now uses exercise 3 ("Toca el punto"). The asked dot (4ª, traste 9) is drawn accent with a ring-free centre; the three `danger` rings sit on the played C# positions. The implementer's explanation holds: exercise 1 has no dot target. The underline under the note is absent because exercise 3 asks a position, not a note name; this is correct for that exercise |
| 5 | N1 stale ("0" label) and idle card | fixed | shots/N1-neck.png (11:12) shows "Toca Si en la 4ª cuerda", the large note, the dial on the right, no rail, no "0" label |
| 6 | Loose literals in LessonNode | fixed | grep: no `pixelSize: <digit>` and no `+ 24` in `app/qml/LessonNode.qml` / `LessonMap.qml`; no `#rrggbb` in `app/qml/*.qml` |

## Other checks

- **Hold boundary (500 ms):** `tests/test_audio.py` `test_hold_pins_the_judged_note` now asserts held before 1.5 s and released at 1.5 s. Pass.
- **E-then-alternate:** `tests/test_audio.py` `test_alternating_neighbours_never_flip` now establishes E first and asserts every output is 40. Pass.
- **Listening binding and lessonChanged:** unchanged this round; round-1 probe result still applies (map off, page on, Ctrl+1 off, back off).
- **Continuar hidden without a page:** `app/bridge.py:398` `lastLesson` filters on `PAGES`, so `LessonMap.qml:60` hides the button for "scales". shots/L2-map-progress.png shows no "Continuar". Pass.
- **Dial:** `app/qml/Readout.qml:16` `py = 120 * k`, `rad = 92 * k`; note in a pill with the info line below (shots/R1-tuner.png: "La 2" pill, "A 110,3 Hz +4 c" under it). Pass.
- **Tokens:** `app/theme.py:81` `tuner_w, tuner_h, tuner_w_c, tuner_h_c = 320, 240, 240, 192` (was 320/220/240/176). Only dial height changed; it is in `qml_tokens` (theme.py:139). Pass.
- **Neck gap / fixedH:** `app/qml/Neck.qml:25-27`: `gap` is a settable property (default `T.string_gap`); `fixedH = ytop + 2*s3 + 8`; `implicitHeight = fixedH + 6*gap`. All string/fret coordinates use `neck.gap` (lines 39–111). Pass.
- **Spare-height calc:** `app/qml/TrainerPage.qml:54`: `gap = max(string_gap, min(1.5*string_gap, (fl.height - rail.height - cardRow.height - helpText.height - 4*s3 - fixedH) / 6))`. In this binding `fixedH` resolves to the Neck's own property (bindings on an element resolve names on that element first), so it is correct. The formula ignores the visible confirm row (`confirm`, line ~34), the wet hint Text (line ~47) and the error StatusPill (line ~63). The implementer's worry is right: when those are visible, the neck overshoots by about their heights (roughly 20–90 px). Because the content is inside the Flickable (`contentHeight: main.implicitHeight`, line 27), the overshoot scrolls rather than clips. Not blocking on its own; see item C.

## Failures

A. **Strip is not pinned at the top (layout regression, new).** shots/N1-neck.png: the back arrow and mode pills at y≈90, the question card from y≈146. shots/N2-right.png, shots/R2-held.png and shots/R3-noaudio.png: the same row at y≈199 and the card from y≈244, with a blank band of about 110 px above and the neck ending about 20 px higher. N1 and R2 were both rendered at 11:12 from the same build, so the difference comes from the state (running vs idle, or a focus-driven scroll), not from a stale file. Expected: the strip stays at the top in every state, as the coordinator asked. Look for what moves `main` inside the Flickable in `app/qml/TrainerPage.qml` (lines ~20–35, the top-level `ColumnLayout`/anchors) and for keyboard focus on the Neck scrolling the Flickable (`contentY`). Then regenerate N1, N2, R2 and R3 and check the strip sits at the same y in all four.

B. **Motion rule: infinite pulse still present.** `app/qml/Neck.qml:134-137`: the asked dot still loops forever (`Animation.Infinite`). It is not an action response nor live data (constitution, Motion). Round 1 asked for it to be removed or made a single cue; the implementer did not change it. Expected: a static asked dot, or one <= 400 ms cue on the ask.

C. **Spare-height overshoot (minor).** `app/qml/TrainerPage.qml:54` ignores the confirm row, the wet hint and the error pill. Expected: subtract their heights when visible (e.g. `(confirm.visible ? confirm.height : 0) + (wetHint.visible ? wetHint.height : 0) + (errPill.visible ? errPill.height : 0)`), so the neck never pushes the help line out of view on a small window. Not blocking alone: the Flickable scrolls, so nothing is clipped.

## Deviations (judgement, round 2)

- Escalas open but inert: accepted; "Continuar" now hides for it.
- Wrong-note rings at 0.4: accepted; design.md:152 should be updated to match ("fade to 0.4 and stay").
- Dial big note sharp only: accepted; the flat spelling is in the info line.
- Dial geometry and no "0" label: accepted; the "0" label of the old N1 is gone.
- 006 summary sentence kept in the done state: accepted.

## Suggestions (not blocking)

- The help line under the neck ("Se comprueba la nota, no la cuerda.") is still a sentence on the Mástil page. It is help, so it is allowed; a tooltip would match "less text" better.
- N3 would be a stronger shot with the Escalas-style underline, but exercise 3 has no note name, so the omission is correct.
- The Readout geometry literals (120, 92, 14, 10) could move to `tuner_*` tokens.

## Orchestrator note (after round 2)
- F3: `Neck.qml` has no `Animation.Infinite` (grep: only `Pedalboard.qml:100`, the busy bar); the round-2 read was stale. Fixed.
- A: N2-right.png and R3-noaudio.png were renders from the centred-layout build (11:11). Re-rendered at 11:14 from the current code: the strip is pinned under the top bar in all eight shots. Fixed.
- C (spare height ignores the confirm row, wet hint and error pill): accepted as is; the Flickable scrolls.
Phase A accepted pending the on-guitar checks (A9, notes.md).
