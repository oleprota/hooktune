load helper
setup() { setup_env; fake_player afplay; touch_files "$USERPACKS/birdie/tool-start" 01.wav; }

play() { echo '{}' | ht play --agent claude --hook PreToolUse; }
silent() { play; sleep 0.5; [ ! -s "$PLAYLOG" ]; }
now() { date +%s; }

@test "off silences the receiver even with a broken config; on restores it" {
  mkdir -p "$HOME/.config/hooktune"; echo 'pack=' > "$HOME/.config/hooktune/config"
  ht off; [ -e "$HOME/.config/hooktune/off" ]
  silent
  ht on; [ ! -e "$HOME/.config/hooktune/off" ]
  play; wait_played
}

@test "mute with no argument uses mute_duration" {
  mkdir -p "$HOME/.config/hooktune"; echo 'mute_duration=2h' > "$HOME/.config/hooktune/config"
  ht mute
  exp=$(cat "$HOME/.config/hooktune/muted")
  [ "$exp" -ge $(( $(now) + 7190 )) ]; [ "$exp" -le $(( $(now) + 7200 )) ]
  ! grep -q muted "$HOME/.config/hooktune/config"
  silent
}

@test "mute 8h sets expiry 8h out" {
  ht mute 8h
  exp=$(cat "$HOME/.config/hooktune/muted")
  [ "$exp" -ge $(( $(now) + 28790 )) ]; [ "$exp" -le $(( $(now) + 28800 )) ]
}

@test "mute refuses other values" {
  run ht mute 3h
  [ "$status" -ne 0 ]; [[ "$output" == *"1h, 2h or 8h"* ]]
  [ ! -e "$HOME/.config/hooktune/muted" ]
}

@test "expired mute is removed and sound plays" {
  mkdir -p "$HOME/.config/hooktune"; echo $(( $(now) - 5 )) > "$HOME/.config/hooktune/muted"
  play; wait_played
  [ ! -e "$HOME/.config/hooktune/muted" ]
}

@test "unmute ends a mute early" {
  ht mute 1h; silent
  ht unmute; [ ! -e "$HOME/.config/hooktune/muted" ]
  play; wait_played
}
