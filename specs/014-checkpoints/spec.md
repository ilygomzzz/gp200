# 014 Control: use what each stage taught

Request (user, 2026-12-16): after a stretch, say what can be made out of it, do some things without help, then play something
of their own and get told what is wrong with it and what to try ("more silences", "play it this way").
Written inline in one session, no designer/reviewer agents.

## What it does
The last step of each of the 6 route stages is a control (`app/checkpoint.py`, lesson id `check`, not on the map nor in the daily session):
1. **Qué sacas de aquí**: what the stage already lets you do.
2. **Sin ayuda**: 8 questions taken from the steps of the stage, no shapes or notes on the neck. Two tries, then the answer is shown. 6 right pass.
   What failed is listed, with a button that opens that step.
3. **Toca algo tuyo**: 12 bars at 80 BPM after four clicks. Stages 1, 3, 5: solo over a backing. Stages 2, 4, 6: chords of your own to the click.
   Feedback = one or two things that went well, and at most two to change. The first one is the aim of the next take, which says if it was fixed.

Passing the test and playing one take complete the step. A control is never left by itself: the advice stays until "Siguiente paso", which also works without passing.

## What a take is judged on
- Solo: silences between phrases, notes outside the scale, timing, scale-like runs, a repeated idea, phrase endings on chord notes, rhythm variety, range.
- Chords: clear strums, timing, more than one chord, gaps in the rhythm, a steady pattern, and by stage: a decorated chord, staying in Sol mayor and ending on it, colour chords.
- The aim of the stage goes first, the rest in that order. Too little heard = no verdict and it does not count.
- Free chords are named by `guess`: the best fit of 7 qualities (19 in the last stage). On synthetic strums: 100 % clean, a few misses with drive on 9ths and m7b5.

## Limits
- It measures notes and strums, not tone, dynamics, bends or taste. The advice is a suggestion, and says so in the help line.
- Last takes are compared only while the app is open; only "passed" and "played" are stored.

## Pending with the guitar
- [ ] The advice matches what the player thinks of the take (thresholds in `solo` / `comp` come from synthetic takes).
- [ ] Free chords are recognised with the user's presets; single notes over the backing too.
- [ ] 80 BPM and 12 bars feel right.
