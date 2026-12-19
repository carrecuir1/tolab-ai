---
name: tool-scout
description: At the start of a project, find tools and skills that already exist for it and suggest the useful ones. Reads what is installed and the tolab-ai tool lists. Used by start-project after the kickoff questions.
---

# Tool scout

Suggest at most 5 tools for this project, each with one line on why it helps here. Skip anything that wouldn't change how the project gets built.

## Sources, in order

1. **Installed now**: `claude plugin list --json`, and the skill folders in `~/.claude/skills/` and the project's `.claude/skills/`.
2. **tolab-ai's lists**: the tools table in its `README.md` and `third-party/README.md`, including its **Proposed** table of tools kept for future projects. Match each proposed tool's "Fits" column against this project. Find the clone with `claude plugin marketplace list`: the `tolab-ai` marketplace points to it.
3. **The user's project board**, only if this session has a tool that reads it. Claude Code on its own can't open a claude.ai page, so if you can't read it, say so and ask the user to paste the tool cards they want considered.

Don't search the web for new tools unless the user asks.

## Output

For each suggestion: name, installed, not installed or proposed, and why it helps this project. For anything not installed, say it needs the `skill-vetter` skill before install, and give its install line from tolab-ai's lists if it has one. Never install anything yourself.
