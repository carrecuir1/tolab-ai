import tempfile
import unittest
from pathlib import Path

from safety_guard import messages, missing


class MissingTest(unittest.TestCase):
    def test_comment_above(self):
        self.assertEqual(missing("// SAFETY: p is valid.\nlet x = unsafe { *p };\n"), [])

    def test_comment_above_attribute(self):
        self.assertEqual(missing("// SAFETY: Send is fine here.\n#[allow(x)]\nunsafe impl Send for T {}\n"), [])

    def test_inline_comment(self):
        self.assertEqual(missing("let x = unsafe { *p }; // SAFETY: p is valid.\n"), [])

    def test_missing(self):
        self.assertEqual(missing("fn f() {\n    let x = unsafe { *p };\n}\n"), [2])

    def test_code_between_breaks_link(self):
        self.assertEqual(missing("// SAFETY: old.\nlet y = 1;\nlet x = unsafe { *p };\n"), [3])

    def test_unsafe_fn_and_comments_ignored(self):
        self.assertEqual(missing("/// # Safety\nunsafe fn f() {}\n// unsafe { here }\n"), [])


class MessagesTest(unittest.TestCase):
    def run_edit(self, content, tool_input):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "lib.rs")
            path.write_text(content, encoding="utf-8")
            return messages({"tool_input": {"file_path": str(path), **tool_input}})

    def test_clean_edit(self):
        out = self.run_edit("// SAFETY: ok.\nlet x = unsafe { *p };\n",
                            {"old_string": "let y = 1;", "new_string": "let y = 2;"})
        self.assertEqual(out, [])

    def test_stale_when_unsafe_changed_without_comment(self):
        out = self.run_edit("// SAFETY: ok.\nlet x = unsafe { *q };\n",
                            {"old_string": "unsafe { *p }", "new_string": "unsafe { *q }"})
        self.assertEqual(len(out), 1)
        self.assertIn("still accurate", out[0])

    def test_comment_updated_with_code(self):
        out = self.run_edit("// SAFETY: q is valid.\nlet x = unsafe { *q };\n",
                            {"old_string": "// SAFETY: p is valid.\nlet x = unsafe { *p };",
                             "new_string": "// SAFETY: q is valid.\nlet x = unsafe { *q };"})
        self.assertEqual(out, [])

    def test_multi_edit_and_missing(self):
        out = self.run_edit("let x = unsafe { *p };\n",
                            {"edits": [{"old_string": "a", "new_string": "let x = unsafe { *p };"}]})
        self.assertEqual(len(out), 2)

    def test_non_rust_ignored(self):
        self.assertEqual(messages({"tool_input": {"file_path": "a.py", "new_string": "unsafe {"}}), [])


if __name__ == "__main__":
    unittest.main()
