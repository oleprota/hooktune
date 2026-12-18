load helper
setup() { setup_env; }

pack() { touch_files "$USERPACKS/birdie/$1" "${@:2}"; }

play() { echo '{"tool_name":"Bash"}' | ht play --agent claude --hook "${1:-PreToolUse}"; }

@test "plays the event cue's take with a volume from the list" {
  fake_player afplay
  pack tool-start 01_tweet.wav
  run play
  [ "$status" -eq 0 ]; [ -z "$output" ]
  wait_played
  [[ "$(cat "$PLAYLOG")" =~ ^.*/tool-start/01_tweet.wav\ (0.7|0.4)$ ]]
}

@test "Codex and Claude hook names map to the same events" {
  fake_player afplay
  pack stop 01.wav; pack prompt 01.wav
  play Stop; wait_played; grep -q '/stop/01.wav' "$PLAYLOG"
  : > "$PLAYLOG"
  play UserPromptSubmit; wait_played; grep -q '/prompt/01.wav' "$PLAYLOG"
}

@test "takes are picked at random; volume independently" {
  fake_player afplay
  pack stop 01.wav 02_b.wav 03.wav
  for i in $(seq 30); do play Stop; done
  for i in $(seq 50); do [ "$(wc -l < "$PLAYLOG")" -ge 30 ] && break; sleep 0.1; done
  for t in 01.wav 02_b.wav 03.wav; do grep -q "$t" "$PLAYLOG"; done
  grep -q ' 0.7$' "$PLAYLOG"; grep -q ' 0.4$' "$PLAYLOG"
  # same take heard at both volumes
  [ "$(grep -c '01.wav 0.7' "$PLAYLOG")" -gt 0 ]; [ "$(grep -c '01.wav 0.4' "$PLAYLOG")" -gt 0 ]
}

@test "numbered takes beat default; unrelated files are ignored" {
  fake_player afplay
  pack tool-start default.wav 01.wav tweet_old.wav notes.txt 00.wav 100.wav
  for i in $(seq 10); do play; done
  sleep 1
  ! grep -q -e default -e old -e notes -e 00.wav "$PLAYLOG"
  grep -q '/01.wav' "$PLAYLOG"
}

@test "default is used when there are no numbered takes" {
  fake_player afplay
  pack tool-start default.wav notes.txt
  play; wait_played; grep -q '/tool-start/default.wav' "$PLAYLOG"
}

@test "falls back to the pack's own folder, never to another pack" {
  fake_player afplay
  touch_files "$USERPACKS/birdie" default.wav
  touch_files "$USERPACKS/other/tool-start" 01.wav
  play; wait_played; grep -q '/birdie/default.wav' "$PLAYLOG"
}

@test "no cue and no pack default: silent" {
  fake_player afplay
  pack tool-end 01.wav
  run play; [ "$status" -eq 0 ]; [ -z "$output" ]
  sleep 0.5; [ ! -s "$PLAYLOG" ]
}

@test "user pack hides a built-in of the same name" {
  fake_player afplay
  touch_files "$SHARE/packs/birdie/tool-start" 01_builtin.wav
  run play; sleep 0.5; grep -q '/share/packs/birdie/tool-start/01_builtin.wav' "$PLAYLOG"
  : > "$PLAYLOG"
  pack tool-start 01_mine.wav
  play; wait_played; grep -q '01_mine.wav' "$PLAYLOG"; ! grep -q builtin "$PLAYLOG"
}

@test "paplay gets --volume, ffplay gets -volume, aplay none" {
  pack tool-start 01.wav
  fake_player paplay; play; wait_played; [[ "$(cat "$PLAYLOG")" =~ ^.*01.wav\ (45875|26214)$ ]]
  rm "$BATS_TEST_TMPDIR/bin/paplay"; : > "$PLAYLOG"
  fake_player ffplay; play; wait_played; [[ "$(cat "$PLAYLOG")" =~ ^.*01.wav\ (70|40)$ ]]
  rm "$BATS_TEST_TMPDIR/bin/ffplay"; : > "$PLAYLOG"
  fake_player aplay; play; wait_played; [[ "$(cat "$PLAYLOG")" =~ ^.*01.wav\ none$ ]]
}

@test "mp3 only where the player supports it" {
  pack tool-start 01.mp3
  fake_player paplay; play; sleep 0.5; [ ! -s "$PLAYLOG" ]
  rm "$BATS_TEST_TMPDIR/bin/paplay"; fake_player afplay
  play; wait_played; grep -q '01.mp3' "$PLAYLOG"
}

@test "does not wait for the player" {
  pack tool-start 01.wav
  printf '#!/usr/bin/env bash\nexec /bin/sleep 3\n' > "$BATS_TEST_TMPDIR/bin/afplay"
  chmod +x "$BATS_TEST_TMPDIR/bin/afplay"
  SECONDS=0; run play; [ "$status" -eq 0 ]; [ "$SECONDS" -lt 2 ]
}

@test "exits 0 silently on bad JSON, missing pack, missing player, unknown hook" {
  pack tool-start 01.wav
  run bash -c 'echo "{{not json" | PATH="'"$BATS_TEST_TMPDIR"'/bin" "'"$HT"'" play --agent claude --hook PreToolUse'
  [ "$status" -eq 0 ]; [ -z "$output" ]       # no player installed
  fake_player afplay
  rm -rf "$USERPACKS"
  run play; [ "$status" -eq 0 ]; [ -z "$output" ]
  pack tool-start 01.wav
  run play NoSuchHook; [ "$status" -eq 0 ]; [ -z "$output" ]
  run play < /dev/null; [ "$status" -eq 0 ]
  run ht; [ "$status" -eq 0 ]; [ -z "$output" ]
}

@test "runs by hand without stdin" {
  fake_player afplay
  pack tool-start 01.wav
  run ht play --agent claude --hook PreToolUse </dev/null
  [ "$status" -eq 0 ]; wait_played
}

# --- burst guard and watchdog ---
fast() { sed -i.bak "s/^$1=.*/$1=$2/" "$HT"; }
slow_player() { # logs, then plays for $1 seconds
  printf '#!/usr/bin/env bash\necho "$3" >> "%s"\nsleep %s\n' "$PLAYLOG" "$1" > "$BATS_TEST_TMPDIR/bin/afplay"
  chmod +x "$BATS_TEST_TMPDIR/bin/afplay"
}
plays() { wc -l < "$PLAYLOG" | tr -d ' '; }

@test "24 simultaneous tool hooks make one sound" {
  fake_player afplay; pack tool-start 01.wav
  for i in $(seq 24); do play & done; wait
  sleep 1; [ "$(plays)" -eq 1 ]
}

@test "tool hooks spaced beyond the gap all play" {
  fake_player afplay; pack tool-start 01.wav
  for i in 1 2 3; do play; sleep 0.4; done
  sleep 0.5; [ "$(plays)" -eq 3 ]
}

@test "tool hooks 100 ms apart while playing: first only" {
  slow_player 2; pack tool-start 01.wav
  for i in 1 2 3; do play; sleep 0.1; done
  sleep 0.5; [ "$(plays)" -eq 1 ]
}

@test "a tool hook plays again once the sound has ended" {
  fake_player afplay; pack tool-start 01.wav
  play; sleep 0.4; play; sleep 0.5; [ "$(plays)" -eq 2 ]
}

@test "permission during a tool sound plays too" {
  slow_player 2; pack tool-start 01.wav; pack permission 01.wav
  play; play PermissionRequest; play PreCompact
  sleep 0.5; [ "$(plays)" -eq 2 ]   # no compact pack: silent
}

@test "stuck player is killed after max_play_seconds; the lock is gone" {
  fast max_play_seconds 1
  printf '#!/usr/bin/env bash\necho $$ > "%s/pid"\nsleep 3\n' "$BATS_TEST_TMPDIR" > "$BATS_TEST_TMPDIR/bin/afplay"
  chmod +x "$BATS_TEST_TMPDIR/bin/afplay"; pack tool-start 01.wav
  play; sleep 0.3; kill -0 "$(cat "$BATS_TEST_TMPDIR/pid")"
  sleep 1.5; ! kill -0 "$(cat "$BATS_TEST_TMPDIR/pid")" 2>/dev/null
  [ ! -e "$TMPDIR/hooktune-$UID/lock" ]
}

@test "stale lock is taken over then removed; fresh lock skips" {
  fake_player afplay; pack tool-start 01.wav
  mkdir -p "$TMPDIR/hooktune-$UID/lock"
  play; sleep 0.5; [ ! -s "$PLAYLOG" ]
  touch -t 200001010000 "$TMPDIR/hooktune-$UID/lock"
  play; wait_played
  [ ! -e "$TMPDIR/hooktune-$UID/lock" ]
}

@test "bash 3.2 without EPOCHREALTIME: same results via perl" {
  ln -sf /bin/bash "$BATS_TEST_TMPDIR/bin/bash"
  [ -z "$(/bin/bash -c 'echo ${EPOCHREALTIME:-}')" ]
  slow_player 2; pack tool-start 01.wav
  for i in 1 2 3; do play; sleep 0.1; done
  sleep 0.5; [ "$(plays)" -eq 1 ]
}
