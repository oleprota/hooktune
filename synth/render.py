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

# --- Tūī: two voices at once. Bell notes, clicks, coughs and rattles, modelled on measured calls of a quarrel ---
# Times are in ms, levels in dB. A "curve" is [(ms, value), ...]; a plain number is constant.
def curve(pts, n, log=False):
    if np.isscalar(pts): return np.full(n, float(pts))
    ms, v = zip(*pts); t = np.arange(n) * 1000 / SR
    return np.exp(np.interp(t, ms, np.log(v))) if log else np.interp(t, ms, v)

def lin(dbs): return 10 ** (dbs / 20)

class Tui:
    """The instrument at pitch k: every frequency is scaled, times are not. All noise comes from one seed per take.
    life: how alive the tones are (0 = clean sines, 1 = as measured on the recorded bells): breath, jitter, shimmer."""
    def __init__(self, k, seed, life=0, throat=None):
        self.k, self.throat = k, throat or k  # throat: pitch of clicks and air, which can stay put while the voices move
        self.r, self.life, self.lr = np.random.default_rng(seed), life, np.random.default_rng(seed + 100)

    def drift(self, n, hz):
        """A smooth random curve, mean 0, spread 1, moving up to about hz times a second."""
        m = int(n * 2 * hz / SR) + 3; return np.interp(np.arange(n), np.arange(m) * SR / (2 * hz), self.lr.normal(size=m)) * 1.2

    def alive(self, ph, levels, n, shaky):
        """The partials as the bird sings them: each starts up to 5 ms late and flickers by itself (about 2 to 3 dB), and each
        carries breath, noise some 200 Hz wide round the partial, that puffs at the onset and is mostly gone in 100 ms."""
        y = 0; t = np.arange(n) * 1000 / SR; puff = .1 + np.exp(-t / 34); wide = lambda hz: self.drift(n, hz) + 1j * self.drift(n, hz)
        for h, l in levels.items():
            late = self.lr.uniform(0, 5) if h != 1 else 0; weak = min(1, (1800 / (h * np.median(np.diff(ph)) * SR / 2 / np.pi)) ** .5) if h == 1 else 1
            a = lin(curve([(m + late * (i < len(l) - 1), d) for i, (m, d) in enumerate(l)] if not np.isscalar(l) else l, n))
            y = y + a * lin(4 * shaky * min(self.life, 1) * self.drift(n, 60)) * np.sin(h * ph)
            y = y + a * puff * weak * self.life * ((.3 * wide(190) + .12 * wide(900)) * np.exp(1j * h * ph)).imag
        return y

    def voice(self, ms, f, levels, shake=0, shaky=1):
        """One side of the syrinx: a gliding tone f with its own level curve per harmonic {1: [...], 3: [...]}.
        shake: random pitch jitter (fraction), for a hoarse note.
        shaky: how much of life's jitter and shimmer it gets; the long whistle and the hums are far steadier than the bells."""
        n = int(ms * SR / 1000); f = curve(f, n, True) * self.k
        if shake: f = f * (1 + shake * np.interp(np.arange(n), np.arange(0, n + 90, 90), self.r.normal(size=len(range(0, n + 90, 90)))))
        if self.life: f = f * 2 ** (18 * shaky * min(self.life, 1) * self.drift(n, 35) / 1200)
        SEEN.append(f); ph = 2 * np.pi * np.cumsum(f) / SR
        if self.life: return self.alive(ph, levels, n, shaky)
        return sum(lin(curve(l, n)) * np.sin(h * ph) for h, l in levels.items())

    def rub(self, ms, fa, fb, mix, level, shake=.004):
        """Two voices driven into each other: sum tones m*fa + n*fb, the source of the bark. mix: {(m, n): dB}."""
        n = int(ms * SR / 1000); slow = np.arange(0, n + 60, 60)
        a, b = (curve(f, n, True) * self.k * (1 + shake * np.interp(np.arange(n), slow, self.r.normal(size=len(slow)))) for f in (fa, fb))
        SEEN.extend((a, b)); pa, pb = (2 * np.pi * np.cumsum(f) / SR for f in (a, b))
        return lin(curve(level, n)) * sum(lin(d) * np.sin(i * pa + j * pb + self.r.uniform(0, 6.28)) for (i, j), d in mix.items())

    def air(self, ms, bands, level):
        """Noise with resonances [(Hz, width Hz, dB)]: coughs, breath, wings."""
        n = int(ms * SR / 1000); f = np.fft.rfftfreq(n, 1 / SR)
        shape = sum(lin(d) * np.exp(-.5 * ((f - c * self.throat) / (w * self.throat)) ** 2) for c, w, d in bands)
        y = np.fft.irfft(np.fft.rfft(self.r.normal(size=n)) * shape, n)
        return lin(curve(level, n)) * y / (np.sqrt((y ** 2).mean()) + 1e-9) * .35

    def knocks(self, ms, at, rings, level=0, up=1.0):
        """Clicks at the given times, each ringing the throat's resonances [(Hz, decay ms, dB)]; up: glide of each ring."""
        n = int(ms * SR / 1000); y = np.zeros(n); amp = lin(curve(level, n))
        for t0 in at:
            i = int(t0 * SR / 1000); t = np.arange(n - i) / SR
            for f, d, a in rings:
                g = f * self.throat * (1 + (up - 1) * np.minimum(1, t * 1000 / d))
                y[i:] += amp[min(i, n - 1)] * lin(a) * np.minimum(1, t / .0004) * np.exp(-t * 1000 / d) * np.sin(2 * np.pi * np.cumsum(g) / SR + self.r.uniform(0, 6.28))
        return y

def lay(*parts):
    """Mix parts at offsets: lay((0, y1), (75, y2)) in ms."""
    y = np.zeros(max(int(t * SR / 1000) + len(p) for t, p in parts))
    for t, p in parts: i = int(t * SR / 1000); y[i:i + len(p)] += p
    return y

def room(v, y, wet=-9, ms=45):
    """The smear real branches and leaves put on a call: noise tail falling 60 dB over about 3*ms, mixed in at wet dB."""
    n = int(3 * ms * SR / 1000); tail = v.r.normal(size=n) * np.exp(-np.arange(n) * 2.3 / (ms * SR / 1000))
    m = len(y) + n; w = np.fft.irfft(np.fft.rfft(y, m) * np.fft.rfft(tail / np.sqrt((tail ** 2).sum()), m), m)
    return np.concatenate([y, np.zeros(n)]) + lin(wet) * w

def soft(y, a=2, b=8):
    """Fade the first a ms and the last b ms."""
    y = y.copy(); a, b = int(a * SR / 1000), int(b * SR / 1000)
    y[:a] *= np.linspace(0, 1, a); y[-b:] *= np.linspace(1, 0, b); return y

def gain(y, d): return y * lin(d)

# The calls. Each copies one measured call of the recording (its place in seconds is in the comment); arguments let takes shorten it.
def strike(v, ms=165, click=0):  # 9.45 and 3.18: 857 Hz bell; the third harmonic speaks first, the fundamental swells after it
    s = ms / 165
    return soft(lay((0, v.voice(ms, [(0, 880), (12, 862), (30, 855)],
        {1: [(0, -40), (6, -14), (22, -10), (32, -2), (50, -1), (57, -6), (68, -1), (90, -6), (100, -5), (128, -9), (165 * s, -34)],
         2: [(0, -40), (4, -26), (60, -34), (120, -60)], 3: [(0, -50), (4, 0), (22, -1), (35, -7), (60, -10), (80, -18), (100, -28), (165, -45)],
         4: [(0, -50), (4, -17), (40, -24), (110, -45)], 5: [(0, -50), (4, -20), (45, -40)], 6: [(0, -50), (4, -14), (40, -24), (80, -45)],
         7: [(0, -50), (4, -17), (40, -26), (75, -45)], 8: [(0, -50), (4, -26), (30, -50)]})),
        (1, gain(v.knocks(20, [0], [(2700, 2.5, -8), (4300, 2, -14)]), click))))

def hums(v):  # 2.47 to 2.90: one low tone in pulses, its third harmonic opening and closing on top
    return soft(v.voice(430, 858, {1: [(0, -40), (20, -8), (40, -5), (65, -8), (90, -14), (120, -7), (140, -5), (175, -9), (200, -7), (240, -6), (270, -13), (292, -11), (310, -2), (330, 0), (360, -2), (400, -7), (412, -22), (430, -45)],
                                  2: [(0, -60), (200, -36), (400, -34), (430, -60)],
                                  3: [(0, -34), (40, -24), (90, -34), (170, -36), (198, -16), (215, -3), (245, -4), (265, -10), (292, -22), (312, -13), (340, -13), (365, -22), (380, -38), (430, -60)]}, shaky=.35))

def tick(v): return lay((0, v.knocks(45, [0], [(7600, 5, -5), (8300, 12, -8), (4400, 8, -18), (2900, 3, -14)])),
                        (2, v.air(70, [(8150, 260, 0), (4450, 200, -12)], [(0, -14), (12, -12), (45, -16), (70, -42)])))  # 4.485: a click ringing near 8 kHz

def fifth(v, ms=215):  # 4.525 and 4.60: two bells a fifth apart (2715 and 1824 Hz), the second voice enters while the first still rings
    return soft(lay((0, v.voice(150, [(0, 2790), (12, 2740), (35, 2710)], {1: [(0, -50), (8, -8), (16, 0), (50, -1), (60, -8), (70, -3), (82, -12), (100, -22), (150, -45)], 2: [(0, -60), (15, -26), (70, -30), (110, -60)]})),
                    (75, v.voice(ms - 75, [(0, 1870), (15, 1840), (35, 1824)], {.5: [(0, -40), (12, -20), (40, -26), (90, -28), (140, -45)], 1: [(0, -45), (12, -16), (30, -4), (62, 0), (78, -6), (95, -14), (140, -28)], 2: [(0, -60), (30, -28), (80, -40), (140, -60)]}))))

def slump(v, hold=190):  # 5.08 to 5.36: a long 1027 Hz whistle that slumps at the end while its overtones smear out
    e = 25 + hold
    f = [(0, 1030), (e, 1030), (e + 14, 940), (e + 35, 770), (e + 90, 610)]
    return soft(lay((0, v.voice(e + 90, f, {1: [(0, -30), (18, -3), (40, 0), (e, 0), (e + 14, -3), (e + 35, -9), (e + 60, -20), (e + 90, -36)], 2: [(0, -50), (30, -28), (e, -30), (e + 30, -40)],
                                           3: [(0, -50), (40, -28), (e, -24), (e + 10, -14), (e + 25, -14), (e + 60, -32), (e + 90, -50)], 5: [(0, -50), (30, -24), (e, -15), (e + 25, -16), (e + 60, -32), (e + 90, -50)]}, shaky=.1)),
                    (e, v.air(80, [(2500, 350, 0), (4500, 450, -3)], [(0, -40), (14, -14), (40, -20), (80, -45)]))))

def melody(v, trill=1.0):  # 5.59 to 6.07: a climb of 879, 1214, 1604 Hz, each note led by a different overtone;
    # the other voice trills over the last one, three falls from 7.2 to 6.2 kHz (trill scales it, 0 = off)
    return soft(lay((0, .6 * v.voice(125, [(0, 895), (15, 879)], {1: [(0, -40), (12, -8), (60, -4), (95, -8), (125, -36)], 3: [(0, -40), (10, -8), (55, -5), (90, -10), (120, -36)], 4: [(0, -50), (50, -20), (110, -50)], 5: [(0, -40), (10, -6), (50, 0), (85, -4), (120, -34)], 6: [(0, -50), (50, -24), (110, -50)]})),
                    (140, v.voice(100, 1214, {1: [(0, -40), (12, -13), (70, -11), (100, -36)], 3: [(0, -40), (12, -5), (45, -2), (75, -5), (100, -34)], 5: [(0, -60), (50, -28), (100, -60)]})),
                    (235, v.voice(250, [(0, 1620), (20, 1604)], {1: [(0, -40), (20, -8), (120, -6), (190, -12), (250, -36)], 2: [(0, -50), (140, -20), (160, -4), (190, 0), (215, -4), (250, -34)]})),
                    *[(222 + 47 * i, gain(v.voice(60, [(0, 6900 * trill), (12, 6700 * trill), (28, 6350 * trill), (60, 6250 * trill)], {1: [(0, -34), (8, -10), (22, -5), (35, -10), (60, -36)]}, .006), i + 4)) for i in range(3) if trill]))

def yelp(v):  # 6.12 to 6.42: a yelp up into 1028 Hz, then the octave struck twice
    return soft(lay((0, v.voice(90, [(0, 420), (10, 580), (20, 890), (30, 990), (42, 1025)], {1: [(0, -40), (10, -20), (30, -7), (40, 0), (52, -2), (62, -10), (90, -32)], 3: [(0, -40), (14, -14), (24, -8), (36, -20), (60, -40)], 5: [(0, -40), (14, -12), (26, -7), (45, -14), (75, -40)]})),
                    (113, v.voice(75, [(0, 2060), (25, 2034)], {.5: [(0, -40), (20, -19), (75, -26)], 1: [(0, -40), (9, -4), (18, 0), (35, -1), (50, -12), (75, -22)], 2: [(0, -50), (10, -14), (35, -12), (55, -24), (75, -34)]})),
                    (186, v.voice(105, [(0, 2060), (12, 2080), (70, 2085)], {.5: [(0, -26), (20, -20), (105, -36)], 1: [(0, -22), (12, -5), (21, 0), (45, -6), (75, -13), (105, -36)], 2: [(0, -34), (20, -14), (50, -16), (105, -46)]}))))

BARK = {(0, 1): -6, (1, 0): -2, (0, 2): 0, (1, 1): -3, (2, 0): 0, (1, 2): -4, (2, 1): -10, (3, 0): -5, (0, 4): -16, (2, 2): -17, (1, 4): -20, (3, 2): -21, (4, 1): -20, (5, 0): -20, (5, 1): -20}
def bark(v, ms=170):  # 2.11, 2.28 and 8.42: voices at 935 and 667 Hz driven into each other: 268 Hz beats, sum tones, breath, a sinking tail
    lv = [(0, -40), (3, -3), (25, 0), (60, -1), (85, -6), (110, -14), (ms, -40)]
    return soft(lay((0, gain(v.rub(ms, 935, [(0, 672), (70, 667), (ms, 640)], BARK, lv, .008), -9)),
                    (0, v.knocks(20, [0], [(5000, 3, -6), (7200, 2, -12), (1800, 3, -8)])),
                    (0, v.air(ms, [(1700, 900, -3), (3600, 1200, -5), (5100, 380, 2), (7400, 900, -3)], [(p, d) for p, d in lv])),
                    (75, v.voice(ms - 75, [(0, 670), (30, 640), (ms - 75, 440)], {1: [(0, -30), (15, -13), (45, -13), (ms - 75, -34)]}))), 1)

def cough(v, n=4):  # 1.62, 1.83 and 7.93: n throat pulses about 47 a second through resonances at 0.95, 2.65 and 5.0 kHz
    at = [2 + 21.4 * i + d for i, d in zip(range(n), (0, 2, -1, 1, 3, 0))]; ms = at[-1] + 50
    env = [(0, -40)] + [q for a, lvl in zip(at, (-7, -4, 0, -1, -8, -10)) for q in ((a, lvl), (a + 9, lvl - 3), (a + 17, lvl - 11))] + [(ms, -42)]
    return soft(lay((0, v.air(ms, [(850, 90, 1), (1080, 110, 0), (2660, 90, -10), (3000, 1600, -20), (4950, 170, -4), (5200, 110, -9)], env)),
                    (0, v.knocks(ms, at[:4], [(940, 5, -8), (4980, 3, -13)]))))

def rattle(v, n=11, rate=39.2):  # 15.68 to 15.96: a creak: clicks 39 a second, each ringing 0.9, 2.5, 5.0 and 7.5 kHz
    at = [2 + i * 1000 / rate + v.r.uniform(-1, 1) for i in range(n)]; ms = at[-1] + 45
    return soft(lay((0, v.knocks(ms, at, [(900, 6, -12), (2480, 4, -7), (4980, 4.5, -2), (7500, 3, -5)])),
                    (0, v.air(ms, [(900, 110, -12), (2480, 220, -4), (3800, 1500, -14), (4980, 260, 0), (7550, 330, -3)], [(0, -30), (4, -3), (ms - 55, -4), (ms - 35, -12), (ms, -42)]))))

def tok(v, glug=True):  # 16.54 and 16.67: a hard click that rings at 2.92 and 8.0 kHz, then a wet knock that sinks from 1.3 to 0.6 kHz
    ring = lay((0, v.knocks(60, [0], [(2920, 14, -9), (8020, 4, 2), (5100, 8, -14), (5850, 14, -13), (7200, 1.5, -4)])),
               (0, v.voice(75, [(0, 2920), (75, 2905)], {1: [(0, -40), (3, -12), (35, -10), (55, -22), (75, -45)]})),
               (0, v.air(60, [(8020, 60, 0)], [(0, -40), (4, 1), (30, 3), (45, -10), (60, -40)])))
    if not glug: return soft(ring, .5)
    return soft(lay((0, ring), (52, v.voice(105, [(0, 1700), (8, 1250), (20, 760), (35, 640), (75, 610), (105, 470)], {1: [(0, -40), (4, -14), (12, -12), (25, -13), (60, -17), (105, -36)]})),
                    (50, v.air(80, [(1250, 280, 0), (1850, 350, -6)], [(0, -40), (5, -2), (16, -2), (35, -10), (80, -34)]))), .5)

def swoops(v, n=2):  # 6.86 and 6.94: soft falling swoops from 2.75 to 1.75 kHz, each flat first and then diving
    one = lambda: lay((0, v.voice(85, [(0, 2770), (28, 2700), (42, 2400), (58, 1950), (80, 1700)], {1: [(0, -30), (12, -8), (28, -2), (42, 0), (60, -8), (85, -36)]}, .004)),
                      (22, v.voice(55, [(0, 2720), (18, 2500), (40, 2000), (55, 1800)], {1: [(0, -30), (12, -6), (30, -8), (55, -36)]}, .006)))
    return soft(lay(*[(i * 78, one()) for i in range(n)]))

def dive(v, top=5800):  # 6.67: a whistle that drops from 5.8 to 3.9 kHz and then stays
    return soft(lay((0, v.voice(145, [(0, top), (18, top - 60), (28, top * .82), (40, top * .72), (55, 3950), (75, 3900), (145, 3890)], {1: [(0, -30), (8, -8), (20, -4), (32, -8), (48, -3), (62, 0), (80, -2), (95, -9), (110, -4), (122, -10), (145, -34)]})),
                    (0, v.air(70, [(5200, 500, 0), (3000, 700, -7)], [(0, -30), (8, -9), (30, -13), (70, -40)]))))

def chirps(v, n=4):  # 7.475 to 7.69: quick upward chirps from 2.6 to 3.4 kHz in pairs
    up = lambda d: v.voice(48, [(0, 2560), (12, 2900), (24, 3180), (38, 3330), (48, 3340)], {1: [(0, -36), (10, d - 6), (24, d), (36, d - 4), (48, -36)], 2: [(0, -50), (15, d - 18), (30, d - 11), (48, -46)]}, .003)
    return soft(lay(*[(t, up(d)) for t, d in list(zip((0, 38, 118, 150), (-7, 0, -4, 0)))[:n]]))

def buzz(v, ms=195):  # 7.05 to 7.24: a wheeze made of tiny upward chirps, 96 a second, around 4.2 kHz over a thin 1468 Hz tone
    at = np.arange(4, ms - 25, 1000 / 96); lv = [(0, -30), (12, -7), (45, 0), (ms - 35, -1), (ms - 15, -16), (ms, -40)]
    return soft(lay((0, gain(v.knocks(ms, at, [(3300, 9, 0), (1750, 8, -8)], lv, 1.4), -4)), (0, v.air(ms, [(4180, 280, 0), (2050, 200, -9), (3550, 300, -7)], [(p, d - 6) for p, d in lv])),
                    (15, v.voice(ms - 15, 1468, {1: [(0, -40), (20, -21), (ms - 40, -20), (ms - 15, -40)]}))))

def grumble(v, ms=430):  # 3.66 to 4.09 and 10.18: one voice holds a low hum, the other coughs over it, then joins 107 Hz above it: a growling beat
    s = lambda t: t * ms / 430
    return soft(lay((0, v.voice(ms, [(0, 570), (s(120), 565), (s(160), 605), (s(230), 612), (s(250), 580), (ms, 576)],
                                {1: [(0, -40), (s(20), -18), (s(60), -6), (s(120), 0), (s(200), -3), (s(280), -2), (s(400), -5), (ms, -34)]})),
                    (s(215), v.voice(ms - s(215), 683, {1: [(0, -40), (s(35), -5), (s(65), -2), (s(185), -4), (ms - s(215), -34)]})),
                    (s(105), v.rub(s(150), 612, 808, {(2, 0): -8, (1, 1): -14, (3, 0): -13, (2, 2): -11, (1, 3): -13, (3, 1): -6, (4, 1): -13, (3, 2): -14, (5, 1): -15}, [(0, -40), (s(20), -6), (s(35), -3), (s(90), -5), (s(120), -16), (s(150), -40)], .008)),
                    (s(105), v.air(s(165), [(2900, 700, -3), (5200, 420, -2), (7300, 800, 0)], [(0, -40), (s(20), 0), (s(35), 4), (s(90), 1), (s(120), -10), (s(165), -42)]))))

def wings(v, ms=1250, flap=21.7):  # 12.60 to 13.85: wing whirr: low-heavy noise that flutters about 22 times a second
    n = int(ms * SR / 1000); t = np.arange(n) / SR
    y = v.air(ms, [(260, 160, 0), (700, 350, -11), (1700, 900, -13), (3600, 1600, -14), (6500, 2500, -20)], [(0, -30), (90, -4), (300, 0), (ms * .7, -1), (ms - 60, -12), (ms, -40)])
    return soft(y * (1 + .3 * np.sin(2 * np.pi * flap * t) + .15 * np.sin(4 * np.pi * flap * t + 1)) / 1.3)

TUI_CALLS = {"strike": strike, "hums": hums, "fifth": lambda v: lay((0, tick(v)), (40, fifth(v))), "slump": slump, "melody": melody, "yelp": yelp,
             "bark": lambda v: lay((0, gain(bark(v), -1)), (166, bark(v))), "cough": lambda v: lay((0, cough(v)), (205, cough(v))), "rattle": rattle,
             "tok": lambda v: lay((0, tok(v)), (126, tok(v))), "swoops": swoops, "dive": dive, "chirps": chirps, "buzz": buzz, "grumble": grumble, "wings": wings}
WET = {"strike": -20, "hums": -22, "fifth": -18, "slump": -12, "melody": -18, "yelp": -16}  # the rest: -7; wings stay dry

def call(v, name):
    """One whole call as recorded, with the smear of the place it was recorded in."""
    y = TUI_CALLS[name](v); return y if name == "wings" else soft(room(v, y, WET.get(name, -7)))

def warm(v, y):
    """For takes: bend down everything above about 5 kHz (the recorded clicks ring at 8 kHz, which tires the ear)."""
    f = np.fft.rfftfreq(len(y), 1 / SR); return np.fft.irfft(np.fft.rfft(y) * lin(-20 / (1 + (5400 / np.maximum(f, 1)) ** 6)), len(y))

def T(build, level=None, press=0, seed=3, life=0, throat=None):
    """Wrap a builder(v) where v is the Tui at pitch k. A hint of room, then padding. press flattens the spikes of clicky
    takes (tanh drive), because at equal peaks a click is some 10 dB quieter to the ear than a bell; level: the take's own dBFS.
    life: see Tui. throat: how much of a twin's shift the clicks and air follow (default all of it, 0 = none)."""
    def at(k):
        v = Tui(k, seed, life, None if throat is None else k ** throat); out = build(v); y, lvl = out if isinstance(out, tuple) else (out, level)
        y = soft(warm(v, room(v, y, -16, 10)), 1)
        if press: y = np.tanh(press * y / np.abs(y).max())
        y = pad(y)
        return y if lvl is None else (y, lvl)
    return at

def bell(v, ms, f, top, h=3):
    """A short bell made like the melody notes: a fundamental plus the one overtone that leads it (top: its dB)."""
    return v.voice(ms, [(0, f * 1.015), (15, f)], {1: [(0, -40), (8, -3), (ms * .45, 0), (ms * .75, -7), (ms, -40)], h: [(0, -40), (6, top), (ms * .4, top + 1), (ms * .75, top - 9), (ms, -45)]})

def phrase(v):  # 4.49 to 5.37 as sung: click, bells 2715 and 1824 Hz, 1398 Hz, then the long 1027 Hz that slumps
    note = v.voice(120, 1396, {1: [(0, -40), (30, -20), (75, -4), (90, -2), (100, -8), (120, -40)], 2: [(0, -40), (15, -14), (60, -14), (120, -40)], 4: [(0, -40), (15, -14), (70, -10), (120, -40)]})
    return lay((0, gain(tick(v), -8)), (40, fifth(v)), (455, note), (565, slump(v)))

def creak(v): y = rattle(v); return np.tanh(2 * y / np.abs(y).max())  # clicks flattened, so the question is heard
def phrase_creak(v): return lay((0, phrase(v)), (960, creak(v)))
def strikes_creak(v): return lay((0, strike(v)), (190, strike(v)), (420, gain(hums(v), 1)), (900, creak(v)))

def like(y, ref):
    """Level that keeps material shared with a permission take at the same gain as there."""
    return y, TUI_DB["permission"] + min(0, db(np.abs(y).max() / np.abs(ref).max()))

TUI = {
  # starts: a struck bell, holding or climbing
  "tool-start": [("clink",        T(lambda v: strike(v, click=1), -9.5), ("_low",)),
                 ("click_bell",   T(lambda v: lay((0, gain(tick(v), -3)), (45, bell(v, 150, 1028, -5))), -9.9), NL),
                 ("yelp_ting",    T(lambda v: yelp(v)[:int(.19 * SR)])),
                 ("opening_bell", T(lambda v: v.voice(195, 858, {1: [(0, -40), (15, -5), (55, -4), (75, -9), (100, -4), (140, -3), (195, -40)], 3: [(0, -40), (20, -26), (62, -24), (88, -3), (125, -2), (150, -12), (195, -45)]}), -9.9)),
                 ("chirps_over_hum", T(lambda v: lay((0, gain(chirps(v), -2)), (0, gain(bell(v, 200, 857, -40), -5))), -8.5, press=1.5)),
                 ("swoop_up",     T(lambda v: lay((0, v.voice(150, [(0, 2150), (20, 2300), (55, 3700), (70, 4050), (150, 4150)], {1: [(0, -36), (15, -10), (40, -6), (62, 0), (85, -1), (110, -9), (150, -40)]}, .003)),
                                                  (40, gain(bell(v, 130, 1384, -40), -4)))))],
  # ends: a dry click, a knock in the throat, a fall
  "tool-end":   [("tok_glug",     T(lambda v: tok(v), -8.5, press=2.5)),
                 ("fifth_down",   T(lambda v: fifth(v, 200), -9.9)),
                 ("two_swoops",   T(swoops, -9, press=1.3)),
                 ("slump",        T(lambda v: slump(v, 60), -9.9), NL),
                 ("little_creak", T(lambda v: lay((0, rattle(v, 5)), (10, gain(v.voice(140, [(0, 900), (140, 640)], {1: [(0, -40), (15, -6), (90, -8), (140, -40)]}), -6))), -8.5, press=3), ("",)),
                 ("throat_clear", T(lambda v: cough(v, 3), -8.5, press=3), ("",)),
                 ("low_dive",     T(lambda v: lay((0, v.voice(150, [(0, 3900), (18, 3850), (40, 2850), (55, 2680), (150, 2640)], {1: [(0, -30), (8, -8), (20, -3), (32, -5), (48, -1), (62, 0), (90, -6), (150, -38)]})),
                                                  (60, gain(bell(v, 110, 880, -40), -5))), -9.9), NL),
                 ("knock_knock",  T(lambda v: lay((0, tok(v, False)), (85, gain(v.knocks(60, [0], [(2190, 13, -8), (660, 16, -4), (6000, 3, -8)]), 0))), -8.5, press=3))],
  # fails: the two voices grate on each other
  "tool-fail":  [("bark",         T(lambda v: bark(v, 230), press=1.5), ("",)),
                 ("double_cough", T(lambda v: lay((0, cough(v)), (190, gain(cough(v, 5), -1))), press=3), ("", "_high")),
                 ("grumble",      T(lambda v: grumble(v, 370), press=1.5)),
                 ("wheeze_slump", T(lambda v: lay((0, buzz(v, 170)), (165, slump(v, 40)))), NL)],
  # permission: a whole sung phrase that ends in a creak, like a question
  "permission": [("phrase_creak",  T(phrase_creak), NL),
                 ("strikes_creak", T(strikes_creak), NL)],
  # compact: busy, quiet: wings and muttering
  "compact":    [("mutter",       T(lambda v: lay((0, gain(dive(v, 5000), -8)), (190, swoops(v)), (380, gain(buzz(v), -3)), (640, gain(tick(v), -8)), (800, gain(chirps(v), -2)), (1040, gain(hums(v), -4)))), NL)],
  # stop: permission's phrase, but it comes to rest on a low bell instead of the creak
  "stop":       [("phrase_rest",  T(lambda v: like(lay((0, phrase(v)), (900, gain(strike(v, 330), -2))), phrase_creak(v))), ("",)),
                 ("climb_rest",   T(lambda v: like(lay((0, melody(v, 0)), (520, strike(v)), (720, gain(strike(v, 330), -3))), strikes_creak(v))), NL)],
}
TUI_DB = {"tool-start": -9.0, "tool-end": -9.5, "tool-fail": -8.0, "permission": -4.5, "compact": -8.0, "stop": -5.5}
TUI_DEFAULT = (T(lambda v: strike(v, 110)), -11.0)  # one soft clink

# --- Tūī, second pass: drafts waiting for the owner's ear, not part of the pack. Bells come with two amounts of life ---
def ring(v, ms, f, top, h=3):
    """bell with the faint upper partials the recorded notes have; without them a bell is an organ pipe."""
    up = lambda d: [(0, -50), (7, d), (ms * .4, d - 4), (ms, -55)]
    return lay((0, v.voice(ms, [(0, f * 1.02), (12, f)], {1: [(0, -40), (9, -6), (ms * .35, 0), (ms * .5, -5), (ms * .65, -1), (ms * .8, -9), (ms, -42)],
        h: [(0, -40), (5, top + 2), (ms * .3, top + 1), (ms * .55, top - 8), (ms, -45)], h + 1: up(top - 14), h + 2: up(top - 10), h + 3: up(top - 18)})))

def fifth_up(v):  # the two voices overlap as in the recording, only in the other order
    return lay((0, v.voice(115, [(0, 1870), (15, 1840), (35, 1824)], {.5: [(0, -40), (12, -16), (40, -24), (115, -45)], 1: [(0, -45), (8, -10), (22, -2), (50, 0), (70, -8), (115, -40)], 2: [(0, -60), (15, -22), (60, -34), (115, -60)]})),
               (58, v.voice(135, [(0, 2790), (12, 2740), (35, 2710)], {1: [(0, -50), (8, -8), (18, -1), (45, -2), (58, -9), (70, -4), (95, -16), (135, -45)], 2: [(0, -60), (12, -22), (70, -32), (135, -60)]})))

def climb(v):  # 5.59: the measured overtones lead each note, spacing a little uneven
    return lay((0, v.voice(75, [(0, 895), (15, 879)], {1: [(0, -40), (9, -9), (40, -5), (75, -38)], 3: [(0, -40), (6, -7), (35, -5), (75, -38)], 4: [(0, -50), (25, -20), (75, -50)], 5: [(0, -40), (6, -8), (30, -3), (75, -38)]})),
               (56, v.voice(68, [(0, 1230), (12, 1214)], {1: [(0, -40), (9, -10), (68, -38)], 3: [(0, -40), (7, -5), (30, -2), (68, -38)], 5: [(0, -60), (20, -24), (68, -50)]})),
               (105, v.voice(98, [(0, 1625), (15, 1604)], {1: [(0, -40), (9, -7), (35, 0), (60, -5), (98, -38)], 2: [(0, -40), (8, -14), (40, -6), (65, -7), (98, -38)], 3: [(0, -50), (10, -24), (98, -50)]})))

def flurry(v, beats, rate=21.7):
    """Single wing strokes instead of a steady whirr: uneven in time and strength, brightest in the middle of a burst."""
    parts = []
    for i in range(beats):
        g = -14 * abs(i - beats * .4) / beats - v.r.uniform(0, 5); d = v.r.uniform(26, 38)
        parts.append((i * 1000 / rate + v.r.uniform(0, 9), v.air(d + 18, [(480, 260, 0), (1250, 500, -5), (2600, 900, -13)], [(0, -34), (d * .45, g), (d, g - 12), (d + 18, -44)])))
    return lay(*parts)

BELLS = {  # name: (cue, builder, level)
  "clink": ("tool-start", lambda v: strike(v, click=1), -9.5), "fifth_up": ("tool-start", fifth_up, -9.9), "climb": ("tool-start", climb, -9.5),
  "phrase_rest": ("stop", lambda v: like(lay((0, phrase(v)), (900, gain(strike(v, 330), -2))), phrase_creak(v)), None),
  # breathy versions of bells that are already in the pack
  "click_bell": ("tool-start", lambda v: lay((0, gain(tick(v), -3)), (45, ring(v, 150, 1028, -5))), -9.9), "yelp_ting": ("tool-start", lambda v: yelp(v)[:int(.19 * SR)], -9),
  "opening_bell": ("tool-start", lambda v: v.voice(195, 858, {1: [(0, -40), (15, -5), (55, -4), (75, -9), (100, -4), (140, -3), (195, -40)], 2: [(0, -50), (60, -30), (195, -50)], 3: [(0, -40), (20, -26), (62, -24), (88, -3), (125, -2), (150, -12), (195, -45)], 5: [(0, -50), (88, -24), (195, -50)]}), -9.9),
  "fifth_down": ("tool-end", lambda v: fifth(v, 200), -9.9), "phrase_creak": ("permission", phrase_creak, None), "strikes_creak": ("permission", strikes_creak, None),
  "climb_rest": ("stop", lambda v: like(lay((0, melody(v, 0)), (520, strike(v)), (720, gain(strike(v, 330), -3))), strikes_creak(v)), None)}
TUI2 = {cue: [(f"{n}_{word}", T(b, lvl and -8.3, press=1.3 if lvl else 1.8, life=life), NL) for n, (c, b, lvl) in BELLS.items() if c == cue for word, life in (("light", 1), ("clear", 2))]
        for cue in ("tool-start", "tool-end", "permission", "stop")}
# Low twins of throat sounds failed because the whole throat sank with the voice. Here the resonances stay (almost) where they are.
TUI2["tool-end"] += [("little_creak_new", T(lambda v: lay((0, rattle(v, 4, 31)), (10, gain(v.voice(140, [(0, 900), (140, 640)], {1: [(0, -40), (15, -6), (90, -8), (140, -40)]}), -6))), -8.5, press=3, life=1, throat=.2), ("_low",)),
                     ("throat_clear_new", T(lambda v: lay((0, cough(v, 3)), (4, gain(v.voice(85, [(0, 760), (85, 520)], {1: [(0, -40), (12, -8), (50, -10), (85, -40)], 2: [(0, -40), (12, -16), (85, -45)]}), -5))), -8.5, press=2.5, life=1, throat=.2), ("_low",))]
TUI2["tool-fail"] = [("bark_new", T(lambda v: bark(v, 230), press=1.5, life=1, throat=.2), ("_low",)),
                     ("double_cough_new", T(lambda v: lay((0, cough(v)), (190, gain(cough(v, 5), -1)), (195, gain(v.voice(150, [(0, 780), (150, 430)], {1: [(0, -40), (15, -9), (100, -11), (150, -40)], 2: [(0, -45), (15, -17), (150, -50)]}), -5))), press=2.5, life=1, throat=.2), ("_low",))]
TUI2["compact"] = [("wings_mutter_new", T(lambda v: lay((0, gain(flurry(v, 7), 2)), (270, swoops(v)), (470, gain(buzz(v, 150), -4)), (640, gain(flurry(v, 5), 0)), (860, gain(chirps(v), -3)), (1080, gain(hums(v), -4))), press=1.3, life=1), NL)]

def fit(build, k):
    """Build at pitch k; if a twin's fundamental leaves [F_MIN, F_MAX], rebuild pulled back to the edge.
    Base takes (k == 1) are the approved sounds and stay as written."""
    SEEN.clear(); y = build(k)
    if k == 1 or not SEEN: return y  # SEEN is empty for pure noise and clicks: no fundamental to keep in range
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

PACKS = {"birdie": lambda out: render(RECIPE, out, BIRDIE_DB, BIRDIE_DEFAULT), "robot": lambda out: render(ROBOT, out, ROBOT_DB, ROBOT_DEFAULT),
         "tui": lambda out: render(TUI, out, TUI_DB, TUI_DEFAULT),
         "tui-pass2": lambda out: render(TUI2, out, TUI_DB)}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in PACKS:
        sys.exit(f"usage: render <{'|'.join(PACKS)}> [outdir]")
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(tempfile.mkdtemp(prefix=f"hooktune-{sys.argv[1]}-"))
    PACKS[sys.argv[1]](out)
    print(out)
