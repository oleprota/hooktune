# hooktune
Make your agent hum & chirp while it's working

Hooktune plays short sounds on your coding agent's hooks (tool start and end, permission requests, stop, compact). Works with Claude Code and Codex. macOS and Linux.

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/oleprota/hooktune/main/install.sh | sh
```

Needs `jq` (`brew install jq` / `apt install jq`). No elevated permissions. It installs into `~/.hooktune/app`, links `~/.local/bin/hooktune` (put that on your `PATH`), writes `~/.hooktune/config` only if none exists, detects your player (`afplay`, `paplay`, `aplay` or `ffplay`), registers hooks for each agent it finds, and plays one chirp.

Update: run the same command again. Updates add and replace shipped files and remove only files an older release shipped and the new one dropped. Your config, your own packs, and any `MUTE` files you added are never touched.

**Codex:** open Codex and run `/hooks` once to review and trust the new hooks. Until then Codex skips them.

Undo: `hooktune uninstall` (restores your agent settings), then `rm -rf ~/.hooktune ~/.local/bin/hooktune` (this also deletes your config and own packs).

## Commands

| Command | What it does |
|---|---|
| `hooktune install` / `uninstall` | Add / remove the hooks in Claude Code (`~/.claude/settings.json`) and Codex (`~/.codex/hooks.json`) |
| `hooktune list` | List packs |
| `hooktune preview [pack]` | Play every cue of a pack (or a folder), printing each name |
| `hooktune use <pack>` | Switch the active pack |
| `hooktune config <key> [value]` | Show or set one setting |
| `hooktune off` / `on` | Kill switch |
| `hooktune mute [1h\|2h\|8h]` / `unmute` | Mute for a while |

Settings (`~/.hooktune/config`, `key=value`; env `HOOKTUNE_<KEY>` overrides): `pack`, `volume` (list, one picked at random per sound), `min_gap_ms`, `max_play_seconds`, `mute_duration`, `ignore_tools`, `player`.

## Packs

Built-in packs live in the repo's `packs/`. Your own go in `~/.hooktune/packs/<name>/` (a pack with a built-in's name hides it). Layout:

```
mypack/
  pack.json                 optional: name, description, author, license
  default.wav               optional: plays when nothing else matches
  tool-start/               event cue
    01_tweet.wav            numbered take (01-99, optional _description)
    shell/01_chirp.wav      tool cue (family key)
    read/MUTE               empty file: this cue is silent
    mcp/github/01_peep.wav  every tool of one MCP server
  tool-end/ permission/ compact/ ...
```

- Lookup, most specific first: MCP tool, MCP server, any MCP, exact tool, tool family, event, pack's own folder. First folder with takes or a `MUTE` wins. A cue never inherits from another pack.
- A folder with numbered takes picks one at random each time; otherwise `default.wav` is used. Other files are ignored.
- Format: WAV, 16-bit PCM, mono, 44.1 or 48 kHz. `.mp3`/`.aiff` work where the player supports them.

Full details: [docs/hooktune-design-spec.md](docs/hooktune-design-spec.md).

## Thanks

Hooktune grew out of using [VoiceMode](https://github.com/mbailey/voicemode) by Mike Bailey, a voice plugin for Claude Code whose "soundfonts" play sounds on agent hooks. Playing with those sounds is how this project started, and several of its ideas shaped Hooktune: the fast standalone receiver, a hierarchy from tool to event to a last-resort sound, numbered variants picked at random, per-tool muting, and a kill-switch file. Thank you, Mike, for building it in the open.

## License

MIT
