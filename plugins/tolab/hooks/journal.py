"""Append one JSON line per tool call to ~/.claude/journal/YYYY-MM.jsonl.

Wired in hooks.json to PostToolUse (ok), PostToolUseFailure (error) and
UserPromptSubmit (a slash command the user typed: it runs no Skill tool call).
Tool inputs and prompt arguments are never written.
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

SLASH = re.compile(r"^/([\w:.-]+)")


def project_of(payload):
    # The transcript sits in ~/.claude/projects/<project>/..., stable even after a `cd`.
    parts = Path(payload.get("transcript_path") or "").parts
    if "projects" in parts and parts.index("projects") + 1 < len(parts):
        return parts[parts.index("projects") + 1]
    return payload.get("cwd", "")


def entry(payload, now):
    event = payload.get("hook_event_name")
    line = {
        "time": now.isoformat(timespec="seconds"),
        "project": project_of(payload),
        "session": payload.get("session_id"),
        "caller": "subagent" if payload.get("agent_id") else "main",
        "agent_type": payload.get("agent_type"),
    }
    if event == "UserPromptSubmit":
        m = SLASH.match(payload.get("prompt", "").lstrip())
        if not m:
            return None
        return {**line, "tool": "Skill", "skill": m.group(1), "trigger": "user", "status": "ok"}
    tool = payload.get("tool_name")
    skill = (payload.get("tool_input") or {}).get("skill") if tool == "Skill" else None
    return {
        **line,
        "tool": tool,
        "skill": skill,
        "trigger": "model",
        "status": "error" if event == "PostToolUseFailure" else "ok",
    }


def append(payload, home, now=None):
    now = now or datetime.now(timezone.utc)
    line = entry(payload, now)
    if line is None:
        return None
    path = Path(home) / ".claude" / "journal" / f"{now:%Y-%m}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")
    return path


if __name__ == "__main__":
    try:
        append(json.load(sys.stdin), Path.home())
    except Exception as e:  # a journal bug must never block the session
        print(f"tolab journal: {e}", file=sys.stderr)
