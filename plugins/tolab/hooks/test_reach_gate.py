import json
import subprocess
import sys
import unittest
from pathlib import Path

from reach_gate import decide

PASSES = [
    "agent-reach",
    "agent-reach --help",
    "agent-reach channels reddit",
    "agent-reach doctor --text",
    'agent-reach web search "cats & dogs"',
    "agent-reach -v youtube subtitle https://youtu.be/jNQXAC9IVRw",
    "agent-reach github read yt-dlp/yt-dlp",
    "agent-reach read https://example.com/reddit.com",
    "agent-reach read https://notreddit.com/a",
    "agent-reach read https://www.reddit.com/r/rust/ --backend public-web",
    "agent-reach reddit search rust --backend=public-web",
]
ASKS = [
    "agent-reach reddit search rust",
    "agent-reach read https://www.reddit.com/r/rust/",
    "agent-reach read old.reddit.com/r/rust",
    "agent-reach read https://REDDIT.com./r/rust",
    'agent-reach read "https://x.com/a/status/1"',
    'agent-reach read "$URL"',
    "agent-reach add reddit",
    "agent-reach add reddit --backend public-web",
    "agent-reach login twitter --import-existing",
    "agent-reach browser setup",
    "agent-reach setup",
    "agent-reach update",
    "agent-reach skill link ~/.codex/skills",
    "agent-reach configure proxy http://a",
    "agent-reach bilibili subtitle BV1GJ411x7h7",
    "agent-reach newchannel search x",
    "cd /tmp && agent-reach web search x; agent-reach add reddit",
    "timeout 60 agent-reach add reddit",
    'echo "$(agent-reach login reddit)"',
    r'& "C:\Users\me\.local\bin\agent-reach.exe" add reddit',
    "~/.local/bin/Agent-Reach add reddit",
]
IGNORED = [
    "ls -la",
    "cd ~/src/agent-reach",
    "rg agent-reach docs",
    "git clone https://github.com/Panniantong/Agent-Reach up",
    "my-agent-reach add reddit",
]


def run(command):
    return decide({"tool_input": {"command": command}})


class DecideTest(unittest.TestCase):
    def test_no_login_reads_pass_with_reminder(self):
        for command in PASSES:
            with self.subTest(command):
                output = run(command)["hookSpecificOutput"]
                self.assertNotIn("permissionDecision", output)
                self.assertIn("written by strangers", output["additionalContext"])

    def test_everything_else_asks(self):
        for command in ASKS:
            with self.subTest(command):
                self.assertEqual(run(command)["hookSpecificOutput"]["permissionDecision"], "ask")

    def test_other_commands_ignored(self):
        for command in IGNORED:
            with self.subTest(command):
                self.assertIsNone(run(command))


class WiringTest(unittest.TestCase):
    def test_script_prints_the_decision(self):
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "agent-reach add reddit"}})
        result = subprocess.run([sys.executable, Path(__file__).with_name("reach_gate.py")],
                                input=payload, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"], "ask")

    def test_hook_covers_both_shells(self):
        hooks = json.loads(Path(__file__).with_name("hooks.json").read_text(encoding="utf-8"))["hooks"]
        rules = {hook["if"] for entry in hooks["PreToolUse"] for hook in entry["hooks"]}
        self.assertEqual(rules, {"Bash(*agent-reach*)", "PowerShell(*agent-reach*)"})


if __name__ == "__main__":
    unittest.main()
