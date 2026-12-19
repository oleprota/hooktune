#!/usr/bin/env python3
"""Birdsong pack: synthesizes every sound and writes the finished pack.

    python3 birdsong_recipe.py [output_dir]      # default: ./birdsong

Needs: numpy, scipy, ffmpeg (for the MP3 encode).
Layout follows VoiceMode's soundfont structure: {Event}/NN_name.mp3 are random
takes, {Event}/default.mp3 is a single sound, fallback.mp3 is the global fallback.
"""
import os, subprocess, sys, tempfile
import numpy as np
import scipy.io.wavfile as wavfile

SR = 44100
rng = np.random.default_rng(7)          # only PreCompact uses it (fixed seed = same result every run)
LOWER = 2 ** (-5 / 12)                  # 5 semitones down


# --- building blocks ---------------------------------------------------------
def chirp(dur, f0, f1, shape="lin", vib=0, vibr=0, amp=1.0, h2=0.15):
    """One bird note: a sine sweeping f0 -> f1 Hz (lin / exp / arch), optional
    vibrato (vib Hz depth at vibr Hz), a faint octave harmonic (h2) and a soft
    attack/decay envelope."""
    n = int(SR * dur)
    t = np.linspace(0, 1, n, endpoint=False)
    if shape == "lin":
        f = f0 + (f1 - f0) * t
    elif shape == "exp":
        f = f0 * (f1 / f0) ** t
    elif shape == "arch":
        f = f0 + (f1 - f0) * np.sin(np.pi * t)
    if vib:
        f = f + vib * np.sin(2 * np.pi * vibr * t * dur)
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.minimum(1, t / 0.08) * np.exp(-2.2 * t) * np.minimum(1, (1 - t) / 0.15)
    return amp * env * (np.sin(ph) + h2 * np.sin(2 * ph))


def gap(d):
    return np.zeros(int(SR * d))


def mix(*parts):
    return np.concatenate(parts)


def render(x, path, peak):
    """Pad (10 ms before, 50 ms after), normalize to `peak`, encode 128 kbps mono MP3."""
    x = np.concatenate([gap(0.01), x, gap(0.05)])
    x = x / np.max(np.abs(x)) * peak
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        wav = os.path.join(d, "t.wav")
        wavfile.write(wav, SR, (x * 32767).astype(np.int16))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav,
                        "-ac", "1", "-b:a", "128k", path], check=True)


# --- tool sounds (normal pitch, then the same recipes 5 semitones lower) -----
def tool_takes(m):
    c = lambda d, f0, f1, *a, **k: chirp(d, f0 * m, f1 * m, *a, **k)
    pre = [
        ("tweet",         c(0.13, 2800, 4600, "exp", h2=0.1)),
        ("wide_sweep",    c(0.14, 2200, 5200, "exp", h2=0.1)),
        ("two_chirps",    mix(c(0.06, 3000, 4400, "exp", amp=0.8), gap(0.035), c(0.07, 3500, 5100, "exp"))),
        ("fluttery_tswee", c(0.16, 3000, 4900, "exp", vib=260 * m, vibr=38, h2=0.12)),
    ]
    post = [
        ("chip_chip",     mix(c(0.07, 4200, 3300), gap(0.06), c(0.07, 3900, 3000))),
        ("falling_pew",   c(0.13, 5200, 2700, "exp", h2=0.1)),
        ("stepping_chips", mix(c(0.045, 4700, 4100), gap(0.04), c(0.045, 4200, 3600, amp=0.85),
                               gap(0.04), c(0.05, 3700, 3100, amp=0.7))),
        ("pew_it",        mix(c(0.07, 4500, 3000, "exp"), gap(0.025),
                              c(0.08, 3100, 4300, "exp", vib=120 * m, vibr=30, amp=0.9))),
    ]
    return pre, post


def main(out):
    # PreToolUse / PostToolUse: takes 01-04 normal, 05-08 lower
    for event, idx, peak in (("PreToolUse", 0, 0.35), ("PostToolUse", 1, 0.32)):
        n = 0
        for m, suffix in ((1, ""), (LOWER, "_low")):
            for name, x in tool_takes(m)[idx]:
                n += 1
                render(x, f"{out}/{event}/{n:02d}_{name}{suffix}.mp3", peak)

    # Permission: chickadee-like "fee-bee" whistle + short trill (loudest of the pack)
    trill = mix(*[mix(chirp(0.035, 5000, 3800, amp=0.7), gap(0.015)) for _ in range(8)])
    sweeps = mix(chirp(0.35, 3900, 3850, vib=30, vibr=6, h2=0.05), gap(0.08),
                 chirp(0.4, 3300, 3200, vib=30, vibr=6, h2=0.05), gap(0.12))
    render(mix(sweeps, trill), f"{out}/PermissionRequest/default.mp3", 0.6)

    # Compacting: a short warbling song ending in a trill
    notes = []
    base = [3200, 3800, 3500, 4200, 3900, 4600, 4100, 3600]
    for i, b in enumerate(base):
        notes += [chirp(0.11 + 0.03 * (i % 3), b, b * rng.uniform(1.15, 1.35), "arch",
                        vib=80, vibr=18, amp=rng.uniform(0.6, 1)), gap(0.05)]
    notes += [trill * 0.7]
    render(mix(*notes), f"{out}/PreCompact/default.mp3", 0.45)

    # Stop: same two sweeps as Permission, same gain, so the sweeps are equally loud.
    # (Permission's peak is the trill-inclusive mix; scale the Stop mix by the same factor.)
    perm = np.concatenate([gap(0.01), mix(sweeps, trill), gap(0.05)])
    k = 0.6 / np.max(np.abs(perm))
    note = lambda d, f: chirp(d, f, f - 100, "lin", 0, 0, 0.9, 0.08)
    stop1 = mix(sweeps, note(0.1, 3600), gap(0.05), note(0.14, 3600))
    render_raw = lambda x, path: render(x, path, np.max(np.abs(np.concatenate([gap(0.01), x, gap(0.05)]))) * k)
    render_raw(stop1, f"{out}/Stop/01_sweeps_two_notes.mp3")
    # Great-tit "ti-to ti-to ti-to"
    unit = mix(chirp(0.09, 5200, 4800), gap(0.05), chirp(0.12, 3500, 3300), gap(0.11))
    render(mix(unit, unit, unit), f"{out}/Stop/02_ti_to_ti_to.mp3", 0.6)

    # Global fallback: one soft chip
    render(chirp(0.06, 4000, 3400), f"{out}/fallback.mp3", 0.3)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "birdsong")
