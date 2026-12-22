# Hooktune: design spec

*Draft 2, December 2026*

Hooktune plays short sounds while a coding agent works. It listens to the agent's hooks, the signals an agent sends when it starts a tool, finishes one, asks for permission, compacts its context or stops. For each hook it plays a sound from the active pack. You can tell what the agent is doing without looking at the screen, and it's pleasant to have in the background.

v1 works with Claude Code and Codex. Gemini CLI, Cursor, GitHub Copilot CLI and OpenCode follow, one at a time (section 9). You install it with one command, and it stays out of the way: it never slows the agent down, never blocks a tool, and never floods your speakers.

---

## 1. Names

| Term | Meaning | Example |
|---|---|---|
| **Hooktune** | The project, the repo and the command (`hooktune`). | `hooktune use birdie` |
| **Hook** | An agent's own raw event, named its own way. | `PreToolUse`, `BeforeTool` |
| **Event** | Hooktune's agent-neutral name for what happened. Every hook maps to one event. | `tool-start`, `permission` |
| **Pack** | A theme: a complete set of sounds. | Birdie, Robot |
| **Cue** | A folder of takes that fires for one event, optionally narrowed to one tool. An **event cue** covers the whole event; a **tool cue** covers one tool or tool family within it. | Birdie's `tool-start/` event cue; its `tool-start/shell/` tool cue |
| **Take** | One sound inside a cue. When a cue fires, one take is picked at random. | `03_two_chirps.wav` |

The glossary (`GLOSSARY.md`) is the authority on these terms.

Why these names:

- **Hooktune.** The hook is what triggers a sound, and in songwriting the hook is the catchy part of a tune. "To tune" also means to adjust, which fits a tool people customize. It sounds the same in English and Ukrainian (хуктюн), with no "-ng" to trip over.
- **Cue.** In theater, film and game audio, a cue is a sound that fires on an event. Event cues and tool cues are the same kind of thing, a folder of takes for one trigger, so they share one word. This avoids a "set inside a pack," and avoids "toolset," which already means a set of tools.
- **Take.** From recording: several takes of the same line, and you hear one.

Don't call Hooktune's packs or sound assets "soundfonts" (in code, file names, commands or docs). Mentioning VoiceMode's soundfonts is fine. SoundFont is Creative Technology's trademark and the name of a MIDI instrument-sample format (`.sf2`). Anyone who knows music software would be confused.

---

## 2. Goals and non-goals

**Goals**

1. **Easy to install:** one command sets up every supported agent it finds.
2. **Works across agents:** one pack format and one player for all of them.
3. **Never in the way:** the receiver returns within about 20 ms at worst (stock macOS, a tool hook that plays) and much less for a skipped one, always exits successfully, prints nothing, and can never block or change what the agent does.
4. **Never floods the speakers:** a burst of tool calls produces one sound, not dozens (section 6).
5. **Easy to make packs:** a pack is just folders of audio files. Nothing to compile, and no manifest needed.
6. **Built-in packs ship as audio files:** the repo carries finished, checked WAV files, so what users get is exactly what was listened to and approved. The recipes that made them are kept in the repo as development tools.

**Non-goals for v1**

- Windows. The design leaves room for it (section 9), but v1 targets macOS and Linux.
- Agents other than Claude Code and Codex (they come right after, section 9).
- Speech, text-to-speech, or anything involving the microphone.
- Notifications as such (desktop pop-ups). Hooktune is sound only.
- Agents that only run in the cloud. Cloud agents can't play sound on your machine.
- Agent plugins as a way to install (ADR 0001).

---

## 3. How it works

```
agent fires a hook
        │
        ▼
hooktune play --agent codex --hook PreToolUse       (stdin: the hook's JSON)
        │
        ├─ off or muted? ─────────────────────────────► exit 0
        ├─ read the hook's JSON
        ├─ normalize: hook → event, tool name → tool keys
        ├─ burst guard says skip? ────────────────────► exit 0
        ├─ find the cue: tool cue → event cue → pack default
        ├─ pick a take at random
        └─ start the player in the background, disowned ─► exit 0
```


The receiver is the only thing that runs on every hook, so it has to be small and fast. VoiceMode's own notes say its shell receiver takes about 20 ms, against about 700 ms for its Python one. Python's startup alone is too slow for something that fires twice per tool call. **The receiver is a bash script**, started with `#!/usr/bin/env bash` and written to run on bash 3.2, the version stock macOS ships. It needs no dependencies; it uses `jq` if it's installed and plain text matching otherwise.

Measured on macOS: starting bash costs about 4 ms, parsing the config with shell builtins costs nothing measurable, and each external program costs 2–4 ms (`jq`, `ps`), except `perl`, which costs about 8 ms. The receiver avoids starting programs it doesn't need.

The installer always puts the agent and the hook in the command line it registers (`--agent`, `--hook`). The receiver then never has to work out from the JSON which agent called it. Agents name and spell their fields differently, but the command line is under our control.

### 3.1 Events

Every agent names its hooks differently. Hooktune maps them to one set of events, so a pack works everywhere:

| Event | Meaning | Claude Code / Codex (v1) | Gemini CLI | Cursor | Copilot CLI | OpenCode |
|---|---|---|---|---|---|---|
| `tool-start` | A tool is about to run | `PreToolUse` | `BeforeTool` | `preToolUse`, `beforeShellExecution`, `beforeMCPExecution` | `preToolUse` | `tool.execute.before` |
| `tool-end` | A tool finished | `PostToolUse` | `AfterTool` | `postToolUse`, `afterShellExecution`, `afterFileEdit` | `postToolUse` | `tool.execute.after` |
| `tool-fail` | A tool failed | `PostToolUseFailure` (Claude) | — | `postToolUseFailure` | — | — |
| `permission` | The agent needs your approval | `PermissionRequest` | `Notification` (tool confirmation) | — | — | `permission.asked` |
| `compact` | The context is being compacted | `PreCompact` | compression event | `preCompact` | — | `session.compacted` |
| `stop` | The agent finished its turn | `Stop` | after-agent event | `stop` | — | `session.idle` |
| `subagent-start` / `subagent-stop` | A subagent started or stopped | `SubagentStart` / `SubagentStop` | — | `subagentStart` / `subagentStop` | — | — |
| `prompt` | You sent a message | `UserPromptSubmit` | before-agent event | — | `userPromptSubmitted` | — |
| `session-start` / `session-end` | A session opened or closed | `SessionStart` / `SessionEnd` | `SessionStart` / `SessionEnd` | `sessionStart` / `sessionEnd` | `sessionStart` / `sessionEnd` | `session.created` |
| `error` | Something went wrong | — | — | — | `errorOccurred` | `session.error` |

Only the Claude Code / Codex column is in v1. The other columns are the plan for later and need checking against each agent's documentation when that agent is added: this table is the plan, not a promise. A pack can leave any event without a cue, and the default (section 4.2) lets it.

### 3.2 Tool keys

Tool names also differ between agents. The shell tool is `Bash` in Claude Code, `shell` or `exec_command` in Codex, `run_shell_command` in Gemini CLI, and so on. The receiver works out two keys for each tool:

1. **The exact key:** the agent's own tool name in lowercase, such as `bash`, `run_shell_command` or `mcp__github__create_issue`.
2. **The family key:** a shared name from a small table: `shell`, `read`, `edit`, `write`, `search`, `web`, `agent` (subagents and tasks), `todo`, `mcp`.

A pack can give a tool cue to a family (`tool-start/shell/`, which works in every agent) or to one exact tool (`tool-start/bash/`). The family table lives in one data file, so adding an agent's tool names doesn't mean touching the lookup code.

MCP tools follow VoiceMode's good idea of splitting the name. `mcp__{server}__{tool}` becomes `mcp/{server}/{tool}`, so a pack can give a sound to one MCP tool, to everything from one MCP server, or to every MCP tool.

---

## 4. Packs

### 4.1 Layout

Everything lives in one folder in your home, which only you can write to. The only file outside it is the `~/.local/bin/hooktune` link.

```
~/.hooktune/
  config                        settings (section 7)
  off                           kill switch, if present
  muted                         mute expiry, if muted
  log                           debug log, if HOOKTUNE_DEBUG=1
  state/                        burst guard: lock and last-sound record (section 6)
  packs/                        your own packs, never touched by install/update
    birdie/                     same name as a built-in: hides it
  app/                          managed by install/update
    hooktune                    the script (linked into ~/.local/bin)
    packs/                      built-in packs
      birdie/
      robot/
    shipped                     list of files the last install shipped (section 8.1)
```

A pack's folder:

```
birdie/
  pack.json                     optional: name, description, author, license
  default.wav                   optional: plays when nothing else matches
  tool-start/                   ← event cue
    01_tweet.wav                ← take
    02_wide_sweep.wav           ← take
    05_tweet_low.wav            ← take
    shell/                      ← tool cue (family key)
      01_chirp.wav
    read/
      01_peep.wav
      MUTE                      ← this tool cue is muted (section 4.4)
    mcp/
      github/                   ← tool cue for every tool on one MCP server
        01_peep.wav
  tool-end/
    01_chip_chip.wav
  permission/
    default.wav
  compact/
    default.wav
```

The active pack is named by `pack=` in the config. Hooktune looks for it in `~/.hooktune/packs/` first, then in the built-in packs. So a pack of your own with a built-in's name hides the built-in.

### 4.2 Lookup order

For an event, most specific first:

1. `{event}/mcp/{server}/{tool}/`: one MCP tool
2. `{event}/mcp/{server}/`: any tool from that MCP server
3. `{event}/mcp/`: any MCP tool
4. `{event}/{exact-tool}/`: one tool, by the agent's own name
5. `{event}/{family}/`: a family of tools, the same in every agent
6. `{event}/`: the event cue
7. the pack's own folder: its numbered takes, or its `default.wav`

The first folder that holds any takes, or a `MUTE` file, wins. A muted folder wins with silence: the lookup stops there and doesn't fall through to a broader cue (section 4.4). Steps 1–5 only apply to tool events.

**A cue never inherits from another pack.** A pack sounds the way its author made it. If a pack has no `permission` cue, permission requests are silent with that pack, unless the pack has a `default.wav` of its own.

### 4.3 Takes and random picks

Every folder that can hold sounds (an event cue, a tool cue, or the pack's own folder) follows one rule:

1. **Numbered takes.** Audio files (`.wav`, or `.mp3` and `.aiff` where the player supports them, section 4.5) whose names start with a two-digit number, optionally followed by an underscore and a description: `01.wav`, `02_wide_sweep.wav`, up to `99`. If there are any, one is picked at random each time the cue fires. Each pick is independent, so repeats can happen.
2. **Otherwise, `default`** (`default.wav`, or another accepted extension). It's used only when the folder has no numbered takes. If a folder has both, the default is ignored.
3. **Nothing else counts.** Any other file in the folder, like `tweet_old.wav` or `notes.txt`, is invisible to Hooktune. That leaves pack authors free to keep drafts and notes next to the real takes.

The last-resort sound is always called `default`, never `fallback`, so there's one name to remember.

This is the rule from our VoiceMode patch: the same random pick at every level, including directly in the event cue. A pack can therefore give every tool variety with a handful of files in `tool-start/`, without copying them into a folder per tool.

A take whose description ends in `_low`, `_soft` or similar means nothing special to Hooktune; it's only for people.

### 4.4 Muting a cue

An empty file called `MUTE` inside any folder that can hold sounds (a cue, or the pack's own folder) silences it, without deleting its takes. The silence is final: a muted `tool-start/read/` doesn't fall back to `tool-start/` or to any `default`. Falling back to a broader cue or a `default` happens only when a folder has no audio files, never because it's muted. This is VoiceMode's `MUTE.txt` idea under a plainer name. It's the easiest way to say "I like this pack, but not the sound for reading files."

`MUTE` works in built-in packs too: updates replace and remove only the files Hooktune shipped, so a `MUTE` file you added survives (section 8.1).

### 4.5 Audio format

**WAV is the pack format:** 16-bit PCM, mono, 44.1 or 48 kHz. Every player Hooktune uses can play WAV, which isn't true of MP3: PulseAudio's `paplay` can't play MP3 at all. Short sounds are small anyway, about 30 KB for a third of a second. The receiver also accepts `.mp3` and `.aiff` where the player supports them, so people can drop in their own files, but the built-in packs ship as WAV. If the active pack has files the saved player can't play, `hooktune doctor` says which ones and suggests either switching to an installed player that can play them or converting them to a supported type.

Guidelines for pack authors (the built-in packs follow these):

- `tool-start` and `tool-end` takes under 0.3 seconds; other cues under 2 seconds.
- Peak level around −9 dBFS for tool takes, and a bit louder for `permission`, since that one needs your attention.
- A short fade-in and fade-out on every take, so nothing clicks.
- Ideally the same sample rate as your output device. Bluetooth headphones are usually 48 kHz.

### 4.6 Built-in packs

The built-in packs ship as WAV files in the repo's `packs/`. Those files are what users get, and they're the source of truth: a pack is only released after someone has listened to every take.

The sounds are made with a synthesis script that lives in `synth/`, used only during development. Each pack has a recipe there: frequency sweeps, vibrato, overtones, filtered noise, inharmonic "metal" partials, echo.

The workflow:

1. Tweak a recipe.
2. Run `synth/render <pack>`, which writes the WAV files into a scratch folder.
3. Listen, using `hooktune preview` with that folder.
4. When it sounds right, copy the files into `packs/` and commit them.

Hand-tuned changes made directly to a WAV file are fine too. The recipe doesn't have to reproduce every shipped file. Because everything is synthesized, there's no question of licensing someone else's recordings.

The `synth/` folder isn't installed for users. It needs Python and NumPy, which the receiver never does.

v1 ships two packs, so switching packs is real from day one:

| Pack | Character |
|---|---|
| **Birdie** | Songbird chirps, tweets, a trill for permission and a warble for compacting. Takes may have `_low` (−5 semitones) and `_high` (+3 semitones) twins, numbered right after their original (an original or twin may be cut); the ones that ship are curated by ear. |
| **Robot** | Square-wave bleeps and burbling droid chatter. |

Planned for later: **Factory** (hydraulic thunks, metal clanks, pneumatic hisses), **Retro** (8-bit coin, jump and power-down sounds), **Sci-fi** (soft interface blips and scanner sweeps with a short echo), **Mallet** (marimba and kalimba notes), **Water** (drops and bubbles), **Office** (typewriter keys and a bell).

`hooktune preview <pack>` plays every cue of a pack in order, with its name printed, so you can hear a pack before switching to it.

---

## 5. The receiver

`hooktune play` runs on every hook. In order:

1. **Kill switch.** If `~/.hooktune/off` exists, exit immediately, before reading anything else. This is VoiceMode's "circuit breaker" sentinel file: the cheapest possible check, and it works even if the config is broken.
2. **Mute check.** If `~/.hooktune/muted` exists and its expiry time hasn't passed, exit. If it has passed, remove the file and go on (section 7).
3. **Read input.** Read the hook's JSON from stdin, but only if stdin isn't a terminal, so the command can also be run by hand for testing. Take the tool name from `tool_name`, `toolName` or `tool`, whichever exists. Use `jq` if available, plain text matching otherwise.
4. **Normalize** the hook to an event (section 3.1), and the tool name to its exact and family keys (section 3.2).
5. **Ignore list.** Exit for tools that make their own sound, such as a voice agent's speaking tool. VoiceMode skips its own `converse` tool for this reason. The list is configurable (`ignore_tools`) and starts with `converse`.
6. **Burst guard** (section 6).
7. **Find the cue** and **pick a take** (sections 4.2–4.4).
8. **Play** the take in the background, detached from the receiver, under its watchdog (section 6), and exit.

Rules that apply throughout:

- **Always exit 0** and print nothing to stdout. Codex, Cursor and Copilot read a hook's stdout as JSON instructions, so stray output could be taken as a command. Errors go to the debug log, never to stdout.
- **Never wait for the sound.** Some agents (Gemini CLI, for example) wait for every hook to finish before going on, so the receiver must return immediately.
- **No network**, ever.
- **Debug mode:** with `HOOKTUNE_DEBUG=1`, every decision is written to stderr, and every hook is appended to `~/.hooktune/log`, capped at a few hundred KB and rotated. One tab-separated line per hook: time, agent, hook, event, tool key, outcome (with a reason when not played), take, volume:

```
2026-12-18T14:03:07.412  codex   PreToolUse  tool-start  shell  played          birdie/tool-start/shell/01_chirp.wav  vol=0.7
2026-12-18T14:03:07.415  codex   PreToolUse  tool-start  shell  skipped:locked
2026-12-18T14:03:09.020  claude  Stop        stop        -      silent:no-cue
```

### 5.1 Players

Use the system's own player, the same way VoiceMode prefers native players:

| System | Player | Volume |
|---|---|---|
| macOS | `afplay` (built in) | `-v` |
| Linux (PulseAudio or PipeWire) | `paplay` | `--volume` |
| Linux (plain ALSA) | `aplay` | — |
| Fallback, any system | `ffplay -nodisp -autoexit` | `-volume` |
| Windows (later) | PowerShell `System.Media.SoundPlayer` | — |

The native player always comes first. `afplay` and `paplay` start in a few milliseconds and use almost nothing. `ffplay` plays everything on every system, but only if FFmpeg is installed, and it starts a full media engine for each sound, so it's slower and heavier. VoiceMode's own comment calls it the fallback that may have trouble with overlapping playback.

The player is chosen once, by `hooktune install`, and saved in the config it writes, so the receiver doesn't search for one on every hook. `hooktune doctor` re-checks it and, if it no longer works, says how to change it (`hooktune config player paplay`).

---

## 6. The burst guard

A run of tool calls fires two hooks per tool, and agents often run several tools at once. Without a guard, every hook starts its own player, so a dozen short audio streams can open and close within a second. On Bluetooth headphones in particular, this can make other audio, like YouTube or Spotify, stutter.

The guard is Hooktune's own design, first written and tested as a patch to VoiceMode's receiver during this project. It covers tool events only (`tool-start`, `tool-end`, `tool-fail`). Other events, like `permission`, `compact` and `stop`, always play, because you need to hear those.

For tool events, the sound is **skipped** if:

1. **another hook is deciding at that same moment.** A lock is taken with `mkdir`, which is atomic. The hook that creates the lock folder (`~/.hooktune/state/lock`) decides, and any hook that finds it already there skips. This is what collapses parallel tool calls into one sound.
2. **a sound started by Hooktune is still playing.** The receiver records the player's process ID and start time in a state file next to the lock. Both survive a reboot, which is harmless: an old lock is taken over (below) and an old record names a player that is no longer running. A process counts as still playing only if it's alive, isn't a zombie (finished but not yet cleaned up), and is actually one of the known players. That last check protects against the system reusing the process ID for something else.
3. **the last sound started less than `min_gap_ms` ago** (default 250 ms).

The checks run in that order, and the clock is read only once the first two have passed, so a skipped hook never pays for it.

**Watchdog.** Every sound, of every event, is started as a small detached background job: the player, plus a timer that kills the player if it's still running after `max_play_seconds` (default 5). When the player finishes, the job kills the timer. Players normally exit by themselves the moment their file ends; this is only a safety net against one that hangs. The cost, per sound actually played: two extra processes (a bash subshell and `sleep`, about 3 MB together, no CPU while waiting) that live only as long as the sound, all after the receiver has already returned to the agent.

Details that matter:

- **The lock cleans itself up.** It's removed when the receiver exits. If a receiver is killed and leaves the lock behind, the next hook takes it over once it's older than 5 seconds.
- **The time source works on stock macOS.** It uses bash's `EPOCHREALTIME` when available (bash 5, which `#!/usr/bin/env bash` picks up if Homebrew's bash is installed), and otherwise falls back to `perl`, because macOS ships bash 3.2.
- **Skipped sounds aren't logged as played**, so the log shows what you actually heard.

Tests run with bats-core, using a fake player that records each call instead of making a sound. The scenarios to carry over (all passed against the VoiceMode patch):

| Scenario | Expected |
|---|---|
| 24 hooks fired at the same moment | 1 sound |
| Hooks spaced further apart than a sound's length | every one plays |
| Hooks 100 ms apart while a sound plays | the first one only |
| A permission request while a tool sound plays | both play |
| A player stuck for longer than the limit | stopped after `max_play_seconds` |
| A lock left behind by a killed receiver | taken over, then removed |
| bash 3.2 (no `EPOCHREALTIME`) | same results via perl |

---

## 7. Settings and commands

Settings live in `~/.hooktune/config`, a plain `key=value` file. Each setting can be overridden by an environment variable (`HOOKTUNE_VOLUME`, `HOOKTUNE_MIN_GAP_MS` and so on). The defaults live in the script, not the file: install writes a config file only if there isn't one, and install and updates never change it afterwards. Only your own commands do: `hooktune use` and `hooktune config` change one key at a time and leave the rest of the file as it is. A setting added in a later version simply takes its default until you set it.

When reading the file, follow VoiceMode's careful parsing:

- **Last line wins** if a key appears twice.
- **Split only on the first `=`**, so values containing `=` aren't cut short.
- **Strip quotes** around values.

| Setting | Default | Meaning |
|---|---|---|
| `pack` | `birdie` | Active pack |
| `volume` | `0.7,0.4` | A list of volumes from 0 to 1. One is picked at random for each sound (see below) |
| `min_gap_ms` | `250` | Burst guard: minimum gap between tool sounds |
| `max_play_seconds` | `5` | Watchdog limit |
| `mute_duration` | `1h` | How long `hooktune mute` mutes for: `1h`, `2h` or `8h` |
| `ignore_tools` | `converse` | Tools that never make a sound |
| `player` | *(detected)* | Set by install, re-checked by `doctor` |

The config file install writes:

```
pack=birdie
volume=0.7,0.4
min_gap_ms=250
max_play_seconds=5
mute_duration=1h
ignore_tools=converse
player=afplay
```

**Volume variation.** A change in loudness from one sound to the next makes a pack feel alive rather than mechanical. `volume` is always a list, and one value from it is picked at random for each sound:

- `0.7,0.4`: the default. Normal, or clearly quieter.
- `0.6`: one item, so it's always picked. No separate "single value" form is needed.
- `0.7,0.55,0.4`: three clearly different levels.

Two or three steps that you can actually hear apart work better than fine variation, which the ear can't tell from no variation at all. For the same reason there are no ranges, and no mixing of ranges into lists. That would be complexity without an audible benefit.

The rules:

- **An empty list is refused.** `hooktune config volume ""` fails with a message. If the config file is edited by hand and the value is empty or invalid, the receiver uses the default and `doctor` reports it.
- **The volume is picked separately from the take,** so the same take can come out at different levels.
- **The player must support volume.** That covers `afplay`, `paplay` and `ffplay`. `aplay` can't set a volume, and `doctor` says so.

**Silencing.** There are four ways, from broadest to narrowest:

- `hooktune off`: everything, until `hooktune on`. This is the indefinite mute.
- `hooktune mute`: everything, for `1h`, `2h` or `8h`, then sound comes back by itself. The expiry time is kept in `~/.hooktune/muted`, not in the config, which stays yours.
- A `MUTE` file: one cue in one pack (section 4.4).
- `ignore_tools`: particular tools, in every pack.

Commands:

| Command | What it does |
|---|---|
| `hooktune install` | Sets up every supported agent it finds (section 8). Needs `jq` |
| `hooktune uninstall` | Removes Hooktune's hooks from every agent and restores the backups. Needs `jq` |
| `hooktune list` | Lists packs, marking the active one, and any of yours that hides a built-in (`birdie (yours, hides built-in)`) |
| `hooktune use <pack>` | Switches packs |
| `hooktune preview [pack]` | Plays every cue of a pack, with names |
| `hooktune mute [1h\|2h\|8h]` | Mutes for the given time, or for `mute_duration`. Any other value is refused |
| `hooktune unmute` | Unmutes |
| `hooktune off` / `on` | The kill switch (the `off` file) |
| `hooktune config <key> [value]` | Shows or changes a setting, refusing invalid values |
| `hooktune doctor` | Checks the player, the hooks in each agent, the active pack (including file types the player can't play) and the config, reminds you of Codex's trust step, and plays a test sound |
| `hooktune play` | The receiver itself; normally only agents call it |

---

## 8. Installation

### 8.1 One command

```bash
curl -fsSL https://raw.githubusercontent.com/oleprota/hooktune/main/install.sh | sh
```

The script:

1. installs the `hooktune` script into `~/.hooktune/app` and links it into `~/.local/bin`;
2. copies the built-in packs into `~/.hooktune/app/packs/` (see updates below), and writes `~/.hooktune/config` with Birdie as the active pack if there's no config yet;
3. finds the player (section 5.1);
4. runs `hooktune install`, which looks for each supported agent and registers hooks in each one it finds. This step needs `jq` to edit the agents' JSON settings safely; if `jq` is missing, it stops with a message saying how to install it (`brew install jq`, `apt install jq`);
5. plays one Birdie chirp, so you know it works;
6. prints what it changed and how to undo it, and, if Codex was set up, prints its trust step (section 8.3) as a separate, highlighted last step.

To update, run the same command again.

**Updates never wipe a folder.** They add new files and replace changed ones. To remove takes that were renamed or dropped upstream, install keeps a list of the files it shipped (`~/.hooktune/app/shipped`) and deletes only files that were on the old list and aren't on the new one. Anything else in the built-in packs, such as a `MUTE` file you added, stays. A shipped take you edited in place is replaced on update; to change a built-in pack, copy it into `~/.hooktune/packs/`, which install never touches. Install and updates never rewrite the config file (section 7).

### 8.2 Rules for changing an agent's config

- **Back up before changing anything.** Write `settings.json.hooktune-backup` next to the original the first time.
- **Only touch Hooktune's own entries.** Every hook Hooktune adds runs a command starting with `hooktune play`, which is how install and uninstall find their own entries. Other hooks stay exactly as they were.
- **Edit JSON with `jq`**, never with text matching.
- **Safe to run twice.** Running install again updates Hooktune's entries without duplicating them.
- **User level, not project level.** Hooks go into the user's own config, so Hooktune works in every project and never ends up in someone's repo.
- **Never needs elevated permissions.**

### 8.3 Per agent

v1:

| Agent | Where the hooks go | Notes |
|---|---|---|
| **Claude Code** | `~/.claude/settings.json` | Hooks only; no Claude Code plugin (ADR 0001). |
| **Codex** | `~/.codex/hooks.json` | Codex asks you to review and trust new hooks before they run: open `/hooks` in Codex once. The installer says so as a separate step, and `doctor` repeats it (and checks whether the hooks are trusted, if Codex makes that visible). Codex's hook names match Claude Code's. |

Later, one at a time:

| Agent | Where the hooks go | Notes |
|---|---|---|
| **Gemini CLI** | `~/.gemini/settings.json` | Hooks are `BeforeTool` / `AfterTool` plus lifecycle hooks. Gemini waits for hooks to finish, so the instant return matters most here. |
| **Cursor** | `~/.cursor/hooks.json` (`"version": 1`) | Covers the editor agent. Its command-line agent has fired fewer hooks in the past, so check which ones fire. |
| **GitHub Copilot CLI** | `~/.copilot/hooks/hooktune.json` | A file of its own in Copilot's hooks folder, which is cleaner than editing a shared file. Payloads use camelCase (`toolName`). |
| **OpenCode** | `~/.config/opencode/plugins/hooktune.js` | OpenCode uses JavaScript plugins instead of command hooks, so this is a ten-line plugin that starts `hooktune play` without waiting for it. |

Some other agents read these same files: Grok Build reads Claude Code's and Cursor's hook files, and Warp reads Cursor's. They may work with no extra setup, which is worth checking and listing in the README.

---

## 9. Later

- **More agents:** Gemini CLI, Cursor, GitHub Copilot CLI and OpenCode (section 8.3), each checked against its own documentation first.
- **More packs:** Factory, Retro, Sci-fi, Mallet, Water, Office (section 4.6).
- **Quiet hours:** a `quiet_hours` setting, e.g. `22:00-08:00` in local time, crossing midnight.
- **An events filter:** a global setting naming which events play at all.
- **Cues per subagent type:** e.g. `tool-start/agent/<subagent_type>/`, using the subagent type some agents send.
- **Windows:** a PowerShell receiver with the same lookup and guard, playing through `System.Media.SoundPlayer`. Packs are already WAV, which Windows plays natively.
- **Pack sharing:** `hooktune add <git-url>` to install a pack from any repo.
- **Per-project packs:** a `.hooktune` file in a repo naming the pack to use there.
- **A pack-making guide** built on the synth script, for people who want to design their own sounds.
- **Homebrew and npm:** `brew install oleprota/tap/hooktune` from a tap of our own, and `npx hooktune install`. The name `hooktune` is free on npm as of December 2026.
  - Homebrew doesn't let a package change files in the home folder while installing, so `hooktune install` would be a separate step.
  - The npm package must not depend on a `postinstall` script, since many people turn those off.
  - Both package managers replace their own install folder on every upgrade, so the built-in packs and the shipped-files list need to live outside it, keeping the update rules in section 8.1.
- **Agent plugins:** only if a plugin detects an existing install and steps aside, so sounds never play twice (ADR 0001).

---

## 10. Credits and license

Hooktune is MIT licensed. It contains no code from VoiceMode; the ideas taken from it are described in this spec and credited below. The burst guard and the event-level random takes are Hooktune's own, first written as patches to VoiceMode's receiver.

**Suggested README section:**

> ### Thanks
>
> Hooktune grew out of using [VoiceMode](https://github.com/mbailey/voicemode) by Mike Bailey, a voice plugin for Claude Code whose "soundfonts" play sounds on agent hooks. Playing with those sounds is how this project started, and several of its ideas shaped Hooktune: the fast standalone receiver, a hierarchy from tool to event to a last-resort sound, numbered variants picked at random, per-tool muting, and a kill-switch file. Thank you, Mike, for building it in the open.
