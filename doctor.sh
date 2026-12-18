# hooktune doctor, sourced by `hooktune` (needs $here, $cfg, $pack, $player, valid, exts_for). Not on the hook path.
installed=
for p in afplay paplay ffplay aplay; do command -v "$p" >/dev/null && installed="$installed $p"; done

# player
first=${installed# }; first=${first%% *}
if [ -n "$player" ] && ! command -v "$player" >/dev/null; then
  echo "player: $player is saved but not found"
  [ -z "$first" ] || echo "  change it: hooktune config player $first"
  player=
fi
[ -n "$player" ] || player=$first
if [ -n "$player" ]; then echo "player: $player ok"; else echo "player: no player found; install afplay, paplay, ffplay or aplay"; fi
[ "$player" != aplay ] || echo "  note: aplay can't set volume, so the volume setting has no effect"

# config: last line per key wins, as in the receiver
while IFS= read -r line || [ -n "$line" ]; do
  case $line in @(pack|volume|min_gap_ms|max_play_seconds|mute_duration|ignore_tools|player)=*) k=${line%%=*}; v=${line#*=}
    case $v in \"*\"|\'*\') v=${v:1:${#v}-2} ;; esac
    printf -v "cfg_$k" %s "$v" ;; esac
done < "$cfg/config" 2>/dev/null
for kv in pack:PACK volume:VOLUME min_gap_ms:MIN_GAP_MS max_play_seconds:MAX_PLAY_SECONDS \
  mute_duration:MUTE_DURATION ignore_tools:IGNORE_TOOLS player:PLAYER; do
  k=${kv%:*}; e=HOOKTUNE_${kv#*:}
  [ -z "${!e+x}" ] || printf -v "cfg_$k" %s "${!e}"
  b=cfg_$k
  [ -n "${!b+x}" ] && ! valid "$k" "${!b}" && echo "config: invalid $k=${!b} (the default is used); fix: hooktune config $k <value>"
done

# active pack
dir=
for d in "$cfg/packs/$pack" "$here/packs/$pack"; do [ -d "$d" ] && { dir=$d; break; }; done
if [ -z "$dir" ]; then echo "pack: $pack not found; see hooktune list"
else
  echo "pack: $pack"
  [ -z "$player" ] || exts_for "$player"
  walk() {
    local f e o s
    for f in "$1"/*; do
      if [ -d "$f" ]; then walk "$f"; continue; fi
      e=${f##*.}
      case $e in wav|mp3|aiff|ogg|flac|m4a|aac|opus) ;; *) continue ;; esac
      eval "case \$e in $exts) continue ;; esac"
      s=
      for o in $installed; do exts_for "$o"; eval "case \$e in $exts) s=\$o ;; esac"; done
      exts_for "$player"
      echo "  $player can't play ${f#$dir/}: ${s:+switch player (hooktune config player $s) or }convert it to .wav"
    done
  }
  [ -z "$player" ] || walk "$dir"
fi

# hooks in each agent (a subshell: hooks.sh exits)
( . "$here/hooks.sh" )

# test sound
[ ! -e "$cfg/off" ] || echo "note: hooktune is off (hooktune on); the test sound is silent"
[ ! -e "$cfg/muted" ] || echo "note: hooktune may be muted (hooktune unmute); the test sound is silent while it is"
echo "test sound: playing"
"$here/hooktune" play --agent doctor --hook Stop </dev/null
