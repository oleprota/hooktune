load helper
setup() {
  setup_env; fake_player afplay; export HOOKTUNE_MIN_GAP_MS=0
  touch_files "$USERPACKS/birdie/tool-start/shell" 01.wav
  LOG="$HOME/.config/hooktune/log"; ERR="$BATS_TEST_TMPDIR/err"
}

# dbg <json> [hook]: one hook with debug on, stderr kept
dbg() { echo "$1" | HOOKTUNE_DEBUG=1 ht play --agent claude --hook "${2:-PreToolUse}" 2>"$ERR"; }
# field <n>: field n of the last log line
field() { tail -n 1 "$LOG" | cut -f "$1"; }

@test "played hook: tab-separated line in log and on stderr" {
  dbg '{"tool_name":"Bash"}'; wait_played
  [ "$(wc -l < "$LOG")" -eq 1 ]
  [ "$(field 2)" = claude ]; [ "$(field 3)" = PreToolUse ]; [ "$(field 4)" = tool-start ]
  [ "$(field 5)" = bash ]; [ "$(field 6)" = played ]
  [ "$(field 7)" = birdie/tool-start/shell/01.wav ]; [[ "$(field 8)" == vol=0.* ]]
  [[ "$(field 1)" =~ ^20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}$ ]]
  [ "$(cat "$ERR")" = "$(cat "$LOG")" ]
}

@test "nothing logged or printed without the env var" {
  echo '{"tool_name":"Bash"}' | ht play --agent claude --hook PreToolUse 2>"$ERR" >"$BATS_TEST_TMPDIR/out"
  wait_played
  [ ! -e "$LOG" ]; [ ! -s "$ERR" ]; [ ! -s "$BATS_TEST_TMPDIR/out" ]
}

@test "stdout stays empty in debug" {
  out=$(echo '{"tool_name":"Bash"}' | HOOKTUNE_DEBUG=1 ht play --agent claude --hook PreToolUse 2>/dev/null)
  [ -z "$out" ]
}

@test "silent: no-cue and muted cue" {
  dbg '{"tool_name":"Read"}' PostToolUse; [ "$(field 6)" = silent:no-cue ]; [ "$(field 7)" = "" ]
  touch "$USERPACKS/birdie/tool-start/shell/MUTE"
  dbg '{"tool_name":"Bash"}'; [ "$(field 6)" = silent:muted-cue ]
  [ ! -s "$PLAYLOG" ]
}

@test "skipped: off, muted, ignored, gap, locked, playing" {
  dbg '{"tool_name":"converse"}'; [ "$(field 6)" = skipped:ignored ]
  ht mute; dbg '{"tool_name":"Bash"}'; [ "$(field 6)" = skipped:muted ]; ht unmute
  ht off; dbg '{"tool_name":"Bash"}'; [ "$(field 6)" = skipped:off ]; ht on
  export HOOKTUNE_MIN_GAP_MS=100000
  dbg '{"tool_name":"Bash"}'; [ "$(field 6)" = played ]
  dbg '{"tool_name":"Bash"}'; [[ "$(field 6)" =~ ^skipped:(gap|playing)$ ]]
  mkdir -p "$TMPDIR/hooktune-$UID/lock"
  dbg '{"tool_name":"Bash"}'; [ "$(field 6)" = skipped:locked ]
  [ "$(grep -c played "$LOG")" -eq 1 ]
}

@test "log is capped and rotated" {
  mkdir -p "$HOME/.config/hooktune"
  head -c 400000 /dev/zero | tr '\0' x > "$LOG"
  dbg '{"tool_name":"Bash"}'
  [ -s "$LOG.1" ]; [ "$(wc -c < "$LOG")" -lt 1000 ]
}
