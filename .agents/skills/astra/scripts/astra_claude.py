"""Subscription-only, single-request implementation drafts via Claude Code."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from astra_snapshot import strict_json

MODELS = {"opus": "claude-opus-5-6", "sonnet": "claude-sonnet-5-6",
          "haiku": "claude-haiku-5-5"}
GUARDS = ("credits-off", "empty-no-reload")
KINDS = ("implementation", "tests", "documentation", "debug", "self-check")
INSTRUCTIONS = (
    "Use only the supplied task, with no tools. Check your own work against the requirements. "
    "Never review code, issue acceptance verdicts, assess risks or decide architecture. "
    "Return ASTRA_REQUIRED if asked to do those things. "
)


def task_policy(model: str, kind: str, task: str) -> str:
    if kind not in KINDS or not task.strip() or re.search(
            r"\b(code review|review\w*|assess (?:the )?risks?|risk assessment|visual verdict)\b", task, re.I):
        raise ValueError("Astra owns code review and final visual acceptance.")
    if kind == "debug":
        if model != "opus":
            raise ValueError("Only Opus 5.6 at high effort may assist Astra with debugging.")
        return "Diagnose the supplied failure and propose a minimal fix with a reproduction test."
    if re.search(r"\b(debug(?!\s+flag\b)\w*|diagnos\w*|root cause|troubleshoot\w*|fix(?:ing|es)?)\b", task, re.I):
        raise ValueError("Use Astra or explicitly select Opus debug mode.")
    if kind == "self-check":
        return "Check your previous non-code deliverable against the supplied criteria and return corrections."
    return "Draft implementation, test code or documentation only. Do not debug."


def find_cli() -> Path | None:
    npm = Path(os.environ.get("APPDATA", "")) / "npm/node_modules/@anthropic-ai/claude-code/bin/claude.exe"
    candidates = [shutil.which("claude.exe" if os.name == "nt" else "claude"),
                  Path.home() / ".local/bin" / ("claude.exe" if os.name == "nt" else "claude")]
    if os.name == "nt" and npm.is_absolute():
        candidates.append(npm)
    for name in candidates:
        if name and Path(name).is_file():
            path = Path(name).resolve()
            if not path.is_relative_to(Path.cwd().resolve()):
                return path
    return None


def worker_env() -> dict[str, str]:
    # Do not forward provider credentials, routing overrides, project secrets or local model keys.
    keep = {"PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "USERPROFILE", "HOME",
            "APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "TMPDIR", "PROGRAMFILES",
            "PROGRAMFILES(X86)", "PROGRAMDATA", "LANG", "LC_ALL", "USERNAME", "USER"}
    env = {k: v for k, v in os.environ.items() if k.upper() in keep}
    if os.name == "nt":
        bash = Path(env.get("PROGRAMFILES", env.get("ProgramFiles", "C:/Program Files"))) / "Git/bin/bash.exe"
        if bash.is_file():
            env["CLAUDE_CODE_GIT_BASH_PATH"] = str(bash)
    env["CLAUDE_CODE_MAX_RETRIES"] = "0"
    return env


def invoke(command: list[str], folder: str, env: dict[str, str], task: str = "") -> dict[str, object]:
    try:
        result = subprocess.run(command, cwd=folder, env=env, input=task,
                                capture_output=True, encoding="utf-8", timeout=300)
        data = strict_json(result.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError) as error:
        raise ValueError("No verified Claude response. Stop and ask before retrying.") from error
    if result.returncode or data.get("is_error"):
        raise ValueError("Claude unavailable or allowance exhausted. Ask the user before continuing. No paid fallback.")
    return data


def verified_draft(reply: dict[str, object], requested: str) -> str:
    if reply.get("type") != "result" or reply.get("subtype") != "success" or reply.get("is_error") is not False:
        raise ValueError("Missing or invalid Claude success envelope.")
    usage = reply.get("modelUsage") or {}
    if not isinstance(usage, dict) or set(usage) != {requested}:
        raise ValueError("Unexpected model usage. Do not use the result.")
    metadata = usage[requested]
    if not isinstance(metadata, dict) or metadata.get("provider") != "firstParty" or metadata.get("canonicalModel") != requested:
        raise ValueError("Unexpected Claude model or provider. Do not use the result.")
    answer = reply.get("result")
    if not isinstance(answer, str) or not answer.strip() or "ASTRA_REQUIRED" in answer:
        raise ValueError("No usable draft. Return the task to Astra.")
    return answer


def verify_login(cli: str, folder: str, env: dict[str, str]) -> None:
    auth = invoke([cli, "--setting-sources", "", "auth", "status", "--json"], folder, env)
    if not (auth.get("loggedIn") is True and auth.get("authMethod") == "claude.ai"
            and auth.get("apiProvider") == "firstParty" and not auth.get("apiKeySource")
            and auth.get("subscriptionType") in ("pro", "max", "ultra")):
        raise ValueError("Claude subscription not verified. No model request sent.")


def delegate(model: str, kind: str, guard: str, task: str) -> str:
    if model not in MODELS:
        raise ValueError("Unsupported model. Fable requires separate task-specific approval.")
    if guard not in GUARDS:
        raise ValueError("Confirm Usage credits off or zero balance with auto-reload off before dispatch.")
    instruction = task_policy(model, kind, task)
    requested = MODELS[model]
    executable = find_cli()
    if not executable:
        raise ValueError("Install Claude Code outside the project and sign in with claude auth login --claudeai")
    cli = str(executable)
    env = worker_env()
    with TemporaryDirectory() as folder:
        if Path(folder).resolve().is_relative_to(Path.cwd().resolve()):
            raise ValueError("Choose a temporary directory outside the project.")
        verify_login(cli, folder, env)
        command = [cli, "-p", "--model", requested, "--output-format", "json",
                   "--no-session-persistence", "--disable-slash-commands", "--no-chrome",
                   "--strict-mcp-config", "--tools", "", "--setting-sources", "",
                   "--system-prompt", INSTRUCTIONS + instruction]
        if kind == "debug":
            command.extend(["--effort", "high"])
        reply = invoke(command, folder, env, f"Draft type: {kind}\n{task}")
    answer = verified_draft(reply, requested)
    print(f"Claude subscription | {requested} | {reply.get('duration_ms')} ms", file=sys.stderr)
    return answer
