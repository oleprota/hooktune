load helper
# config/use may call mkdir, so run with the normal PATH
ht() { "$HT" "$@"; }
setup() { setup_env; CFG="$HOME/.config/hooktune/config"; }

@test "config <key> shows the effective value, default when unset" {
  run ht config volume
  [ "$status" -eq 0 ]; [ "$output" = "0.7,0.4" ]
  mkdir -p "${CFG%/*}"; printf 'volume=0.5\n' > "$CFG"
  run ht config volume
  [ "$output" = "0.5" ]
}

@test "config <key> <value> changes only that key, keeping comments and order" {
  mkdir -p "${CFG%/*}"
  printf '# mine\npack=birdie\n\nvolume=0.7,0.4\nmin_gap_ms=250\n' > "$CFG"
  run ht config volume 0.3
  [ "$status" -eq 0 ]
  [ "$(cat "$CFG")" = "$(printf '# mine\npack=birdie\n\nvolume=0.3\nmin_gap_ms=250')" ]
}

@test "config adds a missing key and creates the file" {
  run ht config mute_duration 2h
  [ "$status" -eq 0 ]
  [ "$(cat "$CFG")" = "mute_duration=2h" ]
  run ht config min_gap_ms 100
  [ "$(cat "$CFG")" = "$(printf 'mute_duration=2h\nmin_gap_ms=100')" ]
}

@test "config refuses invalid values and unknown keys, leaving the file alone" {
  for kv in 'volume 1.5' 'volume abc' 'mute_duration 3h' 'min_gap_ms x' 'max_play_seconds 0' 'player sox' 'bogus 1'; do
    run ht config $kv
    [ "$status" -ne 0 ]; [ -n "$output" ]
  done
  run ht config ignore_tools $'a\nb=1'
  [ "$status" -ne 0 ]
  run ht config volume ""
  [ "$status" -ne 0 ]
  [ ! -e "$CFG" ]
}

@test "use <pack> sets pack; refuses a missing pack" {
  mkdir -p "$USERPACKS/mine" "$SHARE/packs/builtin"
  run ht use mine;    [ "$status" -eq 0 ]; [ "$(ht config pack)" = mine ]
  run ht use builtin; [ "$status" -eq 0 ]; [ "$(ht config pack)" = builtin ]
  run ht use nope;    [ "$status" -ne 0 ]; [ -n "$output" ]
  [ "$(ht config pack)" = builtin ]
}
