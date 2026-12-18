# Install as a standalone tool, not as agent plugins

Hooktune installs itself (curl now, maybe brew/npm later), and `hooktune install` writes its hooks into each agent's user-level config. It does not ship as a Claude Code plugin or any other agent's plugin. One mechanism covers every agent. Packs and `MUTE` files live in a stable folder that updates never wipe. Some agents (Cursor, Copilot CLI) can't ship hooks in a plugin at all. Shipping both a plugin and settings hooks would make every sound play twice.

A plugin can still be added later, as long as it detects an existing install and steps aside.
