"""Drive the Scout MCP server over stdio against a mock llama-server."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import unittest
import uuid

SCRIPT = Path(__file__).resolve().parents[1] / "plugins/tolab/mcp/scout.py"
sys.path.insert(0, str(SCRIPT.parent))
import scout


class Mock(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.server.log.append(("GET", self.path, None, self.headers.get("Authorization")))
        self.reply(200, {"status": "ok"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.log.append(("POST", self.path, body, self.headers.get("Authorization")))
        plan = self.server.plan
        if self.path == "/tokenize":
            if plan.get("tokens") is None:
                self.reply(404, {})
            else:
                self.reply(200, {"tokens": [0] * plan["tokens"]})
        elif self.path == "/v1/chat/completions/control":
            self.server.control.set()
            self.reply(200, {})
        elif self.path == "/v1/chat/completions":
            if plan.get("status", 200) != 200:
                self.reply(plan["status"], {"error": "mock"})
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for reasoning in plan.get("reasoning", []):
                self.event({"reasoning_content": reasoning})
            if plan.get("reasoning"):
                self.server.control.wait(5)
            for piece in plan.get("content", []):
                self.event({"content": piece})
            self.event({}, plan.get("finish", "stop"))
            self.wfile.write(b"data: [DONE]\n\n")
        else:
            self.reply(404, {})

    def event(self, delta, finish=None):
        chunk = {"id": "chatcmpl-mock", "choices": [{"delta": delta, "finish_reason": finish}]}
        self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        self.wfile.flush()


class ScoutTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        src = self.root / "src"
        src.mkdir()
        (src / "a.rs").write_text("fn main() {\n    write_ctrl1(0x42);\n}\nfn write_ctrl1(v: u8) {}\n// end\n")
        (src / "b.rs").write_text("fn helper() {}\n")
        (src / "notes.txt").write_text("not code\n")
        (src / "target").mkdir()
        (src / "target" / "gen.rs").write_text("fn generated() {}\n")
        (src / ".env").write_text("TOKEN=x\n")
        (self.root / "big.log").write_text("line of a long log file\n" * 4000)

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Mock)
        self.http.log, self.http.plan, self.http.control = [], {}, threading.Event()
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.http.shutdown)
        self.env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.root),
                        SCOUT_BASE_URL=f"http://127.0.0.1:{self.http.server_port}/v1",
                        SCOUT_MUTEX=uuid.uuid4().hex, SCOUT_TIMEOUT="20",
                        LOCAL_LLM_KEY="offline-placeholder")
        self.env.pop("SCOUT_CONTEXT_TOKENS", None)
        self.env.pop("SCOUT_THINK_BUDGET", None)

    def session(self, *messages):
        lines = "".join(json.dumps(m) + "\n" for m in messages)
        result = subprocess.run([sys.executable, str(SCRIPT)], input=lines, env=self.env, cwd=self.root,
                                capture_output=True, encoding="utf-8", timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        return [json.loads(line) for line in result.stdout.splitlines()]

    def call(self, **arguments):
        job = {"paths": ["src/a.rs"], "question": "Which functions write the CTRL1 register, and with which values?",
               "output": "bullets"}
        job.update(arguments)
        reply = self.session({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                              "params": {"name": "read", "arguments": job}})[0]
        result = reply["result"]
        return result["content"][0]["text"], result["isError"]

    def completion(self):
        posts = [entry for entry in self.http.log if entry[1] == "/v1/chat/completions"]
        self.assertEqual(len(posts), 1)
        return posts[0][2]

    def test_handshake_and_listing(self):
        replies = self.session(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "ping"},
            {"jsonrpc": "2.0", "id": 4, "method": "resources/list"})
        self.assertEqual([r["id"] for r in replies], [1, 2, 3, 4])
        self.assertEqual(replies[0]["result"]["protocolVersion"], "2025-06-18")
        tool = replies[1]["result"]["tools"][0]
        self.assertEqual(tool["name"], "read")
        self.assertEqual(set(tool["inputSchema"]["required"]), {"paths", "question", "output"})
        self.assertEqual(replies[3]["error"]["code"], -32601)

    def test_bullets_with_numbered_lines_and_thinking_off(self):
        self.http.plan = {"tokens": 300, "content": ["- main writes 0x42 ", "(src/a.rs:2)"]}
        text, failed = self.call()
        self.assertFalse(failed, text)
        self.assertTrue(text.startswith("- main writes 0x42 (src/a.rs:2)"))
        self.assertIn("All 1 ref(s) point inside", text)
        payload = self.completion()
        self.assertTrue(payload["stream"])
        self.assertEqual(payload["reasoning_effort"], "none")
        self.assertEqual(payload["chat_template_kwargs"], {"enable_thinking": False})
        self.assertNotIn("reasoning_control", payload)
        system, user = payload["messages"][0]["content"], payload["messages"][1]["content"]
        self.assertIn("You are Scout", system)
        self.assertIn("at most 8 lines", system)
        self.assertIn("--- src/a.rs (lines 1-5 of 5) ---", user)
        self.assertIn("2|     write_ctrl1(0x42);", user)
        self.assertTrue(all(entry[3] == "Bearer offline-placeholder" for entry in self.http.log))

    def test_line_range_and_bad_refs(self):
        self.http.plan = {"tokens": 100, "content": ["- write_ctrl1 defined (src/a.rs:4)"]}
        text, failed = self.call(paths=["src/a.rs:2-3"])
        self.assertFalse(failed, text)
        self.assertIn("1 ref(s) point outside the lines sent: src/a.rs:4", text)
        user = self.completion()["messages"][1]["content"]
        self.assertIn("(lines 2-3 of 5)", user)
        self.assertNotIn("4| fn write_ctrl1", user)

    def test_no_refs_and_not_found(self):
        self.http.plan = {"tokens": 100, "content": ["main writes it"]}
        self.assertIn("cited no path:line refs", self.call()[0])
        self.http.log.clear()
        self.http.plan = {"tokens": 100, "content": ["NOT_FOUND\nNo CTRL1 writes."]}
        self.assertIn("found no answer", self.call()[0])

    def test_rejects_vague_and_judgment_jobs(self):
        for question in ("Summarize this file for me please", "Explain the code",
                         "Is this code correct and safe to ship to users?",
                         "Which approach is better for the parser here?", "too short"):
            text, failed = self.call(question=question)
            self.assertTrue(failed)
            self.assertTrue(text.startswith("VAGUE_JOB"), text)
        text, failed = self.call(output="table")
        self.assertTrue(failed and "needs columns" in text)
        self.assertEqual(self.http.log, [])

    def test_folders_need_include_and_skip_noise(self):
        text, failed = self.call(paths=["src"])
        self.assertTrue(failed and "include globs" in text)
        self.http.plan = {"tokens": 100, "content": ["- helper (src/b.rs:1)"]}
        text, failed = self.call(paths=["src"], include=["*.rs"], output="table", columns=["function"])
        self.assertFalse(failed, text)
        payload = self.completion()
        user = payload["messages"][1]["content"]
        self.assertIn("--- src/a.rs", user)
        self.assertIn("--- src/b.rs", user)
        self.assertNotIn("gen.rs", user)
        self.assertNotIn("TOKEN", user)
        self.assertNotIn("notes.txt", user)
        self.assertIn("First row exactly: function\tref", payload["messages"][0]["content"])

    def test_refuses_secrets_missing_and_binary(self):
        self.assertTrue(self.call(paths=["src/.env"])[0].startswith("REFUSED"))
        self.assertTrue(self.call(paths=["src/missing.rs"])[0].startswith("NOT_FOUND"))
        (self.root / "blob.bin").write_bytes(b"\x00\x01\x02")
        self.assertTrue(self.call(paths=["blob.bin"])[0].startswith("REFUSED"))
        self.assertEqual(self.http.log, [])

    def test_too_large_is_refused_not_chunked(self):
        self.env["SCOUT_CONTEXT_TOKENS"] = "4000"
        text, failed = self.call(paths=["big.log"])
        self.assertTrue(failed)
        self.assertTrue(text.startswith("TOO_LARGE"), text)
        self.assertIn("big.log", text)
        self.assertEqual(self.http.log, [])
        self.http.plan = {"tokens": 3800}
        text, failed = self.call(paths=["src/a.rs"])
        self.assertTrue(failed and text.startswith("TOO_LARGE"), text)
        self.assertNotIn("/v1/chat/completions", [entry[1] for entry in self.http.log])

    def test_estimates_tokens_without_tokenize(self):
        self.http.plan = {"tokens": None, "content": ["- main (src/a.rs:2)"]}
        text, failed = self.call()
        self.assertFalse(failed, text)

    def test_thinking_is_capped(self):
        self.env["SCOUT_THINK_BUDGET"] = "3"
        self.http.plan = {"tokens": 100, "reasoning": ["a", "b", "c", "d"], "content": ["- main (src/a.rs:2)"]}
        text, failed = self.call(thinking=True)
        self.assertFalse(failed, text)
        self.assertIn("so Scout cut it short", text)
        payload = self.completion()
        self.assertTrue(payload["reasoning_control"])
        self.assertEqual(payload["chat_template_kwargs"], {"enable_thinking": True})
        control = [entry[2] for entry in self.http.log if entry[1].endswith("/control")]
        self.assertEqual(control[0]["action"], "reasoning_end")
        self.assertEqual(control[0]["id"], "chatcmpl-mock")

    def test_strips_think_tags_and_flags_truncation(self):
        self.http.plan = {"tokens": 100, "content": ["<think>hmm</think>", "- main (src/a.rs:2)"],
                          "finish": "length"}
        text, failed = self.call()
        self.assertFalse(failed, text)
        self.assertNotIn("hmm", text)
        self.assertIn("output limit", text)

    def test_unavailable_and_auth(self):
        self.http.plan = {"tokens": 100, "status": 401}
        text, failed = self.call()
        self.assertTrue(failed and "LOCAL_LLM_KEY" in text)
        self.assertNotIn("offline-placeholder", text)
        self.env["SCOUT_BASE_URL"] = "http://127.0.0.1:9/v1"
        text, failed = self.call()
        self.assertTrue(failed and text.startswith("SCOUT_UNAVAILABLE"), text)

    def test_rejects_non_http_base_url(self):
        self.env["SCOUT_BASE_URL"] = "file:///etc"
        result = subprocess.run([sys.executable, str(SCRIPT)], input="", env=self.env, cwd=self.root,
                                capture_output=True, encoding="utf-8", timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SCOUT_BASE_URL", result.stderr)

    def test_busy_while_another_local_job_runs(self):
        os.environ["SCOUT_MUTEX"] = self.env["SCOUT_MUTEX"]
        self.addCleanup(os.environ.pop, "SCOUT_MUTEX", None)
        with scout.Gate():
            text, failed = self.call()
        self.assertTrue(failed and text.startswith("SCOUT_BUSY"), text)
        self.assertEqual(self.http.log, [])
        self.http.plan = {"tokens": 100, "content": ["- main (src/a.rs:2)"]}
        self.assertFalse(self.call()[1])


if __name__ == "__main__":
    unittest.main()
