# tolab-ai

A reproducible setup for coding with Claude Code or Codex: a process for every change, an automatic code-health check, and a few generic skills. Clone it, run one script per machine and one per repo.

For Codex, start with [Astra setup and iteration checks](docs/astra.md). The Claude installation below stays independent.

## What's in it

| Tool | What it does | Install |
|---|---|---|
| [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) | The coding agent | `install.ps1` (if missing) |
| [Matt Pocock's skills](https://github.com/mattpocock/skills) | The process for each change: grill → spec → tickets → TDD → review → PR | Per repo, `scripts/init-repo.ps1` (`npx skills`) |
| [Desloppify](https://github.com/peteromallet/desloppify) | Code health at two levels: a gate on every ticket (the score must not drop before a commit) and a full health pass between features | `install.ps1` (CLI) + `init-repo.ps1` (agent skill) |
| [Ponytail](https://github.com/DietrichGebert/ponytail) | "Laziest senior dev" mindset that keeps the builders (Forge, Rivet) from over-building | `install.ps1` (plugin) |
| Harness and prompt audits | `/doctor prompt-audit` and `/claude-api prompt-audit \| harness-audit` find rules and harness code newer models no longer need. Checklist: [unhobbling](docs/unhobbling.md) | Ships with Claude Code (`claude update`) |
| [Skill Creator](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/skill-creator) | Benchmark and improve skills with evals, then tune them | `install.ps1` (plugin) |
| [Archify](https://github.com/tt-a1i/archify) | Architecture and flow diagrams from a codebase or plan, plus an architecture diagnosis | `install.ps1` (skill) |
| [Security audit](https://github.com/cloudflare/security-audit-skill) | Cloudflare's security review of a change or a whole codebase; the Sentinel agent runs it on every PR | `install.ps1` (skill) |
| [Be delusional](https://github.com/DannyMac180/skills/tree/main/be-delusional) | Turns a modest speed, cleanup or test ask into a 10x target with a hard invariant and a proof bar; Atlas uses it in ticket briefs | `install.ps1` (skill, pinned to the vetted commit) |
| [Agent-Reach](https://github.com/Panniantong/Agent-Reach) | Lets agents read YouTube transcripts, web pages their own tools can't open, GitHub and V2EX without a login. Sites that need one (Reddit, X, LinkedIn…) ask you first | `install.ps1` (CLI + skill, pinned to the vetted commit) |
| [Devcontainer setup](https://github.com/trailofbits/skills/tree/main/plugins/devcontainer-setup) | Trail of Bits skill that sets up a sandboxed devcontainer for agents | `install.ps1` (plugin) |
| [Gitleaks](https://github.com/gitleaks/gitleaks) | Secret scanning, used by the tolab `secret-scan` skill and Ledger before each commit | Manual (binary on `PATH`) |
| [cargo-mutants](https://github.com/sourcefrog/cargo-mutants) | Mutation testing, used by the tolab `mutation-test` skill on Full-rigor Rust work | Manual (`cargo install --locked cargo-mutants`) |
| [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Real-browser checks of review and approval flows, offline against a local build | `install.ps1` (plugin) |
| [PyMuPDF](https://github.com/pymupdf/PyMuPDF) | Local PDF (schematic) rendering, inspection and evidence crops | Manual, per project (`pip`) |
| [MarkItDown](https://github.com/microsoft/markitdown) | Optional: documents → Markdown for extraction and indexing | Manual, per project (`pip`) |
| [local-qwen](#local-qwen) | Draft small text jobs with Qwen4 on your PC | Included in the tolab plugin for Claude Code. Run `install.ps1 -Codex` for Codex. |
| **tolab skills** | Generic skills: `/io-contract` locks a tool's inputs and outputs after grilling, `/quiz-me` quizzes you on code the agent wrote. A journal hook logs every tool call to `~/.claude/journal/YYYY-MM.jsonl` (no tool inputs) | `install.ps1` (plugin served from this repo) |
| **CLAUDE.md** | Global rules (`claude/`) + per-stack blocks with test/lint commands and the Desloppify gate (`templates/`) | `install.ps1` + `init-repo.ps1` |
| **Rust CI** | GitHub Actions for Rust repos: fmt, pedantic clippy, tests, cargo-deny and Miri on crates with `unsafe` | Copy `templates/github/rust-ci.yml` |
| **Daily health PR** | GitHub Action for your project repos: every day, Claude runs a Desloppify pass and opens a PR (never pushes to main) | Copy `templates/github/daily-improve.yml`, see [workflow](docs/workflow.md#daily-health-pass-github-action-optional) |

Third-party tools are never copied in, only referenced with their source: [third-party/](third-party/README.md).

## How they fit together

- **Pocock's skills** decide *how* each change is written: you get grilled first, then spec, tickets, TDD, review.
- **Desloppify** checks *what* came out: a fast scan before every commit, plus a full pass now and then, because a messy codebase makes the agent worse.
- **Ponytail** runs only in the builder roles, Forge and Rivet, which preload its skill. Its session-wide mode is off, so Atlas, the testers and the reviewers don't get it. `/ponytail full` turns it on for a whole session again.
- **CLAUDE.md** holds the rules every agent session follows.
- **The audits** keep all of the above lean: after each new model, run them and drop the rules it no longer needs ([unhobbling](docs/unhobbling.md)).

Details: [overview](docs/overview.md) · [workflow](docs/workflow.md) · [cheat sheet](docs/skills-cheat-sheet.md) · [install](docs/install.md) · [unhobbling](docs/unhobbling.md)

## Diagrams

The agent roles at a glance, left to right:

![Tolab Industries roles, summary](docs/diagrams/tolab-industries-summary-preview.png)

Every role with its model, effort and skill calls:

![Tolab Industries roles, models and skill calls](docs/diagrams/tolab-industries-detailed-preview.png)

Sources: [summary (Archify HTML)](docs/diagrams/tolab-industries-summary.html) · [summary (Excalidraw)](docs/diagrams/tolab-industries-summary.excalidraw) · [detailed (Excalidraw)](docs/diagrams/tolab-industries-detailed.excalidraw). Open `.excalidraw` files at excalidraw.com or in the VS Code Excalidraw extension.

## Setup

Requirements: Windows + PowerShell, git, GitHub CLI (`gh`), Node.js LTS, Python 3.11+.

```powershell
.\install.ps1                                         # once per machine
<path-to>\tolab-ai\scripts\init-repo.ps1 -Stack rust  # once per project (rust | typescript | godot-gdext)
```

Then in the project: `claude`, then `/setup-matt-pocock-skills`.

## local-qwen

Start your own llama.cpp server with model alias `qwen4` at `http://127.0.0.1:8080`. The skill never starts it. For Claude Code, the normal installer includes the skill. Existing plugin users can run `claude plugin update tolab@tolab-ai`. For Codex, run `.\install.ps1 -Codex` and start a new session. This copies the skill to `~/.agents/skills/local-qwen` and preserves any existing copy.

Set `LOCAL_LLM_KEY` to your server's API key. In Windows, open **Edit environment variables for your account**, add a user variable named `LOCAL_LLM_KEY` and restart the agent so it inherits the value. For the current PowerShell session only, use a masked prompt and launch the agent from that shell.

```powershell
$env:LOCAL_LLM_KEY = [Net.NetworkCredential]::new('', (Read-Host 'Local API key' -AsSecureString)).Password
```

Keep the key out of files, prompts, terminal history and Git. Try a small job from this repo in Windows PowerShell 5.1.

```powershell
.\plugins\tolab\skills\local-qwen\scripts\ask-local.ps1 -Task "Summarize the README in five bullets." -Files "README.md"
```

Use `local-qwen` for short drafts and summaries. Use `-Format brief` for compact handoffs. Astra and high-effort Opus 5.6 can debug. Astra owns code review and final visual inspection. Qwen can extract exact messages and line references from redacted logs. Astra verifies the original evidence. The [skill instructions](plugins/tolab/skills/local-qwen/SKILL.md) cover limits, fallback behavior and tasks that must stay with the main agent.

## Layout

```
docs/               how the workflow goes
templates/          per-stack CLAUDE.md blocks + the daily-PR workflow
.github/actions/    the daily health-pass action project repos call
claude/CLAUDE.md    global agent instructions
plugins/tolab/      generic skills and commands
third-party/        what's used from other people, and where it comes from
install.ps1         machine setup
scripts/            per-repo setup
```

## Extending it

- **Your own setup on top:** keep project-specific tools, MCP servers and personal config in a separate repo whose install script runs this one first. This repo stays generic.
- **New stack:** add `templates/claude-md/<stack>.md` and the name to `init-repo.ps1`'s `-Stack` list.
- **New skill:** see [plugins/tolab/skills/](plugins/tolab/skills/README.md).

## CI

Every push and PR runs `.github/workflows/ci.yml`:

- `actionlint` on the workflows, `templates/github/` and the composite actions' steps.
- `PSScriptAnalyzer` on every `*.ps1`.
- Template drift: no `templates/claude-md/*.md` may repeat a `## ` heading from `claude/CLAUDE.md`. Global rules have one source.

## Rules

No secrets committed, nothing project- or person-specific, each tool installed only once.
