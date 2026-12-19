"""PostToolUse hook: flag Rust unsafe blocks with a missing or possibly stale SAFETY comment.

Missing: an `unsafe {` block or `unsafe impl` in the edited file has no `// SAFETY:` comment
on its line or in the comments directly above it. Stale: the edit changed code with `unsafe`
in it but not a SAFETY comment. Either one exits 2 so the agent sees the message.
"""
import json
import re
import sys
from pathlib import Path

UNSAFE = re.compile(r"\bunsafe\s*(\{|impl\b)")
SKIPPED_ABOVE = re.compile(r"^\s*(//|#\[|$)")


def code_part(line):
    return line.split("//", 1)[0]


def has_safety_comment(lines, index):
    if "SAFETY:" in lines[index]:
        return True
    for line in reversed(lines[:index]):
        if not SKIPPED_ABOVE.match(line):
            return False
        if "SAFETY:" in line:
            return True
    return False


def missing(text):
    lines = text.splitlines()
    return [i + 1 for i, line in enumerate(lines)
            if UNSAFE.search(code_part(line)) and not has_safety_comment(lines, i)]


def changed_texts(tool_input):
    edits = tool_input.get("edits") or [tool_input]
    return [part for e in edits for part in (e.get("old_string", ""), e.get("new_string", ""))]


def messages(payload):
    tool_input = payload.get("tool_input") or {}
    path = tool_input.get("file_path", "")
    if not path.endswith(".rs") or not Path(path).is_file():
        return []
    out = [f"{path}:{n}: unsafe without a // SAFETY: comment"
           for n in missing(Path(path).read_text(encoding="utf-8", errors="replace"))]
    texts = changed_texts(tool_input)
    if any(re.search(r"\bunsafe\b", t) for t in texts) and not any("SAFETY:" in t for t in texts):
        out.append(f"{path}: this edit touched unsafe code; check its SAFETY comment is still accurate")
    return out


def main():
    found = messages(json.load(sys.stdin))
    if found:
        print("\n".join(found), file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
