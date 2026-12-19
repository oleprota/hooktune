# hooktune install|uninstall, sourced by `hooktune` (needs $here, $1). Not on the hook path.
mode=$1
command -v jq >/dev/null || { echo "hooktune: jq is required; install it (brew install jq, apt install jq) and run again" >&2; exit 1; }

hooks=
while read -r h _; do
  case $h in ''|'#'*) ;; *) hooks="$hooks \"$h\"," ;; esac
done < "$here/events.map"
hooks="[${hooks%,}]"

# edit <agent> <settings file>: add (install) or remove (uninstall) our entries, only when that changes the file
edit() {
  local agent=$1 f=$2 new cur=
  local bak=$f.hooktune-backup
  [ -f "$f" ] || [ "$mode" != uninstall ] || return 0
  [ -f "$f" ] && cur=$(<"$f")
  [ -n "$cur" ] || cur='{}'
  new=$(printf '%s' "$cur" | jq --argjson hooks "$hooks" --arg agent "$agent" --arg mode "$mode" '
    def ours: (.command // "") | startswith("hooktune play");
    if $mode != "uninstall" then
      reduce $hooks[] as $h (.; if any(.hooks[$h][]?.hooks[]?; ours) then .
        else .hooks[$h] += [{hooks: [{type: "command", command: "hooktune play --agent \($agent) --hook \($h)"}]}] end)
    else
      if .hooks then
        .hooks |= (map_values(map(if .hooks then (.hooks |= map(select(ours | not))) | select(.hooks | length > 0) else . end)) | with_entries(select(.value | length > 0)))
        | if .hooks == {} then del(.hooks) else . end
      else . end
    end') || { echo "hooktune: $f is not valid JSON; left untouched" >&2; return 1; }
  if [ "$mode" = doctor ]; then
    # installing would change nothing -> every hook is already there
    if [ "$(printf '%s' "$cur" | jq -S .)" = "$(printf '%s' "$new" | jq -S .)" ]; then echo "$agent: hooks present ($f)"
    else echo "$agent: hooks missing from $f; run: hooktune install"; fi
  elif [ "$mode" = install ]; then
    [ "$(printf '%s' "$cur" | jq -S .)" = "$(printf '%s' "$new" | jq -S .)" ] && { echo "$agent: already installed ($f)"; return 0; }
    [ -f "$f" ] && [ ! -e "$bak" ] && cp "$f" "$bak"
    printf '%s\n' "$new" > "$f"
    echo "$agent: hooks added to $f"
    echo "  undo: hooktune uninstall (original saved as $bak)"
  else
    # back to how it was at install time -> restore the saved original byte for byte
    if [ -f "$bak" ] && [ "$(printf '%s' "$new" | jq -S .)" = "$(jq -S . "$bak")" ]; then
      mv "$bak" "$f"
    else
      printf '%s\n' "$new" > "$f"
    fi
    echo "$agent: hooks removed from $f"
    echo "  undo: hooktune install"
  fi
}

found=
# one line per supported agent: detect it, then edit its settings file
[ -d "$HOME/.claude" ] && { found=1; edit claude "$HOME/.claude/settings.json" || exit 1; }
codex=${CODEX_HOME:-$HOME/.codex}
[ -d "$codex" ] && { found=1; edit codex "$codex/hooks.json" || exit 1; [ "$mode" != uninstall ] && trust=1; }
[ -n "$found" ] || echo "hooktune: no supported agent found"
# Codex skips new hooks until the user trusts them
[ -z "$trust" ] || printf '\n\033[1mLast step (Codex):\033[0m open Codex and run \033[1m/hooks\033[0m once to review and trust the new hooks. Until then Codex skips them.\n'
