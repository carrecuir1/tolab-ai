# Astra in Codex

Use one Codex session per project. Codex handles the ticket and a fresh read-only GPT-6.3-Astra session reviews it. Claude Code can supply optional text drafts. The optional local provider is llama.cpp. Doctor queries the llama-server model catalog at http://127.0.0.1:8080/v1/models. Set `$env:ASTRA_LLAMA_PORT = '8081'` in PowerShell for a different port. This only checks for a compatible catalog. It does not verify the server identity or model readiness, start inference or send project content.

Astra performs code review and final visual acceptance. Debug with Astra or use Opus 5.6 at high effort. The original worker checks other deliverables and revises them against Astra feedback until accepted. Astra inspects rendered visual evidence itself. When the optional `local-qwen` skill is installed, Astra can delegate bounded text extraction from sanitized logs or draft test data. Astra checks the original evidence and makes every technical decision. The independent reviewer receives the full patch.

## Setup on Windows

Use Git, Python 3.11+, Desloppify and an authenticated Codex CLI on PATH. In a Python environment with no Desloppify, run `python -m pip install "desloppify[full]"`. From the toolkit root, check the environment and initialize a target Git project once.

```powershell
python .agents/skills/astra/scripts/astra.py doctor
.\scripts\init-repo.ps1 -Codex -Stack rust -Path C:\src\my-project
```

Choose rust, typescript or godot-gdext. Skip initialization for tolab-ai itself. This copies Astra, io-contract and quiz-me, ignores .desloppify/ and creates AGENTS.md if absent. Existing files and skill folders are preserved. Review the stack commands and merge local rules manually if AGENTS.md existed. The skills are snapshots. Compare upstream before updating. Pocock skills, Archify and other third-party tools need separate installation for Codex. Use Archify when a diagram is needed.

## Claude delegation

Use `claude auth login --claudeai` with a personal Pro, Max or Ultra account. Run `doctor` to check CLI discovery. The worker checks first-party subscription login before each call and skips project and user settings, API key variables, plugins exposed as skills, tools, MCP servers and saved sessions. It sends a single self-contained prompt in a temporary directory and verifies the returned model. It does not apply code.

Confirm the account's [Usage settings](https://claude.ai/settings/usage) before using the command. The CLI cannot verify your remaining balance or auto-reload settings. The guard is a per-call human confirmation, not an account setting. Prefer disabling Usage credits. With a zero balance and auto-reload off, a one-time `empty-no-reload` confirmation is also supported. Recheck after any billing change. Never add a default guard to a launcher.

```powershell
$runner = '.agents/skills/astra/scripts/astra.py'
'Write a pure Python function that doubles an integer. Return code only.' |
    python $runner delegate --model opus --kind implementation --billing-guard credits-off
```

Choose opus (5.6), sonnet (5.6) or haiku (5.5) and implementation, tests, documentation, debug or self-check. Use --model opus --kind debug for high-effort debugging. Use self-check with the original model for non-code work. Use UTF-8 input. Astra retains code review, final visual inspection, architecture and acceptance decisions. Astra enforces task boundaries when routing. The worker checks allowed task types and screens common debugging and review phrases, but cannot infer intent reliably. Stop and ask the user on limits or failure. There is no API-key retry. Fable is outside this command. A paid Fable task requires a separate proposal and explicit approval for its scope and budget.

Existing project copies need the updated Astra skill directory including `scripts/astra_claude.py`. Setup preserves existing skills.

## One ticket

Commit setup separately. Open the project root in Codex and ask `$astra implement ticket 42`. The skill guides the current session through project checks and the following commands. You can also run them manually.

```powershell
$runner = '.agents/skills/astra/scripts/astra.py'
python $runner begin --language rust
# Implement one ticket and run the project test, lint and format commands.
git status --short -uall
git add -- path/to/ticket-file
python $runner preview
python $runner finish
```

Pass `--project PATH` to either command to select another Git root. Begin requires an explicit scanner. Replace rust with the appropriate Desloppify language. Only the language is pinned. Keep the same Desloppify version from begin through finish so the scores are comparable. Begin needs a clean checkout with a commit. Each worktree has its own baseline. Stage only the intended files. Finish requires the index and working tree to match, including new files. It rejects a score drop before spending a model call. It sends the staged UTF-8 Git patch directly to the reviewer, which needs no shell access. It rechecks HEAD and the staged tree after scanning and after review. Keep the worktree idle from preview through finish. Finish checks the SHA-256 digest of the previewed patch before dispatch. Re-run preview after any edits. Git filters (including LFS), sparse checkouts and assume-unchanged entries are unsupported. Binary and submodule changes require manual review. Preview escapes control characters on a terminal and emits original patch bytes to pipes. Use preview to inspect the patch for secrets before running finish, including removed lines. Filename checks are limited. This consumes Codex usage and sends review context to Codex. Use only on projects approved for cloud processing.

Both scans use the CI profile and compare objective scores. A drop, malformed result, failed command or blocked review leaves the baseline open. Fix the cause, repeat project checks, restage fixes and retry finish. The reviewer flags performance risks. Use benchmarks for timings. The separate full subjective health pass and strict score target remain unchanged.

The reviewer returns a structured report. Finish requires a complete review, an empty blocker list and a nonempty observations list. A successful finish clears the baseline. The runner does not enforce Git hooks, run project tests, commit, push or merge. If abandoning an iteration, inspect `git rev-parse --git-path astra-baseline.json` and archive that file before starting again. Never reset a baseline to hide a regression.

## Review depth

Set one line such as `Rigor: Standard` in the project root AGENTS.md. The default is Standard. Use `finish --rigor Light` or `finish --rigor Full` for a single task override. The Astra skill controls the test plan and review rounds. The CLI passes the level to the independent reviewer and checks one staged patch per invocation.

Git ignores local inputs such as generated files. A passing review covers the staged patch and does not prove a fresh clone can build. When relying on generated files, verify the documented generation and test commands in a clean checkout.
