"""Pack recipes. `synth/render <pack> [outdir]` writes WAVs (default: a new scratch folder)."""
import sys, tempfile, wave
from pathlib import Path
import numpy as np

SR = 44100
LOW = 2 ** (-5 / 12)  # five semitones down

def note(dur, f0, f1=None, vib=(0, 0), harm=(1, .3, .1), amp=1.0):
    """One chirp: frequency glides f0->f1 (Hz), with vibrato (rate Hz, depth Hz) and overtones."""
    n = int(dur * SR); t = np.arange(n) / SR
    f = np.linspace(f0, f1 if f1 else f0, n) + vib[1] * np.sin(2 * np.pi * vib[0] * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = sum(a * np.sin((i + 1) * ph) for i, a in enumerate(harm))
    return amp * y * np.sin(np.pi * np.arange(n) / n) ** 0.5  # soft bell envelope per note

def gap(d): return np.zeros(int(d * SR))
def seq(*p): return np.concatenate(p)

# recipes: name -> list of (description, builder(k)) where k scales every frequency
RECIPE = {
  "tool-start": [("chirp", lambda k: note(.12, 2200*k, 3200*k)),
                 ("tweet", lambda k: seq(note(.07, 2600*k, 3000*k), gap(.03), note(.09, 3000*k, 3500*k))),
                 ("peep",  lambda k: note(.15, 3300*k, 2900*k, (30, 80*k)))],
  "tool-end":   [("chip",  lambda k: seq(note(.06, 3200*k, 2600*k), gap(.03), note(.06, 3200*k, 2600*k))),
                 ("down",  lambda k: note(.14, 3400*k, 2200*k)),
                 ("tick",  lambda k: seq(note(.05, 2800*k), gap(.03), note(.08, 2400*k, 2000*k)))],
  "tool-fail":  [("sad",   lambda k: seq(note(.25, 2400*k, 1500*k, (18, 120*k)), gap(.05), note(.35, 1700*k, 900*k, (14, 100*k)))),
                 ("croak", lambda k: note(.5, 1400*k, 700*k, (40, 150*k), harm=(1, .6, .4)))],
  "permission": [("trill", lambda k: note(.9, 3000*k, 3200*k, (22, 600*k))),
                 ("trill_up", lambda k: seq(note(.35, 2600*k, 3400*k, (24, 500*k)), gap(.05), note(.45, 3400*k, 3000*k, (24, 500*k))))],
  "compact":    [("warble", lambda k: note(1.3, 2400*k, 2000*k, (7, 450*k))),
                 ("warble_wide", lambda k: note(1.5, 2000*k, 2600*k, (5, 700*k)))],
  "stop":       [("song", lambda k: seq(note(.15, 2400*k, 3000*k), gap(.04), note(.12, 3000*k, 3500*k), gap(.04), note(.4, 3500*k, 2400*k, (9, 250*k)))),
                 ("cheer", lambda k: seq(note(.2, 2800*k, 3600*k), gap(.05), note(.5, 3600*k, 2600*k, (12, 300*k))))],
}
PEAK_DB = {"permission": -5.0}  # louder; everything else -9 dBFS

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

def render(recipe, out):
    for cue, takes in recipe.items():
        for i, (name, build) in enumerate(takes):
            for j, (suffix, k) in enumerate([("", 1), ("_low", LOW)]):
                n = j * len(takes) + i + 1  # 01..0n normal, then the low twins
                write(out / cue / f"{n:02d}_{name}{suffix}.wav", finish(build(k), PEAK_DB.get(cue, -9.0)))

PACKS = {"birdie": lambda out: render(RECIPE, out), "robot": lambda out: render(ROBOT, out)}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in PACKS:
        sys.exit(f"usage: render <{'|'.join(PACKS)}> [outdir]")
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(tempfile.mkdtemp(prefix=f"hooktune-{sys.argv[1]}-"))
    PACKS[sys.argv[1]](out)
    print(out)
