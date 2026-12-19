# Shared bats setup: temp HOME/TMPDIR, a PATH holding only fake players, a pack builder.
ROOT="$(cd "$BATS_TEST_DIRNAME/.." && pwd)"

setup_env() {
  export HOME="$BATS_TEST_TMPDIR/home" TMPDIR="$BATS_TEST_TMPDIR/tmp"
  mkdir -p "$HOME" "$TMPDIR" "$BATS_TEST_TMPDIR/bin"
  ln -s "$(command -v bash)" "$BATS_TEST_TMPDIR/bin/bash"
  ln -s "$(command -v env)" "$BATS_TEST_TMPDIR/bin/env"
  for c in mkdir rmdir stat ps perl sleep date rm mv; do ln -s "$(command -v $c)" "$BATS_TEST_TMPDIR/bin/$c"; done
  PLAYLOG="$BATS_TEST_TMPDIR/played"
  : > "$PLAYLOG"
  USERPACKS="$HOME/.config/hooktune/packs"
  # script copy with a private built-in packs folder next to it
  SHARE="$BATS_TEST_TMPDIR/share"
  mkdir -p "$SHARE/packs"
  cp "$ROOT/hooktune" "$ROOT/events.map" "$ROOT/tools.map" "$ROOT/hooks.sh" "$ROOT/doctor.sh" "$SHARE/"
  HT="$SHARE/hooktune"
}

# ht <args>: run the real script with a PATH holding only fake players
ht() { PATH="$BATS_TEST_TMPDIR/bin" "$HT" "$@"; }

# fake_player <name>: records "<file> <volume-arg>" per play
fake_player() {
  cat > "$BATS_TEST_TMPDIR/bin/$1" <<SH
#!/usr/bin/env bash
case "$1" in
  afplay) echo "\$3 \$2" ;;
  paplay) echo "\$2 \${1#--volume=}" ;;
  ffplay) echo "\$5 \$4" ;;
  aplay)  echo "\$1 none" ;;
esac >> "$PLAYLOG"
SH
  chmod +x "$BATS_TEST_TMPDIR/bin/$1"
}

# touch_files <dir> <name>...
touch_files() { local d=$1; shift; mkdir -p "$d"; for f in "$@"; do : > "$d/$f"; done; }

wait_played() { local i; for i in $(seq 50); do [ -s "$PLAYLOG" ] && return 0; sleep 0.1; done; return 1; }
