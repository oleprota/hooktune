# Notes for drafting packs

Learned from the approved Birdie sounds (`recipes/birdie_recipe.py`, ported into `render.py`).

- **Frequent cues get variety from the start.** `tool-start` and `tool-end` fire on every tool call: give them about 8 distinct takes, so repeats are rare. Rare cues (`permission`, `compact`) can have one design.
- **Every take gets a higher and a lower twin** (`_high`, +3 semitones; `_low`, −5 semitones), for every cue. `render()` makes them; `check` requires them.
- **One family of gestures per cue**, so you can tell the cue without thinking: `tool-start` rises (exponential up-sweeps), `tool-end` falls, `tool-fail` droops lower and slower, `permission` is a sustained call plus a fast trill, `stop` reuses permission's call and resolves.
- **Note shape that sounds good:** a sine glide with exponential sweep, a faint octave harmonic (`h2` 0.1–0.15), attack ~8% of the note, gentle exponential decay, and a release over the last 15%. Two- or three-note takes with 20–60 ms gaps feel alive; later notes slightly quieter.
- **Pad** each take: 10 ms of silence before, 50 ms after.
- **Levels:** tool cues around −9 dBFS (`tool-end` a little softer than `tool-start`), `compact` ~−7, `permission` loudest (~−4.5), `stop` level with permission's call. Where a cue reuses another cue's material, keep the same gain, so it sounds like the same voice.
- **Randomness** only with a fixed seed, re-created per take, so every pitch twin is the same song.
- **Frequency range:** fundamentals stay within 80–5700 Hz (`F_MIN`, `F_MAX` in `render.py`). Twins that would leave the range are pulled back to its edge. Birdie's `_high` twins above ~5.7 kHz sounded too shrill.
- **Robot is Birdie's antithesis:** low fundamentals (90–450 Hz), band-limited saw and square waves (harmonics only up to ~1–1.5 kHz, so they're warm, not buzzy), short soft envelopes. It's meant as comfortable background sound.
