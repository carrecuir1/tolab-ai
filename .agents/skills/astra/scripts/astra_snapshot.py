"""Capture the exact Git tree to review without sending untracked files."""
import json
from pathlib import Path
import re
import subprocess
import shutil


def strict_json(text: str) -> dict[str, object]:
    """Reject ambiguous data before it can influence a gate or worker decision."""
    def unique_fields(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("Operation blocked: duplicate JSON fields")
        return fields

    def invalid_number(token):
        raise ValueError(f"Invalid JSON number: {token}")

    data = json.loads(text, object_pairs_hook=unique_fields, parse_constant=invalid_number)
    if not isinstance(data, dict):
        raise ValueError("Operation blocked: expected a JSON object")
    return data


def external_cli(name: str) -> str:
    executable = shutil.which(name)
    if not executable:
        raise FileNotFoundError(f"{name} missing from PATH")
    path = Path(executable).resolve()
    if path.is_relative_to(Path.cwd().resolve()):
        raise ValueError(f"Refusing project-local {name} executable")
    return str(path)


def capture(*args, **kwargs) -> str:
    if args[0] == "git":
        args = (external_cli("git"), "--no-replace-objects", *args[1:])
    return subprocess.run(args, check=True, stdout=subprocess.PIPE,
                          timeout=1200, **kwargs).stdout.decode("utf-8")


def run(*args, **kwargs) -> str:
    return capture(*args, **kwargs).removesuffix("\n")


def check_index() -> None:
    entries = run("git", "ls-files", "-v", "-z")
    if re.search(r"(?:^|\0)[a-zS] ", entries):
        raise ValueError("Unsupported assume-unchanged or skip-worktree flag")
    paths = re.sub(r"(^|\0)[A-Z] ", r"\1", entries)
    # With a named query Git conflates driver names with "unset"/"unspecified".
    attrs = run("git", "check-attr", "-z", "--stdin", "--all", input=paths.encode())
    fields = attrs.split("\0")
    filters = {value for key, value in zip(fields[1::3], fields[2::3]) if key == "filter"}
    # -filter and filter=unset have identical porcelain. The latter can
    # transform files only if the driver is configured.
    if filters == {"unset"}:
        keys = run("git", "config", "--name-only", "--list", "-z").split("\0")
        if not any(key.startswith("filter.unset.") for key in keys):
            return
    if filters:
        raise ValueError("Git filters need manual review")


def snapshot(head: str) -> str:
    """Return the Git tree ID only when index and worktree agree."""
    if run("git", "rev-parse", "HEAD") != head:
        raise ValueError("HEAD changed since begin")
    check_index()
    status = run("git", "status", "--porcelain=v1", "-z", "--no-renames",
                 "--ignore-submodules=none", "--untracked-files=all")
    changes = status.split("\0")
    additions = {row[3:].casefold(): Path(row[3:]) for row in changes if row.startswith("A ")}
    for entry in changes:
        if entry.startswith("D ") and (Path(entry[3:]).is_file() or Path(entry[3:]).is_symlink()):
            replacement = additions.get(entry[3:].casefold())
            if not replacement or Path(entry[3:]).resolve(strict=True) != replacement.resolve(strict=True):
                raise ValueError("Staged deletion still present on disk")
        if entry and entry[:2] not in ("A ", "M ", "D ", "T "):
            raise ValueError(f"Stage the complete ticket before finish: {entry!r}")
    return run("git", "write-tree")


def review_patch(head: str, tree: str) -> str:
    options = ["git", "diff", "--no-ext-diff", "--no-textconv", "--no-renames",
               "--no-color", "--submodule=short", "--ignore-submodules=none", head, tree]
    raw = run(*options, "--raw", "-z").split("\0")
    for metadata, name in zip(raw[:-1:2], raw[1::2], strict=True):
        if "160000" in metadata.lstrip(":").split()[:2]:
            raise ValueError("Submodule changes need manual review")
        path = Path(name.lower())
        if path.name.startswith(".env") or path.name.endswith((".pem", ".key", ".pfx")):
            raise ValueError(f"Refusing to send sensitive path: {name}")
    stats = run(*options, "--numstat", "-z")
    if any(row.startswith("-\t-\t") for row in stats.split("\0")):
        raise ValueError("Binary changes need manual review")
    patch = capture(*options, "--full-index", "--unified=8")
    # Attributes can force Git to label binary data as text.
    if "\0" in patch:
        raise ValueError("Binary changes need manual review")
    if re.search(r"(?m)^[-+ ]version https://(?:git-lfs|hawser)\.github\.com/spec/v1", patch):
        raise ValueError("Git LFS assets need manual review")
    if not patch:
        raise ValueError("No staged changes to review")
    return patch
