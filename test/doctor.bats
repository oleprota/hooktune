load helper
setup() {
  unset CODEX_HOME
  setup_env
  ln -s "$(command -v jq)" "$BATS_TEST_TMPDIR/bin/jq"
  CFG="$HOME/.config/hooktune/config"
  mkdir -p "${CFG%/*}" "$HOME/.claude"
  fake_player paplay
  touch_files "$SHARE/packs/birdie/stop" default.wav
}

@test "doctor plays a test sound and exits 0" {
  run ht doctor
  [ "$status" -eq 0 ]
  wait_played
  [[ "$output" == *"test sound"* ]]
}

@test "doctor says how to change a saved player that is gone" {
  printf 'player=afplay\n' > "$CFG"
  run ht doctor
  [[ "$output" == *"afplay"*"not found"* ]]
  [[ "$output" == *"hooktune config player paplay"* ]]
}

@test "doctor says when no player is installed" {
  rm "$BATS_TEST_TMPDIR/bin/paplay"
  run ht doctor
  [[ "$output" == *"no player"* ]]
}

@test "doctor reports hooks missing, then present after install" {
  run ht doctor
  [[ "$output" == *"claude: hooks missing"* ]]
  PATH="$BATS_TEST_TMPDIR/bin:/usr/bin:/bin" "$HT" install >/dev/null
  run ht doctor
  [[ "$output" == *"claude: hooks present"* ]]
}

@test "doctor leaves settings files untouched" {
  run ht doctor
  [ ! -e "$HOME/.claude/settings.json" ]
}

@test "doctor flags pack files the player can't play and suggests another player" {
  fake_player aplay
  rm "$BATS_TEST_TMPDIR/bin/paplay"
  printf 'player=aplay\n' > "$CFG"
  touch_files "$SHARE/packs/birdie/stop" 01.aiff 02.ogg
  fake_player ffplay
  run ht doctor
  [[ "$output" == *"stop/01.aiff"*"ffplay"* ]]
  [[ "$output" == *"stop/02.ogg"*"convert"* ]]
  [[ "$output" != *"default.wav"* ]]
}

@test "doctor notes aplay can't set volume" {
  fake_player aplay
  rm "$BATS_TEST_TMPDIR/bin/paplay"
  run ht doctor
  [[ "$output" == *"aplay"*"volume"* ]]
}

@test "doctor reports invalid config values" {
  printf 'volume=loud\nmin_gap_ms=5\nvolume=2\n' > "$CFG"
  run ht doctor
  [[ "$output" == *"volume=2"* ]]
  [[ "$output" != *"min_gap_ms=5"* ]]
}

@test "doctor reminds of Codex /hooks trust when Codex is present" {
  run ht doctor
  [[ "$output" != *"/hooks"* ]]
  mkdir -p "$HOME/.codex"
  run ht doctor
  [[ "$output" == *"codex: hooks missing"* ]]
  [[ "$output" == *"/hooks"* ]]
}

@test "doctor reports a missing active pack" {
  printf 'pack=nope\n' > "$CFG"
  run ht doctor
  [[ "$output" == *"pack"*"nope"*"not found"* ]]
}

@test "doctor reports invalid HOOKTUNE_* env values" {
  HOOKTUNE_VOLUME=loud run ht doctor
  [[ "$output" == *"volume=loud"* ]]
}

@test "doctor notes an active mute" {
  echo $(( $(date +%s) + 3600 )) > "${CFG%/*}/muted"
  run ht doctor
  [[ "$output" == *"muted"* ]]
}
