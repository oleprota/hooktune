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
- **Tūī is a draft, modelled on a recording** (a quarrel, 24 s; the recording is not in the repo and nothing is sampled from it). `TUI_CALLS` in `render.py` copies 16 measured calls; `TUI` arranges them into takes. What the measurements taught:
  - The bird is low: bells at 857, 1027, 1824 and 2715 Hz. The bell colour is the third harmonic speaking about 30 ms before the fundamental swells, not a sharp attack.
  - Two voices: a bark is 935 Hz and 667 Hz driven into each other (sum tones, 268 Hz beat), a growl is 576 and 683 Hz side by side (107 Hz beat). `rub` makes the first, two `voice` calls the second.
  - Creaks are clicks about 39 a second, each ringing 0.9, 2.5, 5 and 7.5 kHz; coughs are the same idea at about 47 a second.
  - Dry synthesis looks wrong next to a field recording: `room` adds a short noisy tail. In takes it is much shorter.
  - Families: `tool-start` is a struck bell that holds or climbs, `tool-end` a click, knock or fall, `tool-fail` barks and coughs, `permission` a sung phrase that ends in a creak, `stop` the same phrase coming to rest on a low bell, `compact` wings and muttering.
- **Equal peaks are not equal loudness.** At the same peak, clicks and coughs measure up to 10 dB(A) quieter than bells. Flatten their spikes (`press`), and let bells sit up to 1 dB lower.
- **Copying a recording:** compare spectrograms side by side after every change, and check that each recorded call is closest to its own copy, not to another one.
