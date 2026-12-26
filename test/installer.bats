load helper
setup() {
  unset CODEX_HOME
  setup_env
  mkdir -p "$HOME/.claude" "$HOME/.codex"
  # a local "checkout" with a fixture pack; install.sh never touches the network when HOOKTUNE_SRC is set
  SRC="$BATS_TEST_TMPDIR/src"
  mkdir -p "$SRC"
  cp "$ROOT/install.sh" "$ROOT/hooktune" "$ROOT/events.map" "$ROOT/tools.map" "$ROOT/hooks.sh" "$ROOT/doctor.sh" "$SRC/"
  touch_files "$SRC/packs/birdie/tool-start" 01_a.wav 02_b.wav
  touch_files "$SRC/packs/birdie/tool-end" 01_chip_chip.wav
  touch_files "$SRC/packs/birdie/compact" 01_warble.wav
  fake_player afplay
  D="$HOME/.hooktune/app"
}

# PATH = fake players + symlinks to the tools the installer needs (so a real afplay can't leak in)
inst() {
  local c t="$BATS_TEST_TMPDIR/tools"
  if [ ! -d "$t" ]; then
    mkdir -p "$t"
    for c in sh cp rm mkdir ln cat find sort comm sed dirname rmdir chmod mv mktemp tr head jq readlink; do ln -s "$(command -v $c)" "$t/$c"; done
  fi
  HOOKTUNE_SRC="$SRC" PATH="$BATS_TEST_TMPDIR/bin:$t" sh "$ROOT/install.sh"
}

@test "fresh install: script, data files, packs, link, config, hooks, chirp" {
  run inst
  [ "$status" -eq 0 ]
  for f in hooktune events.map tools.map hooks.sh doctor.sh packs/birdie/tool-start/01_a.wav shipped; do [ -e "$D/$f" ]; done
  [ -x "$D/hooktune" ]
  [ "$(readlink "$HOME/.local/bin/hooktune")" = "$D/hooktune" ]
  grep -qx 'pack=birdie' "$HOME/.hooktune/config"
  grep -qx 'player=afplay' "$HOME/.hooktune/config"
  jq -e '.hooks.Stop' "$HOME/.claude/settings.json"
  [ "$(wc -l < "$PLAYLOG")" -eq 1 ]
  [[ "$(cat "$PLAYLOG")" == *"tool-end/01_chip_chip.wav"* ]]
  [[ "$output" == *"hooktune uninstall"* ]]
  # Codex trust step is last
  [[ "${lines[${#lines[@]}-1]}" == *"unless"* || "${lines[${#lines[@]}-1]}" == *"skips them"* ]]
}

@test "the installed copy can run hooktune doctor" {
  inst
  run "$HOME/.local/bin/hooktune" doctor
  [[ "$output" != *"No such file"* ]]
  [[ "$output" == *"player"* ]]
}

@test "player detection saves the first installed one" {
  rm "$BATS_TEST_TMPDIR/bin/afplay"; fake_player aplay
  run inst
  grep -qx 'player=aplay' "$HOME/.hooktune/config"
}

@test "re-run never rewrites an existing config" {
  inst
  printf 'pack=robot\nvolume=0.5\n' > "$HOME/.hooktune/config"
  run inst
  [ "$status" -eq 0 ]
  [ "$(cat "$HOME/.hooktune/config")" = "$(printf 'pack=robot\nvolume=0.5')" ]
  [ "$(jq '[.hooks[][].hooks[].command | select(startswith("hooktune play"))] | length' "$HOME/.claude/settings.json")" -eq 11 ]
}

@test "update prunes dropped shipped files only; MUTE and user packs survive" {
  inst
  touch "$D/packs/birdie/tool-start/MUTE" "$D/packs/birdie/tool-start/mine.wav"
  mkdir -p "$HOME/.hooktune/packs/own"; touch "$HOME/.hooktune/packs/own/01.wav"
  rm "$SRC/packs/birdie/tool-start/02_b.wav"; touch "$SRC/packs/birdie/tool-start/03_c.wav"
  run inst
  [ "$status" -eq 0 ]
  [ ! -e "$D/packs/birdie/tool-start/02_b.wav" ]
  [ -e "$D/packs/birdie/tool-start/03_c.wav" ]
  [ -e "$D/packs/birdie/tool-start/01_a.wav" ]
  [ -e "$D/packs/birdie/tool-start/MUTE" ]
  [ -e "$D/packs/birdie/tool-start/mine.wav" ]
  [ -e "$HOME/.hooktune/packs/own/01.wav" ]
}

@test "update replaces a changed shipped file" {
  inst
  echo old > "$D/packs/birdie/tool-start/01_a.wav"
  run inst
  [ ! -s "$D/packs/birdie/tool-start/01_a.wav" ]
}

@test "shipped list entries with .. are never deleted" {
  inst
  : > "$HOME/victim"
  echo "../../../victim" >> "$D/shipped"
  run inst
  [ -e "$HOME/victim" ]
}

@test "a missing jq stops with a message, before anything else is reported as done" {
  mkdir -p "$BATS_TEST_TMPDIR/nojq"
  for c in sh cp rm mkdir ln cat find sort comm sed dirname rmdir chmod mv mktemp tr; do ln -s "$(command -v $c)" "$BATS_TEST_TMPDIR/nojq/$c"; done
  run env HOOKTUNE_SRC="$SRC" PATH="$BATS_TEST_TMPDIR/nojq" sh "$ROOT/install.sh"
  [ "$status" -ne 0 ]
  [[ "$output" == *"jq"* ]]
}

@test "the linked ~/.local/bin/hooktune finds packs and data files" {
  inst
  mkdir -p "$HOME/.hooktune"
  run env PATH="$BATS_TEST_TMPDIR/bin:$BATS_TEST_TMPDIR/tools" "$HOME/.local/bin/hooktune" use birdie
  [ "$status" -eq 0 ]
  run env PATH="$BATS_TEST_TMPDIR/bin:$BATS_TEST_TMPDIR/tools" "$HOME/.local/bin/hooktune" uninstall
  [ "$status" -eq 0 ]
  [[ "$output" == *"hooks removed"* ]]
}

@test "chirp with ffplay is windowless and exits on its own" {
  rm "$BATS_TEST_TMPDIR/bin/afplay"; fake_player ffplay
  inst
  [[ "$(cat "$PLAYLOG")" == *"01_chip_chip.wav"* ]]
}
