load helper
setup() { setup_env; fake_player afplay; }

@test "list shows user and built-in packs, marks active, notes hiding" {
  touch_files "$SHARE/packs/birdie" x; touch_files "$SHARE/packs/robot" x
  touch_files "$USERPACKS/birdie" x; touch_files "$USERPACKS/mine" x
  run ht list
  [ "$status" -eq 0 ]
  [[ "$output" == *"* birdie (yours, hides built-in)"* ]]
  [[ "$output" == *"  mine (yours)"* ]]
  [[ "$output" == *"  robot (built-in)"* ]]
  [ "$(grep -c birdie <<<"$output")" -eq 1 ]
}

@test "list shows pack.json name and description when present" {
  touch_files "$SHARE/packs/robot" x
  echo '{"name": "Robot", "description": "Square bleeps"}' > "$SHARE/packs/robot/pack.json"
  run ht list
  [[ "$output" == *"robot (built-in) - Robot: Square bleeps"* ]]
}

@test "preview plays every cue in order, printing names, defaulting to active pack" {
  touch_files "$USERPACKS/birdie/stop" 01.wav
  touch_files "$USERPACKS/birdie/prompt" 01.wav
  run ht preview
  [ "$status" -eq 0 ]
  [ "$output" = "prompt"$'\n'"  01.wav"$'\n'"stop"$'\n'"  01.wav" ]
  sleep 0.5; [ "$(wc -l < "$PLAYLOG")" -eq 2 ]
}

@test "preview accepts a pack name or a scratch folder" {
  touch_files "$SHARE/packs/robot/stop" 01.wav
  run ht preview robot; [ "$output" = "stop"$'\n'"  01.wav" ]
  touch_files "$BATS_TEST_TMPDIR/scratch/prompt" 01.wav
  run ht preview "$BATS_TEST_TMPDIR/scratch"; [ "$output" = "prompt"$'\n'"  01.wav" ]
}

@test "preview waits for each sound" {
  touch_files "$USERPACKS/birdie/stop" 01.wav
  touch_files "$USERPACKS/birdie/prompt" 01.wav
  printf '#!/usr/bin/env bash\n/bin/sleep 0.5\n' > "$BATS_TEST_TMPDIR/bin/afplay"
  SECONDS=0; ht preview >/dev/null; [ "$SECONDS" -ge 1 ]
}

@test "preview does not wait on stdin" {
  touch_files "$USERPACKS/birdie/stop" 01.wav
  SECONDS=0; ht preview < <(sleep 4) >/dev/null; [ "$SECONDS" -lt 3 ]
}

@test "preview says when the pack is not found" {
  run ht preview nope
  [ "$status" -eq 0 ]; [[ "$output" == *"no such pack: nope"* ]]
}

@test "preview plays every take of a cue in order, under the cue name" {
  touch_files "$USERPACKS/birdie/stop" 01_a.wav 02_b.wav default.wav notes.txt
  touch_files "$USERPACKS/birdie" default.wav
  run ht preview
  [ "$output" = "(pack)"$'\n'"  default.wav"$'\n'"stop"$'\n'"  01_a.wav"$'\n'"  02_b.wav" ]
  sleep 0.5; [ "$(wc -l < "$PLAYLOG")" -eq 3 ]
}

@test "preview skips cues whose folder holds a MUTE file" {
  touch_files "$USERPACKS/birdie/stop" 01_a.wav
  touch_files "$USERPACKS/birdie/prompt" 01_b.wav MUTE
  run ht preview
  [ "$output" = "stop"$'\n'"  01_a.wav" ]
  sleep 0.5; [ "$(wc -l < "$PLAYLOG")" -eq 1 ]
}
