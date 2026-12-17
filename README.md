# tolab-ai

A reproducible setup for coding with Claude Code or Codex: a process for every change, an automatic code-health check, and a few generic skills. Clone it, run one script per machine and one per repo.

For Codex, start with [Astra setup and iteration checks](docs/astra.md). The Claude installation below stays independent.

## What's in it

| Tool | What it does | Install |
|---|---|---|
| [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) | The coding agent | `install.ps1` (if missing) |
| [Matt Pocock's skills](https://github.com/mattpocock/skills) | The process for each change: grill → spec → tickets → TDD → review → PR | Per repo, `scripts/init-repo.ps1` (`npx skills`) |
| [Desloppify](https://github.com/peteromallet/desloppify) | Code health at two levels: a gate on every ticket (the score must not drop before a commit) and a full health pass between features | `install.ps1` (CLI) + `init-repo.ps1` (agent skill) |
| [Ponytail](https://github.com/DietrichGebert/ponytail) | Always-on "laziest senior dev" mindset that keeps the agent from over-building | `install.ps1` (plugin) |
| Harness and prompt audits | `/doctor prompt-audit` and `/claude-api prompt-audit \| harness-audit` find rules and harness code newer models no longer need. Checklist: [unhobbling](docs/unhobbling.md) | Ships with Claude Code (`claude update`) |
| [Skill Creator](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/skill-creator) | Benchmark and improve skills with evals, then tune them | `install.ps1` (plugin) |
| [Archify](https://github.com/tt-a1i/archify) | Architecture and flow diagrams from a codebase or plan, plus an architecture diagnosis | `install.ps1` (skill) |
| [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Real-browser checks of review and approval flows, offline against a local build | `install.ps1` (plugin) |
| [PyMuPDF](https://github.com/pymupdf/PyMuPDF) | Local PDF (schematic) rendering, inspection and evidence crops | Manual, per project (`pip`) |
| [MarkItDown](https://github.com/microsoft/markitdown) | Optional: documents → Markdown for extraction and indexing | Manual, per project (`pip`) |
| **tolab skills** | Generic skills: `/quiz-me` quizzes you on code the agent wrote. A journal hook logs every tool call to `~/.claude/journal/YYYY-MM.jsonl` (no tool inputs) | `install.ps1` (plugin served from this repo) |
| **CLAUDE.md** | Global rules (`claude/`) + per-stack blocks with test/lint commands and the Desloppify gate (`templates/`) | `install.ps1` + `init-repo.ps1` |
| **Daily health PR** | GitHub Action for your project repos: every day, Claude runs a Desloppify pass and opens a PR (never pushes to main) | Copy `templates/github/daily-improve.yml`, see [workflow](docs/workflow.md#daily-health-pass-github-action-optional) |

Third-party tools are never copied in, only referenced with their source: [third-party/](third-party/README.md).

## How they fit together

- **Pocock's skills** decide *how* each change is written: you get grilled first, then spec, tickets, TDD, review.
- **Desloppify** checks *what* came out: a fast scan before every commit, plus a full pass now and then, because a messy codebase makes the agent worse.
- **Ponytail** stays on in the background. Drop it to `lite` if it pulls against Desloppify or `/tdd`.
- **CLAUDE.md** holds the rules every agent session follows.
- **The audits** keep all of the above lean: after each new model, run them and drop the rules it no longer needs ([unhobbling](docs/unhobbling.md)).

Details: [overview](docs/overview.md) · [workflow](docs/workflow.md) · [cheat sheet](docs/skills-cheat-sheet.md) · [install](docs/install.md) · [unhobbling](docs/unhobbling.md)

## Setup

Requirements: Windows + PowerShell, git, GitHub CLI (`gh`), Node.js LTS, Python 3.11+.

```powershell
.\install.ps1                                         # once per machine
<path-to>\tolab-ai\scripts\init-repo.ps1 -Stack rust  # once per project (rust | typescript | godot-gdext)
```

Then in the project: `claude`, then `/setup-matt-pocock-skills`.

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
