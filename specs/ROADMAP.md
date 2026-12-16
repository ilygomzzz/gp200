# Roadmap: the app as a guitar teacher

Goal (user, 2026-12-15): *"que esta app realmente me ayude a aprender todo lo fundamental y mejorar"*.
Learner: intermediate, knows chords and some scales; weak spots = neck and everything never practised with feedback.
Loop everywhere: **ask → play → the app hears it → right/wrong and why → next, weighted to what fails**.

## Fundamentals and where they live
| Fundamental | What "knowing it" means here | Where | State |
|---|---|---|---|
| Neck notes | any note on any string < 3 s, >= 80 % right | Mástil (006) | done |
| Scales | every box clean, to a click | Escalas (007) | done |
| Chords | open, barre, 7ths, power, triads: every string rings | Acordes (008 A) | built, to check on guitar |
| Changing a chord | minor, sus, 6, 7, maj7, 9s, altered: knows the note that moves and plays it | Transformar (009) | built, to check on guitar |
| Theory | intervals on the neck, notes and chords of a key, relatives | Teoría (009) | built, to check on guitar |
| Chord changes | 30+ clean changes a minute, then in time | Acordes (008 A) | built, to check on guitar |
| Ear | find a note, an interval, a short phrase; major / minor / 7 | Oído (008 B) | built, to check on guitar |
| Rhythm | quarters to 16ths, triplets, syncopation within +-50 ms | Técnicas (008 C) | built, to check on guitar |
| Bends and vibrato | lands within 20 c of the target; steady rate and width | Técnicas (008 C) | built, to check on guitar |
| Picking speed | tempo ladder that only rises when clean and on time | Técnicas (008 C) | built, to check on guitar |
| Harmony | chords of a key, degrees, common progressions | Componer (008 D) | built, to check on guitar |
| Improvising / composing | chord tones over a backing; own progressions | Componer (008 D) | built, to check on guitar |
| Habit | one short mixed session a day, weak and stale things first | Hoy (008 E) | built, to check on guitar |
| What to learn next | 37 ordered steps ticked from the stats | Ruta (013) | built, to check on guitar |
| Using what was learnt | 6 of 8 without help, then a free take with advice | Control (014) | built, to check on guitar |
| Legato, slides, tapping, muting | needs onset-free note events and noise measures | 012 | next |
| Songs | play a real tab with the app following | 005 tabs, then 010 | later |
| Sound | preset matched to what is being practised | 011 (trainer asks `gp200` for a clean/crunch slot) | later |

## Order and why
1. **008 A-E** (chords, ear, technique, harmony, daily session): fills every "Pronto" station of the map.
2. **On-guitar calibration round** (user + guitar): thresholds in `audio.py` / `drills.py` were tuned on synthetic
   strings; each spec's `notes.md` lists what to check. Do this before adding more.
3. **012 legato and muting**; 4. **005 tabs → preset + tab view**; 5. **010 play-along**; 6. **004 phase 3 meter**; 7. **SnapTone screen**.

## Practice design
- Mixed short blocks instead of one long one: interleaving helped retention in some small studies with wind players
  (Carter & Grahn 2016, PMC4989027) and showed nothing in others, so it is a default, not a rule.
- Weighted repetition: unseen > failed > slow > known, plus a push for what has not been seen for days.
- Feedback says *what* failed (missing note, early/late, flat/sharp), never only "wrong".
- "Recognise" and "produce" are different skills: the answer is played on the guitar whenever it can be.
