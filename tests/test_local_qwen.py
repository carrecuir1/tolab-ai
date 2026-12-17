"""Exercise Windows PowerShell without contacting a model or reading a real key."""
import os
from pathlib import Path
import subprocess
import tempfile
import uuid
import unittest

RUNNER = Path(__file__).resolve().parents[1] / "plugins/tolab/skills/local-qwen/scripts/ask-local.ps1"

HARNESS = r"""
$ErrorActionPreference = 'Stop'
function Invoke-WebRequest {
    param($Method, $Uri, $Body, $Headers, $TimeoutSec)
    if ($env:CASE -eq 'busy') { exit 91 }
    if ($Headers.Authorization -ne 'Bearer offline-placeholder') { throw 'Unexpected header' }
    if ($Method -eq 'Get' -and $Uri -eq 'http://127.0.0.1:8080/health') {
        if ($env:CASE -eq 'offline') { throw 'offline' }
        return @{StatusCode=200}
    }
    if ($env:CASE -match '^[0-9]+$') {
        $failure = [Exception]::new('mock response')
        $failure | Add-Member -NotePropertyName Response -NotePropertyValue @{StatusCode=[int]$env:CASE}
        throw $failure
    }
    if ($env:CASE -eq 'lost') { throw 'connection lost' }
    if ($Method -ne 'Post' -or $TimeoutSec -ne 600 -or $Uri -ne 'http://127.0.0.1:8080/v1/chat/completions') { throw 'transport' }
    $payload = [Text.Encoding]::UTF8.GetString($Body) | ConvertFrom-Json
    $content = $payload.messages[0].content
    if ($payload.model -ne 'qwen4' -or $payload.max_tokens -ne 6000) { throw 'payload' }
    if ($env:CASE -eq 'files' -and ($content -notmatch 'one.txt' -or $content -notmatch 'two.txt' -or !$content.Contains([string][char]0x6771))) { throw 'files' }
    if ($env:CASE -eq 'bom' -and !$content.EndsWith(([string][char]0xFEFF + 'end'))) { throw 'bom' }
    if ($env:CASE -eq 'space' -and !$content.EndsWith('literal')) { throw 'wrong path' }
    $reply = @{choices=@(@{message=@{content=[string][char]0x6771};finish_reason='length'})}
    $json = ConvertTo-Json -InputObject $reply -Depth 6
    return @{RawContentStream=[IO.MemoryStream]::new([Text.Encoding]::UTF8.GetBytes($json))}
}
& $env:RUNNER -Task ('x' * [int]$env:SIZE) -Files $env:FILES
exit $LASTEXITCODE
"""


@unittest.skipUnless(os.name == "nt", "Windows PowerShell 5.1")
class LocalQwen(unittest.TestCase):
    def isolated_source(self, mutex=None):
        source = RUNNER.read_text(encoding="ascii")
        self.assertIn(r"Global\tolab-local-qwen", source)
        return source.replace("tolab-local-qwen", mutex or uuid.uuid4().hex)

    def invoke(self, case, size=10, files="", mutex=None):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "one.txt").write_text("\u6771", encoding="utf-8")
            Path(folder, "two.txt").write_text("\ufeffend", encoding="utf-8-sig")
            Path(folder, " one.txt").write_text("literal", encoding="utf-8")
            Path(folder, "test.ps1").write_text(HARNESS, encoding="ascii")
            runner = Path(folder, "ask-local.ps1")
            runner.write_text(self.isolated_source(mutex), encoding="ascii")
            env = dict(os.environ, CASE=case, RUNNER=str(runner), SIZE=str(size),
                       FILES=files, LOCAL_LLM_KEY="offline-placeholder")
            return subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "RemoteSigned",
                 "-File", "test.ps1"], cwd=folder, env=env, capture_output=True,
                encoding="utf-8", timeout=30)

    def test_unicode_and_truncation(self):
        result = self.invoke("files", files="one.txt,two.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "\u6771")
        self.assertIn("WARNING", result.stderr)

    def test_literal_path(self):
        result = self.invoke("space", files=" one.txt")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_preserve_literal_bom(self):
        result = self.invoke("bom", files="two.txt")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_busy_and_released(self):
        import _winapi
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateMutexW.restype = wintypes.HANDLE
        kernel.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
        kernel.ReleaseMutex.argtypes = [wintypes.HANDLE]
        name = uuid.uuid4().hex
        lock = kernel.CreateMutexW(None, True, "Global\\" + name)
        self.assertTrue(lock)
        try:
            result = self.invoke("busy", files="nonexistent.txt", mutex=name)
            self.assertEqual((result.returncode, result.stdout.strip()), (2, "LOCAL_QWEN_UNAVAILABLE"))
            self.assertTrue(kernel.ReleaseMutex(lock))
            self.assertEqual(self.invoke("lost", mutex=name).returncode, 2)
            self.assertEqual(self.invoke("ok", mutex=name).returncode, 0)
        finally:
            _winapi.CloseHandle(lock)

    def test_unavailable(self):
        for case in ("offline", "lost", "429", "503"):
            result = self.invoke(case)
            self.assertEqual((result.returncode, result.stdout.strip()), (2, "LOCAL_QWEN_UNAVAILABLE"))

    def test_limit_includes_headers(self):
        self.assertEqual(self.invoke("limit", 70000).returncode, 0)
        for size, files in [(70001, ""), (69999, "one.txt")]:
            result = self.invoke("limit", size, files)
            self.assertEqual((result.returncode, result.stdout.strip()), (3, "TOO_LARGE"))

    def test_auth_error(self):
        for case in ("401", "403"):
            result = self.invoke(case)
            self.assertEqual(result.returncode, 1)
            self.assertIn("authentication failed", result.stderr)
            self.assertNotIn("offline-placeholder", result.stderr)

    def test_health_first(self):
        self.assertEqual(self.invoke("offline", 70001).returncode, 2)

    def test_installer(self):
        installer = Path(__file__).resolve().parents[1] / "install.ps1"
        with tempfile.TemporaryDirectory() as profile:
            def install():
                return subprocess.run(
                    ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "RemoteSigned",
                     "-File", str(installer), "-Codex"], env=dict(os.environ, USERPROFILE=profile),
                    capture_output=True, timeout=30)
            target = Path(profile, ".agents/skills/local-qwen")
            self.assertEqual(install().returncode, 0)
            doc = target / "SKILL.md"
            doc.write_text("custom")
            self.assertEqual(install().returncode, 0)
            self.assertEqual(doc.read_text(), "custom")
            doc.unlink()
            self.assertNotEqual(install().returncode, 0)

    def test_incomplete_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            installer = root / "install.ps1"
            installer.write_bytes((Path(__file__).resolve().parents[1] / "install.ps1").read_bytes())
            skill = root / "plugins/tolab/skills/local-qwen"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("incomplete")
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "RemoteSigned",
                 "-File", str(installer), "-Codex"], env=dict(os.environ, USERPROFILE=folder),
                capture_output=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((root / ".agents/skills/local-qwen").exists())

    def test_large_file_via_command_line(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "large.txt").write_text("a" * 300000)
            runner = Path(folder, "ask-local.ps1")
            source = self.isolated_source()
            mock = HARNESS.split("& $env:RUNNER")[0]
            runner.write_text(source.replace("$Headers = @{}", mock + "\n$Headers = @{}"),
                              encoding="ascii")
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "RemoteSigned",
                 "-File", str(runner), "-Task", "Summarize in two bullets", "-Files", "large.txt"],
                cwd=folder, env=dict(os.environ, LOCAL_LLM_KEY="offline-placeholder", CASE="limit"),
                capture_output=True, timeout=30)
            self.assertEqual((result.returncode, result.stdout.strip()), (3, b"TOO_LARGE"))
