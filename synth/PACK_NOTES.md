# Notes for drafting packs

Learned from the approved Birdie sounds (`recipes/birdie_recipe.py`, ported into `render.py`).

- **Frequent cues get variety from the start.** `tool-start` and `tool-end` fire on every tool call: give them about 8 distinct takes, so repeats are rare. Rare cues (`permission`, `compact`) can have one design.
- **Draft every take with both twins** (`_high`, +3 semitones; `_low`, −5 semitones), then let the user cut by ear. Each take lists the variants it ships (default all three). Files are numbered so twins sit right after their original: `01_x`, `02_x_low`, `03_x_high`.
- **What the Birdie listening pass kept** (20 of 70 cut):
  - `_low` twins are safe: 18 of 20 kept.
  - `_high` twins are the weak spot: 16 of 24 cut. The ones that survived were pulsed, multi-note gestures (chip_chip, stepping_chips, pew_it, triple_pips, slur_up) and the low-register `tool-fail` takes. Smooth single sweeps lost their highs.
  - Long cues (`permission`, `compact`, `stop`, 1–2 s) keep no `_high` at all. A long high sound tires the ear.
  - Bases cut: `rising_pip` (the shortest, 90 ms single note: too slight) and `double_tsip` (highest median pitch, ~4.7 kHz: thin). Only `double_tsip_low` stayed.
  - Comfortable zone: median pitch about 2.5–4.5 kHz. Above that, it's shrill.
- **One family of gestures per cue**, so you can tell the cue without thinking: `tool-start` rises (exponential up-sweeps), `tool-end` falls, `tool-fail` droops lower and slower, `permission` is a sustained call plus a fast trill, `stop` reuses permission's call and resolves.
- **Note shape that sounds good:** a sine glide with exponential sweep, a faint octave harmonic (`h2` 0.1–0.15), attack ~8% of the note, gentle exponential decay, and a release over the last 15%. Two- or three-note takes with 20–60 ms gaps feel alive; later notes slightly quieter.
- **Pad** each take: 10 ms of silence before, 50 ms after.
- **Levels:** tool cues around −9 dBFS (`tool-end` a little softer than `tool-start`), `compact` ~−7, `permission` loudest (~−4.5), `stop` level with permission's call. Where a cue reuses another cue's material, keep the same gain, so it sounds like the same voice.
- **Randomness** only with a fixed seed, re-created per take, so every pitch twin is the same song.
- **Frequency range:** twin fundamentals stay within 40–5200 Hz (`F_MIN`, `F_MAX` in `render.py`); twins that would leave it are pulled back to the edge. Base takes are the approved sounds and stay as written.
- **Robot is Birdie's antithesis:** low fundamentals (45–220 Hz), mostly square waves with harmonics up to ~3.5 kHz (a bit harsh: the buzz is what carries a 60 Hz tone on laptop speakers), fast 2 ms attack, short envelopes. A first warm, band-limited draft (harmonics up to ~1.5 kHz, 90–450 Hz) was too soft and bland.
