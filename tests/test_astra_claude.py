import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".agents/skills/astra/scripts"))
import astra_claude as worker


class DelegationTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(worker, "find_cli", return_value="claude.exe"))
        self.cli = self.enterContext(patch.object(subprocess, "run"))
        self.auth = dict(loggedIn=True, authMethod="claude.ai", subscriptionType="pro",
                         apiProvider="firstParty")
        self.enterContext(patch("builtins.print"))

    def response(self, payload, status=0):
        return subprocess.CompletedProcess([], status, stdout=json.dumps(payload))

    def draft(self, model="opus", kind="implementation", guard="credits-off", task="Write a pure function"):
        return worker.delegate(model, kind, guard, task)

    def test_models_and_isolation(self):
        isolated = dict(worker.os.environ, ANTHROPIC_API_KEY="test", ANTHROPIC_BASE_URL="test",
                        CLAUDE_CODE_OAUTH_TOKEN="test", LOCAL_LLM_KEY="test")
        with patch.object(worker.os, "environ", isolated):
            for alias, name in worker.MODELS.items():
                result = dict(type="result", subtype="success", is_error=False, result="draft", modelUsage={name: {"provider": "firstParty", "canonicalModel": name}})
                self.cli.side_effect = [self.response(self.auth), self.response(result)]
                self.assertEqual(self.draft(alias), "draft")
                command = self.cli.call_args.args[0]
                options = self.cli.call_args.kwargs
                self.assertEqual(command[command.index("--model") + 1], name)
                self.assertEqual(command[command.index("--tools") + 1], "")
                self.assertIn("--strict-mcp-config", command)
                self.assertNotIn("--fallback-model", command)
                for key in ("ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL",
                            "CLAUDE_CODE_OAUTH_TOKEN", "LOCAL_LLM_KEY"):
                    self.assertNotIn(key, options["env"])
                self.assertNotIn("Write a pure function", command)
                self.assertNotEqual(Path(options["cwd"]), Path.cwd())

    def test_policy_blocks_before_login(self):
        for args in (dict(model="fable"), dict(model="claude-fable-5-2"), dict(guard=None),
                     dict(kind="review"), dict(task="Debug the failing test"),
                     dict(task="Review code"), dict(task="Assess the risks of this change"),
                     dict(task="Fix the failing test"), dict(task="Fix this off-by-one error"), dict(task="")):
            with self.assertRaises(ValueError):
                self.draft(**args)
        self.cli.assert_not_called()

    def test_document_debug_flag(self):
        model = worker.MODELS["opus"]
        usage = {model: {"provider": "firstParty", "canonicalModel": model}}
        self.cli.side_effect = [self.response(self.auth), self.response(dict(type="result", subtype="success", is_error=False, result="draft", modelUsage=usage))]
        self.assertEqual(self.draft(kind="documentation", task="Write documentation for the debug flag"), "draft")

    def test_opus_debug_uses_high_effort(self):
        usage = {"claude-opus-5-6": {"provider": "firstParty", "canonicalModel": "claude-opus-5-6"}}
        self.cli.side_effect = [self.response(self.auth), self.response(dict(type="result", subtype="success", is_error=False, result="draft", modelUsage=usage))]
        self.draft(kind="debug", task="Diagnose a failing test")
        args = self.cli.call_args.args[0]
        self.assertEqual(args[args.index("--effort") + 1], "high")

    def test_other_models_cannot_debug_or_review(self):
        for model in ("sonnet", "haiku"):
            with self.assertRaises(ValueError):
                self.draft(model=model, kind="debug")
        with self.assertRaises(ValueError):
            self.draft(kind="debug", task="Review this patch")
        self.cli.assert_not_called()

    def test_non_code_self_check(self):
        self.assertIn("non-code", worker.task_policy("sonnet", "self-check", "Check this draft against the brief"))

    def test_reject_unverified_auth(self):
        for override in (dict(loggedIn=False), dict(authMethod="api_key"),
                         dict(apiKeySource="helper"), dict(apiProvider="other"),
                         dict(subscriptionType=None)):
            self.cli.reset_mock()
            self.cli.return_value = self.response({**self.auth, **override})
            with self.assertRaisesRegex(ValueError, "not verified"):
                self.draft()
            self.cli.assert_called_once()

    def test_invalid_envelope(self):
        base = dict(type="result", subtype="success", result="draft",
                    modelUsage={"model": dict(provider="firstParty", canonicalModel="model")})
        for extra in ({}, {"is_error": 0}, {"is_error": "false"}, {"is_error": None},
                      {"is_error": False, "subtype": "error"}, {"is_error": False, "type": "other"}):
            with self.assertRaisesRegex(ValueError, "envelope"):
                worker.verified_draft(base | extra, "model")

    def test_stop_without_retry(self):
        for outcome in (self.response(dict(is_error=True, result="quota"), 1),
                        self.response(dict(type="result", subtype="success", is_error=False, result="draft", modelUsage={"other": {}})),
                        self.response(dict(type="result", subtype="success", is_error=False, result="draft", modelUsage={})),
                        subprocess.TimeoutExpired("claude", 300)):
            self.cli.reset_mock()
            self.cli.side_effect = [self.response(self.auth), outcome]
            with self.assertRaises(ValueError):
                self.draft(guard="empty-no-reload")
            self.assertEqual(self.cli.call_count, 2)
