#!/bin/sh
# Hooktune installer: curl -fsSL .../install.sh | sh. Re-run to update. No sudo.
# HOOKTUNE_SRC=<dir> installs from a local checkout instead of downloading (used by tests).
set -eu

share=$HOME/.local/share/hooktune
cfg=$HOME/.config/hooktune
bin=$HOME/.local/bin

command -v jq >/dev/null || { echo "hooktune: jq is required; install it (brew install jq, apt install jq) and run again" >&2; exit 1; }

src=${HOOKTUNE_SRC:-}
if [ -z "$src" ]; then
  tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
  curl -fsSL https://codeload.github.com/oleprota/hooktune/tar.gz/main | tar xz -C "$tmp"
  src=$tmp/hooktune-main
fi

# new shipped list: the script, its data files, every built-in pack file
mkdir -p "$share" "$bin"
new=$(mktemp); trap 'rm -f "$new"; [ -z "${tmp:-}" ] || rm -rf "$tmp"' EXIT
( cd "$src" && { printf '%s\n' hooktune events.map tools.map hooks.sh; [ -d packs ] && find packs -type f; } | sort ) > "$new"

# prune: on the old list, not on the new one
if [ -f "$share/shipped" ]; then
  comm -23 "$share/shipped" "$new" | while IFS= read -r f; do
    case $f in ''|*..*|/*) continue ;; esac
    rm -f "$share/$f"
    rmdir -p "$share/${f%/*}" 2>/dev/null || true
  done
fi

# copy (add + replace)
while IFS= read -r f; do
  case $f in */*) mkdir -p "$share/${f%/*}" ;; esac
  cp "$src/$f" "$share/$f"
done < "$new"
chmod +x "$share/hooktune"
mv "$new" "$share/shipped"
ln -sf "$share/hooktune" "$bin/hooktune"
echo "installed: $share (linked $bin/hooktune)"

# player: first one installed
player=
for p in afplay paplay aplay ffplay; do
  command -v "$p" >/dev/null && { player=$p; break; }
done

if [ ! -e "$cfg/config" ]; then
  mkdir -p "$cfg"
  printf 'pack=birdie\nvolume=0.7,0.4\nmin_gap_ms=250\nmax_play_seconds=5\nmute_duration=1h\nignore_tools=converse\nplayer=%s\n' "$player" > "$cfg/config"
  echo "config: wrote $cfg/config (undo: delete it)"
else
  echo "config: kept existing $cfg/config"
fi

# agent hooks (prints its own changes, undo lines and the Codex trust step)
hooks=$("$share/hooktune" install)

# one Birdie chirp
chirp=$(find "$share/packs/birdie" -name '*.wav' 2>/dev/null | sort | head -n 1)
if [ -n "$player" ] && [ -n "$chirp" ]; then
  case $player in
    ffplay) "$player" -nodisp -autoexit -volume 70 "$chirp" >/dev/null 2>&1 || true ;;
    *) "$player" "$chirp" >/dev/null 2>&1 || true ;;
  esac
else
  echo "no chirp played (no player or no Birdie pack found)"
fi

echo "undo everything: hooktune uninstall; rm -rf $share $bin/hooktune (config in $cfg is yours)"
printf '%s\n' "$hooks"
