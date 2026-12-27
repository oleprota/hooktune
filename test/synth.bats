# Dev-only synth (Python + NumPy). Skipped where NumPy is missing; set PY to a python that has it.
load helper

setup() {
  PY="${PY:-python3}"
  "$PY" -c 'import numpy' 2>/dev/null || skip "NumPy not available (set PY=/path/to/python)"
}

@test "render birdie writes WAVs that meet the audio guidelines" {
  run "$ROOT/synth/render" birdie "$BATS_TEST_TMPDIR/out"
  [ "$status" -eq 0 ]
  run "$PY" -I "$ROOT/synth/check" "$BATS_TEST_TMPDIR/out"
  [ "$status" -eq 0 ]
}

@test "render rejects an unknown pack" {
  run "$ROOT/synth/render" nope "$BATS_TEST_TMPDIR/out"
  [ "$status" -ne 0 ]
}

@test "check fails on a clipped, non-faded take" {
  d="$BATS_TEST_TMPDIR/bad/tool-start"; mkdir -p "$d"
  "$PY" -c 'import wave,sys;w=wave.open(sys.argv[1],"wb");w.setnchannels(1);w.setsampwidth(2);w.setframerate(44100);w.writeframes(b"\xff\x7f"*4000);w.close()' "$d/01.wav"
  run "$PY" -I "$ROOT/synth/check" "$BATS_TEST_TMPDIR/bad"
  [ "$status" -ne 0 ]
}

@test "shipped packs/birdie meets the audio guidelines" {
  [ -d "$ROOT/packs/birdie" ] || skip "packs/birdie not committed yet"
  run "$PY" -I "$ROOT/synth/check" "$ROOT/packs/birdie"
  [ "$status" -eq 0 ]
}

@test "render robot writes WAVs that meet the audio guidelines" {
  run "$ROOT/synth/render" robot "$BATS_TEST_TMPDIR/out"
  [ "$status" -eq 0 ]
  run "$PY" -I "$ROOT/synth/check" "$BATS_TEST_TMPDIR/out"
  [ "$status" -eq 0 ]
}

@test "render tui writes WAVs that meet the audio guidelines, the same bytes every time" {
  run "$ROOT/synth/render" tui "$BATS_TEST_TMPDIR/out"
  [ "$status" -eq 0 ]
  run "$PY" -I "$ROOT/synth/check" "$BATS_TEST_TMPDIR/out"
  [ "$status" -eq 0 ]
  "$ROOT/synth/render" tui "$BATS_TEST_TMPDIR/again" >/dev/null
  diff -r "$BATS_TEST_TMPDIR/out" "$BATS_TEST_TMPDIR/again"
}

@test "shipped packs/robot meets the audio guidelines" {
  [ -d "$ROOT/packs/robot" ] || skip "packs/robot not committed yet"
  run "$PY" -I "$ROOT/synth/check" "$ROOT/packs/robot"
  [ "$status" -eq 0 ]
}

@test "shipped packs/tui meets the audio guidelines" {
  run "$PY" -I "$ROOT/synth/check" "$ROOT/packs/tui"
  [ "$status" -eq 0 ]
}

@test "twins sit right after their original" {
  "$ROOT/synth/render" birdie "$BATS_TEST_TMPDIR/out" >/dev/null
  run ls "$BATS_TEST_TMPDIR/out/tool-fail"
  [ "${lines[0]}" = 01_drooping_tsee.wav ]
  [ "${lines[1]}" = 02_drooping_tsee_low.wav ]
  [ "${lines[2]}" = 03_drooping_tsee_high.wav ]
  [ "${lines[3]}" = 04_sad_pew.wav ]
}

@test "every rendered twin stays inside the frequency range" {
  run "$PY" -I -c '
import sys; sys.path.insert(0, sys.argv[1]); import render as r
for recipe in (r.RECIPE, r.ROBOT, r.TUI, r.TUI2):
    for takes in recipe.values():
        for _, b, *keep in takes:
            for k in (r.PITCH[v] for v in (keep[0] if keep else r.ALL) if v):  # twins; base takes stay as approved
                r.fit(b, k); f = [r.F_MIN] + [x for c in r.SEEN for x in (c.min(), c.max())]  # F_MIN: noise-only takes report no fundamental
                assert r.F_MIN - 1 <= min(f) and max(f) <= r.F_MAX + 1, (min(f), max(f))
' "$ROOT/synth"
  [ "$status" -eq 0 ]
}
