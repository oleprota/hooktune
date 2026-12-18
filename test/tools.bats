load helper
setup() { setup_env; fake_player afplay; export HOOKTUNE_MIN_GAP_MS=0; }

pack() { touch_files "$USERPACKS/birdie/$1" "${@:2}"; }
# tp <json> [hook]
tp() { echo "$1" | ht play --agent claude --hook "${2:-PreToolUse}"; }
# played <path-suffix>: that take played
played() { wait_played; grep -q "$1 " "$PLAYLOG"; }
# silent: nothing plays
silent() { sleep 0.5; [ ! -s "$PLAYLOG" ]; }

@test "tool name from tool_name, toolName or tool" {
  pack tool-start/shell 01.wav
  tp '{"tool_name":"Bash"}'; played tool-start/shell/01.wav
  : > "$PLAYLOG"; tp '{"toolName":"Bash"}'; played tool-start/shell/01.wav
  : > "$PLAYLOG"; tp '{"x":1, "tool" : "Bash"}'; played tool-start/shell/01.wav
}

@test "exact tool cue beats family; family beats event cue" {
  pack tool-start 01.wav; pack tool-start/shell 01.wav; pack tool-start/bash 01.wav
  tp '{"tool_name":"Bash"}'; played tool-start/bash/01.wav
  rm -r "$USERPACKS/birdie/tool-start/bash"; : > "$PLAYLOG"
  tp '{"tool_name":"Bash"}'; played tool-start/shell/01.wav
  rm -r "$USERPACKS/birdie/tool-start/shell"; : > "$PLAYLOG"
  tp '{"tool_name":"Bash"}'; played tool-start/01.wav
}

@test "family table covers Claude Code and Codex names; unknown tool falls to event cue" {
  pack tool-start/edit 01.wav; pack tool-start/shell 01.wav; pack tool-start 02.wav
  tp '{"tool_name":"apply_patch"}'; played tool-start/edit/01.wav
  : > "$PLAYLOG"; tp '{"tool_name":"MultiEdit"}'; played tool-start/edit/01.wav
  : > "$PLAYLOG"; tp '{"tool_name":"local_shell"}'; played tool-start/shell/01.wav
  : > "$PLAYLOG"; tp '{"tool_name":"Frobnicate"}'; played tool-start/02.wav
}

@test "MCP names split into server and tool, most specific first" {
  pack tool-start/mcp 01.wav
  tp '{"tool_name":"mcp__github__create_issue"}'; played tool-start/mcp/01.wav
  pack tool-start/mcp/github 01.wav; : > "$PLAYLOG"
  tp '{"tool_name":"mcp__github__create_issue"}'; played tool-start/mcp/github/01.wav
  pack tool-start/mcp/github/create_issue 01.wav; : > "$PLAYLOG"
  tp '{"tool_name":"mcp__github__create_issue"}'; played tool-start/mcp/github/create_issue/01.wav
  : > "$PLAYLOG"; tp '{"tool_name":"mcp__github__other"}'; played tool-start/mcp/github/01.wav
}

@test "MCP tool never falls to the exact or family cue" {
  pack tool-start 02.wav; pack tool-start/mcp__x__y 01.wav
  tp '{"tool_name":"mcp__x__y"}'; played tool-start/02.wav
}

@test "non-tool events skip tool steps" {
  pack stop 01.wav; pack stop/shell 01.wav
  tp '{"tool_name":"Bash"}' Stop; played stop/01.wav
}

@test "pack folder is the last resort" {
  touch_files "$USERPACKS/birdie" default.wav
  tp '{"tool_name":"Bash"}'; played birdie/default.wav
}

@test "MUTE in a tool cue silences, no fall-through" {
  pack tool-start 01.wav; pack tool-start/shell MUTE
  tp '{"tool_name":"Bash"}'; silent
}

@test "MUTE beats takes in the same folder" {
  pack tool-start/shell 01.wav MUTE
  touch_files "$USERPACKS/birdie" default.wav
  tp '{"tool_name":"Bash"}'; silent
}

@test "MUTE in the event cue and in the pack folder" {
  pack tool-start MUTE; touch_files "$USERPACKS/birdie" default.wav
  tp '{"tool_name":"Bash"}'; silent
  rm "$USERPACKS/birdie/tool-start/MUTE"
  : > "$USERPACKS/birdie/MUTE"
  tp '{"tool_name":"Bash"}'; silent
}

@test "MUTE in an MCP cue" {
  pack tool-start 01.wav; pack tool-start/mcp/github MUTE
  tp '{"tool_name":"mcp__github__x"}'; silent
}

@test "ignore_tools default skips converse, bare or MCP" {
  pack tool-start 01.wav
  tp '{"tool_name":"mcp__voicemode__converse"}'; silent
  tp '{"tool_name":"converse"}'; silent
  tp '{"tool_name":"Bash"}'; played tool-start/01.wav
}

@test "ignore_tools is configurable, comma list, case-insensitive" {
  pack tool-start 01.wav
  export HOOKTUNE_IGNORE_TOOLS=bash,read
  tp '{"tool_name":"Bash"}'; silent
  tp '{"tool_name":"Read"}'; silent
  tp '{"tool_name":"Write"}'; played tool-start/01.wav
}

@test "unsafe tool names cannot escape the pack" {
  pack tool-start 01.wav; touch_files "$USERPACKS/birdie" 01.wav
  tp '{"tool_name":"../x"}'; played tool-start/01.wav
}

@test "dot segments in an MCP name cannot walk up the pack" {
  pack tool-start 01.wav; touch_files "$USERPACKS/birdie" default.wav
  tp '{"tool_name":"mcp__..__.."}'; played tool-start/01.wav
}

@test "ignore_tools matches the whole MCP tool part" {
  pack tool-start 01.wav
  export HOOKTUNE_IGNORE_TOOLS=a__b
  tp '{"tool_name":"mcp__srv__a__b"}'; silent
  export HOOKTUNE_IGNORE_TOOLS=b
  tp '{"tool_name":"mcp__srv__a__b"}'; played tool-start/01.wav
}
