load helper
setup() {
  setup_env
  mkdir -p "$HOME/.claude"
  S="$HOME/.claude/settings.json"
  cp "$ROOT/test/fixtures/claude-settings.json" "$S"
  ORIG=$(jq -S . "$S")
}

# install tools need the real PATH (jq, cp); only the fixture HOME is touched
hti() { PATH="$BATS_TEST_TMPDIR/bin:/usr/bin:/bin" "$HT" "$@"; }

ours() { jq -r '[.hooks[][]?.hooks[]?.command | select(startswith("hooktune play"))] | length' "$S"; }

@test "install registers every v1 hook and leaves other hooks alone" {
  run hti install
  [ "$status" -eq 0 ]
  [ "$(ours)" -eq 11 ]
  jq -e '.hooks.Stop[0].hooks[0].command == "hooktune play --agent claude --hook Stop"' "$S"
  jq -e '.model == "opus" and .hooks.Notification == [{"hooks":[{"type":"command","command":"notify-send hi"}]}]' "$S"
  jq -e '.hooks.PreToolUse[0].hooks[0].command == "/usr/local/bin/audit.sh"' "$S"
  [[ "$output" == *"hooktune uninstall"* ]]
}

@test "backup is made once, before the first change" {
  hti install
  [ "$(jq -S . "$S.hooktune-backup")" = "$ORIG" ]
  echo marker > "$S.hooktune-backup"
  jq 'del(.hooks.Stop)' "$S" > "$S.t" && mv "$S.t" "$S"
  hti install
  [ "$(ours)" -eq 11 ]
  [ "$(cat "$S.hooktune-backup")" = marker ]
}

@test "second install is a no-op" {
  hti install
  cp "$S" "$BATS_TEST_TMPDIR/after1"
  run hti install
  [ "$status" -eq 0 ]
  cmp "$S" "$BATS_TEST_TMPDIR/after1"
  [ "$(ours)" -eq 11 ]
}

@test "uninstall removes Hooktune's entries and restores the original" {
  hti install
  run hti uninstall
  [ "$status" -eq 0 ]
  [ "$(jq -S . "$S")" = "$ORIG" ]
  cmp "$S" "$ROOT/test/fixtures/claude-settings.json"
}

@test "uninstall keeps settings the user changed after install" {
  hti install
  jq '.model="sonnet"' "$S" > "$S.t" && mv "$S.t" "$S"
  hti uninstall
  [ "$(ours)" -eq 0 ]
  jq -e '.model == "sonnet" and (.hooks.PreToolUse | length) == 1' "$S"
}

@test "without jq: stops with a hint and edits nothing" {
  run ht install
  [ "$status" -ne 0 ]
  [[ "$output" == *jq* ]]
  cmp "$S" "$ROOT/test/fixtures/claude-settings.json"
  [ ! -e "$S.hooktune-backup" ]
}

@test "no Claude Code: nothing is created" {
  rm -rf "$HOME/.claude"
  run hti install
  [ "$status" -eq 0 ]
  [ ! -e "$HOME/.claude" ]
}

@test "missing settings file is created with just the hooks" {
  rm "$S"
  hti install
  [ "$(ours)" -eq 11 ]
  [ ! -e "$S.hooktune-backup" ]
  hti uninstall
  jq -e '. == {}' "$S"
}

@test "invalid JSON: install and uninstall leave it untouched, exit non-zero" {
  echo '{ not json' > "$S"
  for m in install uninstall; do
    run hti $m
    [ "$status" -ne 0 ]
    [[ "$output" == *"not valid JSON"* ]]
    [ "$(cat "$S")" = '{ not json' ]
    [ ! -e "$S.hooktune-backup" ]
  done
}

@test "uninstall says how to undo" {
  hti install >/dev/null
  run hti uninstall
  [[ "$output" == *"hooktune install"* ]]
}

@test "uninstall keeps a foreign command sharing a group with ours" {
  jq '.hooks.Stop=[{hooks:[{type:"command",command:"hooktune play --agent claude --hook Stop"},{type:"command",command:"mine.sh"}]}]' "$S" > "$S.t" && mv "$S.t" "$S"
  hti uninstall >/dev/null
  jq -e '.hooks.Stop == [{"hooks":[{"type":"command","command":"mine.sh"}]}]' "$S"
}
