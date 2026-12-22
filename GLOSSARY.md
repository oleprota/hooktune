# Hooktune

Plays short sounds while a coding agent works, driven by the agent's hooks.

## Language

**Pack**:
A theme: a complete set of sounds, one folder.
_Avoid_: Soundfont, theme, sound set

**Hook**:
An agent's own raw event, named its own way (`PreToolUse`, `BeforeTool`).
_Avoid_: Trigger

**Event**:
Hooktune's agent-neutral name for what happened (`tool-start`, `permission`); every hook maps to one event.
_Avoid_: Cue name, hook type

**Cue**:
A folder of takes that fires for one event, optionally narrowed to one tool. An **event cue** covers the whole event (`tool-start/`); a **tool cue** covers one tool or tool family within it (`tool-start/shell/`).
_Avoid_: Sound set, toolset

**Tool family**:
An agent-neutral group of tools (`shell`, `edit`, `mcp`), so one tool cue works in every agent.
_Avoid_: Tool category, tool type

**Take**:
One sound file inside a cue; one take is picked at random each time the cue fires.
_Avoid_: Variant, sample

**Twin**:
A take re-pitched from another take: `_low` (−5 semitones) or `_high` (+3 semitones). It is numbered right after its original (`01_x`, `02_x_low`, `03_x_high`) unless one was cut, and plays like any other take.
_Avoid_: Variant, copy

**Default**:
The last-resort sound in a folder, used only when it holds no numbered takes.
_Avoid_: Fallback
