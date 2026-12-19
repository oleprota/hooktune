"""Pack recipes. `synth/render <pack> [outdir]` writes WAVs (default: a new scratch folder)."""
import sys, tempfile, wave
from pathlib import Path
import numpy as np

SR = 44100
LOW = 2 ** (-5 / 12)   # five semitones down
HIGH = 2 ** (3 / 12)   # three semitones up
VARIANTS = [("", 1), ("_low", LOW), ("_high", HIGH)]  # every take gets both twins

def gap(d): return np.zeros(int(d * SR))
def seq(*p): return np.concatenate(p)
def db(lin): return 20 * np.log10(lin)

# --- Birdie: ported from synth/recipes/birdie_recipe.py (the approved sounds) ---
def chirp(dur, f0, f1, shape="lin", vib=0, vibr=0, amp=1.0, h2=0.15):
    """One bird note: sine sweeping f0->f1 Hz (lin/exp/arch), optional vibrato (vib Hz deep at vibr Hz),
    a faint octave harmonic (h2) and a soft attack/decay envelope."""
    n = int(SR * dur); t = np.linspace(0, 1, n, endpoint=False)
    f = {"lin": lambda: f0 + (f1 - f0) * t, "exp": lambda: f0 * (f1 / f0) ** t,
         "arch": lambda: f0 + (f1 - f0) * np.sin(np.pi * t)}[shape]()
    if vib: f = f + vib * np.sin(2 * np.pi * vibr * t * dur)
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.minimum(1, t / 0.08) * np.exp(-2.2 * t) * np.minimum(1, (1 - t) / 0.15)
    return amp * env * (np.sin(ph) + h2 * np.sin(2 * ph))

def pad(y): return seq(gap(.01), y, gap(.05))  # 10 ms before, 50 ms after, as in the recipe

def B(build):
    """Wrap a builder(c) where c is chirp with every frequency (and vibrato depth) scaled by k."""
    def at(k):
        c = lambda d, f0, f1, *a, vib=0, **kw: chirp(d, f0 * k, f1 * k, *a, vib=vib * k, **kw)
        out = build(c)
        return (pad(out[0]), out[1]) if isinstance(out, tuple) else pad(out)
    return at

def trill(c): return seq(*[seq(c(.035, 5000, 3800, amp=.7), gap(.015)) for _ in range(8)])
def sweeps(c): return seq(c(.35, 3900, 3850, vib=30, vibr=6, h2=.05), gap(.08),
                          c(.4, 3300, 3200, vib=30, vibr=6, h2=.05), gap(.12))

def warble(c):
    r = np.random.default_rng(7)  # fixed seed: same song every render and every pitch
    notes = []
    for i, b in enumerate([3200, 3800, 3500, 4200, 3900, 4600, 4100, 3600]):
        notes += [c(.11 + .03 * (i % 3), b, b * r.uniform(1.15, 1.35), "arch", vib=80, vibr=18, amp=r.uniform(.6, 1)), gap(.05)]
    return seq(*notes, trill(c) * .7)

def stop_sweeps(c):
    """Permission's sweeps at the same gain as in permission, then two soft notes."""
    note = lambda d, f: c(d, f, f - 100, "lin", amp=.9, h2=.08)
    y = seq(sweeps(c), note(.1, 3600), gap(.05), note(.14, 3600))
    return y, db(.6 * np.abs(y).max() / np.abs(seq(sweeps(c), trill(c))).max())

RECIPE = {
  # frequent cues get many takes from the start, so repeats are rare
  "tool-start": [("tweet",          B(lambda c: c(.13, 2800, 4600, "exp", h2=.1))),
                 ("wide_sweep",     B(lambda c: c(.14, 2200, 5200, "exp", h2=.1))),
                 ("two_chirps",     B(lambda c: seq(c(.06, 3000, 4400, "exp", amp=.8), gap(.035), c(.07, 3500, 5100, "exp")))),
                 ("fluttery_tswee", B(lambda c: c(.16, 3000, 4900, "exp", vib=260, vibr=38, h2=.12))),
                 ("rising_pip",     B(lambda c: c(.09, 3200, 4800, "exp", h2=.1))),
                 ("arch_tswit",     B(lambda c: c(.14, 3000, 4200, "arch", h2=.1))),
                 ("triple_pips",    B(lambda c: seq(c(.035, 3200, 4000, "exp", amp=.7), gap(.025), c(.035, 3600, 4400, "exp", amp=.85),
                                                    gap(.025), c(.04, 4000, 4800, "exp")))),
                 ("slur_up",        B(lambda c: seq(c(.07, 2600, 3400, "exp", amp=.8), gap(.02), c(.09, 3600, 5000, "exp", vib=150, vibr=40))))],
  "tool-end":   [("chip_chip",      B(lambda c: seq(c(.07, 4200, 3300), gap(.06), c(.07, 3900, 3000)))),
                 ("falling_pew",    B(lambda c: c(.13, 5200, 2700, "exp", h2=.1))),
                 ("stepping_chips", B(lambda c: seq(c(.045, 4700, 4100), gap(.04), c(.045, 4200, 3600, amp=.85),
                                                    gap(.04), c(.05, 3700, 3100, amp=.7)))),
                 ("pew_it",         B(lambda c: seq(c(.07, 4500, 3000, "exp"), gap(.025), c(.08, 3100, 4300, "exp", vib=120, vibr=30, amp=.9)))),
                 ("tsew",           B(lambda c: c(.1, 4800, 3400, "exp", h2=.1))),
                 ("chee_oo",        B(lambda c: seq(c(.05, 4600, 4200, amp=.8), gap(.02), c(.11, 4000, 2800, "exp")))),
                 ("double_tsip",    B(lambda c: seq(c(.05, 5000, 4300), gap(.05), c(.05, 5000, 4300, amp=.7)))),
                 ("wobble_down",    B(lambda c: c(.15, 4800, 3000, "exp", vib=180, vibr=34, h2=.1)))],
  "tool-fail":  [("drooping_tsee",  B(lambda c: seq(c(.12, 3400, 2600, "exp", vib=60, vibr=20), gap(.04), c(.18, 2600, 1800, "exp", vib=60, vibr=16)))),
                 ("sad_pew",        B(lambda c: c(.25, 3600, 1900, "exp", vib=90, vibr=12, h2=.2))),
                 ("low_chuck",      B(lambda c: seq(c(.06, 2200, 1700, h2=.3), gap(.05), c(.06, 2000, 1500, h2=.3, amp=.8))))],
  "permission": [("fee_bee_trill",  B(lambda c: seq(sweeps(c), trill(c))))],
  "compact":    [("warble",         B(warble))],
  "stop":       [("sweeps_two_notes", B(stop_sweeps)),
                 ("ti_to_ti_to",    B(lambda c: seq(*[seq(c(.09, 5200, 4800), gap(.05), c(.12, 3500, 3300), gap(.11))] * 3)))],
}
BIRDIE_DB = {"tool-start": db(.35), "tool-end": db(.32), "tool-fail": db(.35), "permission": db(.6),
             "compact": db(.45), "stop": db(.6)}  # levels from the approved recipe
BIRDIE_DEFAULT = (B(lambda c: c(.06, 4000, 3400)), db(.3))  # pack-root default: one soft chip
PEAK_DB = {"permission": -5.0}  # Robot: permission louder; everything else -9 dBFS

def finish(y, db, fade=.008):
    y = y.copy(); n = int(fade * SR)
    y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n)
    return np.int16(np.round(y / np.abs(y).max() * 10 ** (db / 20) * 32767))

def write(path, pcm):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

def bleep(dur, f0, f1=None, wob=(0, 0), duty=.5):
    """Robot square wave: glide f0->f1 (Hz), optional burble (rate Hz, depth Hz), hard-edged amplitude."""
    n = int(dur * SR); t = np.arange(n) / SR
    f = np.linspace(f0, f1 if f1 else f0, n) + wob[1] * np.sign(np.sin(2 * np.pi * wob[0] * t))
    ph = np.cumsum(f) / SR % 1
    return np.where(ph < duty, 1.0, -1.0) * np.minimum(1, np.minimum(t, dur - t) / .004)

def chatter(dur, base, steps=8):
    """Droid burble: a stream of short square blips at pseudo-random pitches around base."""
    r = np.random.default_rng(int(base))
    return seq(*[seq(bleep(dur / steps * .8, base * r.uniform(.6, 1.6)), gap(dur / steps * .2)) for _ in range(steps)])

ROBOT = {
  "tool-start": [("bleep",  lambda k: bleep(.1, 900*k, 1400*k)),
                 ("blip2",  lambda k: seq(bleep(.06, 800*k), gap(.03), bleep(.08, 1200*k))),
                 ("burble", lambda k: chatter(.2, 1000*k, 5))],
  "tool-end":   [("boop",   lambda k: seq(bleep(.07, 1200*k), gap(.03), bleep(.07, 800*k))),
                 ("down",   lambda k: bleep(.14, 1400*k, 700*k)),
                 ("chirp",  lambda k: chatter(.18, 900*k, 4))],
  "tool-fail":  [("buzz",   lambda k: seq(bleep(.3, 400*k, 200*k, (30, 40*k)), gap(.05), bleep(.4, 300*k, 120*k, (25, 30*k)))),
                 ("sad",    lambda k: bleep(.7, 700*k, 150*k, (12, 60*k), duty=.3))],
  "permission": [("alert",  lambda k: seq(bleep(.2, 1200*k), gap(.05), bleep(.2, 1600*k), gap(.05), bleep(.3, 1200*k, 1600*k, (14, 150*k)))),
                 ("query",  lambda k: seq(chatter(.5, 1100*k, 6), gap(.05), bleep(.45, 900*k, 1800*k)))],
  "compact":    [("whirr",  lambda k: bleep(1.4, 300*k, 1200*k, (9, 80*k), duty=.4)),
                 ("burble", lambda k: chatter(1.5, 800*k, 14))],
  "stop":       [("done",   lambda k: seq(bleep(.12, 800*k), gap(.04), bleep(.12, 1000*k), gap(.04), bleep(.4, 1300*k, 600*k, (10, 60*k)))),
                 ("chat",   lambda k: seq(chatter(.5, 1000*k, 8), gap(.05), bleep(.35, 1200*k, 500*k)))],
}

def render(recipe, out, peaks=None, default=None):
    peaks = peaks or {}
    for cue, takes in recipe.items():
        for i, (name, build) in enumerate(takes):
            for j, (suffix, k) in enumerate(VARIANTS):
                n = j * len(takes) + i + 1  # normals first, then the low twins, then the high twins
                y = build(k)
                y, level = y if isinstance(y, tuple) else (y, peaks.get(cue, PEAK_DB.get(cue, -9.0)))
                write(out / cue / f"{n:02d}_{name}{suffix}.wav", finish(y, level))
    if default:
        write(out / "default.wav", finish(default[0](1), default[1]))

PACKS = {"birdie": lambda out: render(RECIPE, out, BIRDIE_DB, BIRDIE_DEFAULT), "robot": lambda out: render(ROBOT, out)}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in PACKS:
        sys.exit(f"usage: render <{'|'.join(PACKS)}> [outdir]")
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(tempfile.mkdtemp(prefix=f"hooktune-{sys.argv[1]}-"))
    PACKS[sys.argv[1]](out)
    print(out)
