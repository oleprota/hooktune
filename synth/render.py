"""Pack recipes. `synth/render <pack> [outdir]` writes WAVs (default: a new scratch folder)."""
import sys, tempfile, wave
from pathlib import Path
import numpy as np

SR = 44100
LOW = 2 ** (-5 / 12)   # five semitones down
HIGH = 2 ** (3 / 12)   # three semitones up
PITCH = {"": 1, "_low": LOW, "_high": HIGH}
ALL, NL = ("", "_low", "_high"), ("", "_low")  # which variants a take ships; default ALL
F_MIN, F_MAX = 40.0, 5200.0  # operating range for twin fundamentals (Hz); twins are pulled back inside it
SEEN = []                    # every oscillator reports its frequency curve here, so render can check the range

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
    SEEN.append(f)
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
  "tool-start": [("tweet",          B(lambda c: c(.13, 2800, 4600, "exp", h2=.1)), NL),
                 ("wide_sweep",     B(lambda c: c(.14, 2200, 5200, "exp", h2=.1)), NL),
                 ("two_chirps",     B(lambda c: seq(c(.06, 3000, 4400, "exp", amp=.8), gap(.035), c(.07, 3500, 5100, "exp"))), NL),
                 ("fluttery_tswee", B(lambda c: c(.16, 3000, 4900, "exp", vib=260, vibr=38, h2=.12)), NL),
                 ("arch_tswit",     B(lambda c: c(.14, 3000, 4200, "arch", h2=.1)), NL),
                 ("triple_pips",    B(lambda c: seq(c(.035, 3200, 4000, "exp", amp=.7), gap(.025), c(.035, 3600, 4400, "exp", amp=.85),
                                                    gap(.025), c(.04, 4000, 4800, "exp")))),
                 ("slur_up",        B(lambda c: seq(c(.07, 2600, 3400, "exp", amp=.8), gap(.02), c(.09, 3600, 5000, "exp", vib=150, vibr=40))))],
  "tool-end":   [("chip_chip",      B(lambda c: seq(c(.07, 4200, 3300), gap(.06), c(.07, 3900, 3000))), ("", "_high")),
                 ("falling_pew",    B(lambda c: c(.13, 5200, 2700, "exp", h2=.1)), ("",)),
                 ("stepping_chips", B(lambda c: seq(c(.045, 4700, 4100), gap(.04), c(.045, 4200, 3600, amp=.85),
                                                    gap(.04), c(.05, 3700, 3100, amp=.7)))),
                 ("pew_it",         B(lambda c: seq(c(.07, 4500, 3000, "exp"), gap(.025), c(.08, 3100, 4300, "exp", vib=120, vibr=30, amp=.9)))),
                 ("tsew",           B(lambda c: c(.1, 4800, 3400, "exp", h2=.1)), NL),
                 ("chee_oo",        B(lambda c: seq(c(.05, 4600, 4200, amp=.8), gap(.02), c(.11, 4000, 2800, "exp"))), NL),
                 ("double_tsip",    B(lambda c: seq(c(.05, 5000, 4300), gap(.05), c(.05, 5000, 4300, amp=.7))), ("_low",)),
                 ("wobble_down",    B(lambda c: c(.15, 4800, 3000, "exp", vib=180, vibr=34, h2=.1)), NL)],
  "tool-fail":  [("drooping_tsee",  B(lambda c: seq(c(.12, 3400, 2600, "exp", vib=60, vibr=20), gap(.04), c(.18, 2600, 1800, "exp", vib=60, vibr=16)))),
                 ("sad_pew",        B(lambda c: c(.25, 3600, 1900, "exp", vib=90, vibr=12, h2=.2))),
                 ("low_chuck",      B(lambda c: seq(c(.06, 2200, 1700, h2=.3), gap(.05), c(.06, 2000, 1500, h2=.3, amp=.8))))],
  "permission": [("fee_bee_trill",  B(lambda c: seq(sweeps(c), trill(c))), NL)],
  "compact":    [("warble",         B(warble), NL)],
  "stop":       [("sweeps_two_notes", B(stop_sweeps), NL),
                 ("ti_to_ti_to",    B(lambda c: seq(*[seq(c(.09, 5200, 4800), gap(.05), c(.12, 3500, 3300), gap(.11))] * 3)), NL)],
}
BIRDIE_DB = {"tool-start": db(.35), "tool-end": db(.32), "tool-fail": db(.35), "permission": db(.6),
             "compact": db(.45), "stop": db(.6)}  # levels from the approved recipe
BIRDIE_DEFAULT = (B(lambda c: c(.06, 4000, 3400)), db(.3))  # pack-root default: one soft chip

def finish(y, db, fade=.008):
    y = y.copy(); n = int(fade * SR)
    y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n)
    return np.int16(np.round(y / np.abs(y).max() * 10 ** (db / 20) * 32767))

def write(path, pcm):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

# --- Robot: Birdie's antithesis. Low, square-heavy, a bit harsh, short: background, not alarm ---
def osc(dur, f0, f1=None, wave="square", shape="exp", wob=(0, 0), top=3500, amp=1.0, atk=.002, decay=3.0):
    """Band-limited square or saw (harmonics up to `top` Hz: the buzz is what makes a 60 Hz tone audible on
    laptop speakers), gliding f0->f1 Hz, optional wobble (rate Hz, depth Hz), fast attack, exponential decay."""
    f1 = f1 or f0
    n = int(SR * dur); t = np.linspace(0, 1, n, endpoint=False)
    f = f0 * (f1 / f0) ** t if shape == "exp" else f0 + (f1 - f0) * t
    if wob[1]: f = f + wob[1] * np.sin(2 * np.pi * wob[0] * t * dur)
    SEEN.append(f)
    ph = 2 * np.pi * np.cumsum(f) / SR
    hs = range(1, max(2, int(top / f.max()) + 1), 1 if wave == "saw" else 2)
    y = sum(np.sin(h * ph) / h for h in hs)
    env = np.minimum(1, t * dur / atk) * np.exp(-decay * t) * np.minimum(1, (1 - t) / .1)
    return amp * env * y

def R(build):
    """Wrap a builder(o) where o is osc with every frequency (and wobble depth) scaled by k."""
    def at(k):
        o = lambda d, f0, f1=None, *a, wob=(0, 0), **kw: osc(d, f0 * k, f1 and f1 * k, *a, wob=(wob[0], wob[1] * k), **kw)
        out = build(o)
        return (pad(out[0]), out[1]) if isinstance(out, tuple) else pad(out)
    return at

ROBOT = {
  "tool-start": [("bloop_up",   R(lambda o: o(.12, 65, 98))),
                 ("two_blips",  R(lambda o: seq(o(.05, 73, decay=4), gap(.03), o(.06, 92, decay=4)))),
                 ("step_up",    R(lambda o: seq(o(.04, 62, decay=5, amp=.8), gap(.015), o(.04, 73, decay=5, amp=.9),
                                                gap(.015), o(.05, 87, decay=5))))],
  "tool-end":   [("bloop_down", R(lambda o: o(.12, 98, 65))),
                 ("blip_drop",  R(lambda o: seq(o(.05, 92, decay=4), gap(.03), o(.07, 69, decay=4, amp=.85)))),
                 ("thunk",      R(lambda o: o(.09, 62, 49, decay=6)))],
  "tool-fail":  [("low_buzz",   R(lambda o: o(.35, 55, 46, wave="saw", wob=(7, 3), decay=2.5))),
                 ("uh_oh",      R(lambda o: seq(o(.12, 82, decay=3), gap(.04), o(.18, 62, decay=3))))],
  "permission": [("beep_beep_boop", R(lambda o: seq(o(.11, 165, decay=2), gap(.06), o(.11, 165, decay=2),
                                                   gap(.06), o(.22, 220, decay=2))))],
  "compact":    [("whirr",      R(lambda o: o(1.2, 45, 90, wave="saw", wob=(6, 5), atk=.08, decay=1.5)))],
  "stop":       [("settle",     R(lambda o: seq(o(.14, 131, decay=3), gap(.04), o(.14, 98, decay=3),
                                                gap(.04), o(.35, 65, decay=2.5)))),
                 ("hum_down",   R(lambda o: o(.5, 110, 55, wave="saw", decay=2.5)))],
}
ROBOT_DB = {"tool-start": -9.0, "tool-end": -9.5, "tool-fail": -9.0, "permission": -5.0, "compact": -7.0, "stop": -6.0}
ROBOT_DEFAULT = (R(lambda o: o(.06, 73, decay=5)), -10.0)

def fit(build, k):
    """Build at pitch k; if a twin's fundamental leaves [F_MIN, F_MAX], rebuild pulled back to the edge.
    Base takes (k == 1) are the approved sounds and stay as written."""
    SEEN.clear(); y = build(k)
    if k == 1: return y
    lo = min(f.min() for f in SEEN); hi = max(f.max() for f in SEEN)
    if hi > F_MAX: k *= F_MAX / hi
    elif lo < F_MIN: k *= F_MIN / lo
    else: return y
    SEEN.clear(); return build(k)

def render(recipe, out, peaks=None, default=None):
    peaks = peaks or {}
    for cue, takes in recipe.items():
        n = 0
        for name, build, *keep in takes:
            for suffix in keep[0] if keep else ALL:  # twins sit right after their original
                n += 1; y = fit(build, PITCH[suffix])
                y, level = y if isinstance(y, tuple) else (y, peaks.get(cue, -9.0))
                write(out / cue / f"{n:02d}_{name}{suffix}.wav", finish(y, level))
    if default:
        write(out / "default.wav", finish(fit(default[0], 1), default[1]))

PACKS = {"birdie": lambda out: render(RECIPE, out, BIRDIE_DB, BIRDIE_DEFAULT), "robot": lambda out: render(ROBOT, out, ROBOT_DB, ROBOT_DEFAULT)}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in PACKS:
        sys.exit(f"usage: render <{'|'.join(PACKS)}> [outdir]")
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(tempfile.mkdtemp(prefix=f"hooktune-{sys.argv[1]}-"))
    PACKS[sys.argv[1]](out)
    print(out)
