import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from journal import append

NOW = datetime(2026, 12, 4, 10, 0, tzinfo=timezone.utc)
BASE = {
    "session_id": "s1",
    "transcript_path": "/home/u/.claude/projects/my-proj/s1.jsonl",
    "cwd": "/repo",
}


def run(payload):
    with tempfile.TemporaryDirectory() as home:
        path = append({**BASE, **payload}, home, NOW)
        if path is None:
            return None
        lines = Path(path).read_text(encoding="utf-8").splitlines()
        assert Path(path).name == "2026-12.jsonl"
        assert len(lines) == 1
        return lines[0]


class JournalTest(unittest.TestCase):
    def test_main_session_call(self):
        raw = run({"hook_event_name": "PostToolUse", "tool_name": "Bash",
                   "tool_input": {"command": "echo SECRET_TOKEN"}, "tool_response": "SECRET_TOKEN"})
        self.assertNotIn("SECRET_TOKEN", raw)
        self.assertEqual(json.loads(raw), {
            "time": "2026-12-04T10:00:00+00:00", "project": "my-proj", "session": "s1",
            "caller": "main", "agent_type": None, "tool": "Bash", "skill": None,
            "trigger": "model", "status": "ok"})

    def test_subagent_call_carries_agent_type(self):
        line = json.loads(run({"hook_event_name": "PostToolUse", "tool_name": "Read",
                               "agent_id": "a1", "agent_type": "Explore",
                               "transcript_path": "/h/.claude/projects/my-proj/s1/subagents/agent-a1.jsonl"}))
        self.assertEqual((line["caller"], line["agent_type"], line["project"]), ("subagent", "Explore", "my-proj"))

    def test_failure_is_error(self):
        line = json.loads(run({"hook_event_name": "PostToolUseFailure", "tool_name": "Bash", "error": "boom"}))
        self.assertEqual(line["status"], "error")

    def test_model_chosen_skill(self):
        raw = run({"hook_event_name": "PostToolUse", "tool_name": "Skill",
                   "tool_input": {"skill": "tdd", "args": "PRIVATE"}})
        self.assertNotIn("PRIVATE", raw)
        line = json.loads(raw)
        self.assertEqual((line["skill"], line["trigger"]), ("tdd", "model"))

    def test_user_typed_slash_command(self):
        raw = run({"hook_event_name": "UserPromptSubmit", "prompt": "/mattpocock-skills:tdd PRIVATE args"})
        self.assertNotIn("PRIVATE", raw)
        line = json.loads(raw)
        self.assertEqual((line["tool"], line["skill"], line["trigger"]), ("Skill", "mattpocock-skills:tdd", "user"))

    def test_plain_prompt_writes_nothing(self):
        self.assertIsNone(run({"hook_event_name": "UserPromptSubmit", "prompt": "fix the bug in /src"}))


if __name__ == "__main__":
    unittest.main()
