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

@test "shipped packs/robot meets the audio guidelines" {
  [ -d "$ROOT/packs/robot" ] || skip "packs/robot not committed yet"
  run "$PY" -I "$ROOT/synth/check" "$ROOT/packs/robot"
  [ "$status" -eq 0 ]
}

@test "check fails when a take has no _high twin" {
  "$ROOT/synth/render" birdie "$BATS_TEST_TMPDIR/out" >/dev/null
  rm "$BATS_TEST_TMPDIR/out/stop/"*_high.wav
  run "$PY" -I "$ROOT/synth/check" "$BATS_TEST_TMPDIR/out"
  [ "$status" -ne 0 ]
  [[ "$output" == *"_high twin"* ]]
}

@test "every rendered take stays inside the frequency range" {
  run "$PY" -I -c '
import sys; sys.path.insert(0, sys.argv[1]); import render as r
for recipe in (r.RECIPE, r.ROBOT):
    for takes in recipe.values():
        for _, b in takes:
            for _, k in r.VARIANTS:
                r.fit(b, k); f = [x for c in r.SEEN for x in (c.min(), c.max())]
                assert r.F_MIN - 1 <= min(f) and max(f) <= r.F_MAX + 1, (min(f), max(f))
' "$ROOT/synth"
  [ "$status" -eq 0 ]
}
