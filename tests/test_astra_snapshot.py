"""Exercise snapshot boundaries against real Git objects."""
from contextlib import chdir
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".agents/skills/astra/scripts"))
from astra_snapshot import review_patch, run, snapshot, strict_json


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(chdir(folder))
        run("git", "init", "-q")
        run("git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
            "commit", "--allow-empty", "-qm", "base")
        self.head = run("git", "rev-parse", "HEAD")

    def test_ignored_staged_deletion(self):
        Path("feature.py").write_text("pass")
        run("git", "add", "feature.py")
        run("git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
            "commit", "-qm", "feature")
        head = run("git", "rev-parse", "HEAD")
        run("git", "rm", "--cached", "feature.py")
        Path(".gitignore").write_text("feature.py\n")
        run("git", "add", ".gitignore")
        with self.assertRaisesRegex(ValueError, "still present"):
            snapshot(head)
        Path("feature.py").unlink()
        self.assertTrue(snapshot(head))

    def test_nonstandard_constants(self):
        for token in ("NaN", "Infinity", "-Infinity"):
            with self.assertRaisesRegex(ValueError, "Invalid JSON number"):
                strict_json('{"objective_score":100,"other":' + token + '}')

    def test_binary_file_is_rejected(self):
        Path("data.bin").write_bytes(b"a\0b")
        run("git", "add", "data.bin")
        with self.assertRaisesRegex(ValueError, "Binary"):
            review_patch(self.head, snapshot(self.head))

    def test_patch_uses_frozen_tree_and_omits_ignored_files(self):
        Path(".gitignore").write_text("local.txt\n")
        Path("local.txt").write_text("private")
        source = Path("file with spaces.txt")
        source.write_text("first version")
        run("git", "add", ".gitignore", str(source))
        tree = snapshot(self.head)
        source.write_text("second version")
        run("git", "add", str(source))
        patch = review_patch(self.head, tree)
        self.assertIn("first version", patch)
        self.assertNotIn("second version", patch)
        self.assertNotIn("private", patch)
        self.assertNotEqual(snapshot(self.head), tree)

    def test_inline_submodule_configuration(self):
        run("git", "config", "diff.submodule", "diff")
        run("git", "update-index", "--add", "--cacheinfo", f"160000,{self.head},nested")
        tree = run("git", "write-tree")
        with self.assertRaisesRegex(ValueError, "Submodule"):
            review_patch(self.head, tree)

    def test_literal_carriage_returns(self):
        Path(".gitattributes").write_text("literal.txt -text\n")
        Path("literal.txt").write_bytes(b"one\rtwo\r\n")
        run("git", "add", ".gitattributes", "literal.txt")
        patch = review_patch(self.head, snapshot(self.head))
        self.assertIn("+one\rtwo\r\n", patch)

    def test_hidden_index_entries(self):
        path = Path("hidden.txt")
        path.write_text("base")
        run("git", "add", str(path))
        for flag in ("assume-unchanged", "skip-worktree"):
            run("git", "update-index", "--" + flag, str(path))
            path.write_text("hidden edit")
            with self.assertRaisesRegex(ValueError, "Unsupported"):
                snapshot(self.head)
            run("git", "update-index", "--no-" + flag, str(path))
            path.write_text("base")

    def test_attributes_forcing_binary_diff(self):
        Path(".gitattributes").write_text("*.bin diff\n")
        Path("data.bin").write_bytes(b"a\0b")
        run("git", "add", ".gitattributes", "data.bin")
        with self.assertRaisesRegex(ValueError, "Binary"):
            review_patch(self.head, snapshot(self.head))

    def test_lfs_pointer(self):
        Path("asset.dat").write_text("version https://git-lfs.github.com/spec/v1\n"
                                     "oid sha256:" + "a" * 64 + "\nsize 10000\n")
        run("git", "add", "asset.dat")
        with self.assertRaisesRegex(ValueError, "Git LFS"):
            review_patch(self.head, snapshot(self.head))

    def test_file_replaced_by_directory(self):
        path = Path("config")
        path.write_text("old")
        run("git", "add", "config")
        run("git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
            "commit", "-qm", "config")
        head = run("git", "rev-parse", "HEAD")
        path.unlink()
        path.mkdir()
        (path / "settings.py").write_text("pass")
        run("git", "add", "-A")
        self.assertIn("settings.py", review_patch(head, snapshot(head)))

    def test_case_only_rename(self):
        Path("feature.py").write_text("pass")
        run("git", "add", "feature.py")
        run("git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
            "commit", "-qm", "feature")
        head = run("git", "rev-parse", "HEAD")
        run("git", "mv", "feature.py", "temporary.py")
        run("git", "mv", "temporary.py", "Feature.py")
        self.assertIn("Feature.py", review_patch(head, snapshot(head)))

    def test_disabled_filter(self):
        Path(".gitattributes").write_text("*.txt -filter\n")
        Path("plain.txt").write_text("plain")
        run("git", "add", ".gitattributes", "plain.txt")
        self.assertTrue(snapshot(self.head))

    def test_clean_filter(self):
        Path(".gitattributes").write_text("*.py filter=custom\n")
        Path("new.py").write_text("example")
        run("git", "add", ".gitattributes", "new.py")
        with self.assertRaisesRegex(ValueError, "Git filters"):
            snapshot(self.head)

    def test_ambiguous_filter_driver_names(self):
        for driver in ("unset", "unspecified"):
            with self.subTest(driver=driver):
                run("git", "config", f"filter.{driver}.clean", "sed s/original/staged/")
                Path(".gitattributes").write_text(f"*.txt filter={driver}\n")
                path = Path(driver + ".txt")
                path.write_text("original")
                run("git", "add", ".gitattributes", str(path))
                self.assertEqual(run("git", "show", ":" + str(path)), "staged")
                with self.assertRaisesRegex(ValueError, "Git filters"):
                    snapshot(self.head)

    def test_replacements_do_not_change_reviewed_blob(self):
        from subprocess import check_output
        Path("ticket.txt").write_text("real content")
        run("git", "add", "ticket.txt")
        blob = run("git", "rev-parse", ":ticket.txt")
        replacement = run("git", "hash-object", "-w", "--stdin", input=b"other text")
        run("git", "replace", blob, replacement)
        self.assertEqual(check_output(["git", "cat-file", "blob", blob], timeout=10), b"other text")
        patch = review_patch(self.head, snapshot(self.head))
        self.assertIn("+real content", patch)
        self.assertNotIn("other text", patch)
