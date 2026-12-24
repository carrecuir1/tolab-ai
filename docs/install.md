# Install

## Quick path
```powershell
.\install.ps1                                   # once per machine
<path-to>\tolab-ai\scripts\init-repo.ps1 -Stack rust   # once per repo (rust | typescript | godot-gdext)
```
`install.ps1` does the machine steps below (Claude Code, Desloppify, Ponytail, the tolab plugin, Skill Creator, Playwright MCP, Archify, security audit, be-delusional, Agent-Reach, devcontainer setup) and links the global `CLAUDE.md`.
`init-repo.ps1` does per-repo steps 2–4 and 6. You still run step 5 (setup skills) and step 7 (first scan) yourself.

The manual steps stay here for reference.

## Machine (once)
Requirements: Node.js LTS, Python 3.11+, git, [GitHub CLI](https://cli.github.com) (`gh`, logged in with `gh auth login`).

1 - Install Claude Code ([docs](https://docs.claude.com/en/docs/claude-code/overview))
```powershell
npm install -g @anthropic-ai/claude-code
```
2 - Install Desloppify
```powershell
pip install --upgrade "desloppify[full]"
desloppify --help
```
3 - Install Ponytail (Claude Code plugin, user-wide)
```powershell
claude plugin marketplace add DietrichGebert/ponytail
claude plugin install ponytail@ponytail
```
Then turn its session-wide mode off, so only the builder roles (Forge and Rivet, which preload the `ponytail` skill) run it. `install.ps1` writes this for you:
```powershell
# %APPDATA%\ponytail\config.json
{ "defaultMode": "off" }
```
4 - Install the tolab plugin from this repo
```powershell
claude plugin marketplace add <path-to>\tolab-ai
claude plugin install tolab@tolab-ai
```
5 - Install Skill Creator and Playwright MCP (Anthropic's official plugin marketplace)
```powershell
claude plugin marketplace add anthropics/claude-plugins-official
claude plugin install skill-creator@claude-plugins-official
claude plugin install playwright@claude-plugins-official
```
6 - Install Archify (diagrams), user-wide
```powershell
npx -y skills@latest add https://archify.si --skill archify --skill archify-pr --agent claude-code --global --copy --yes
```
`archify-pr` only offers a diagram for big diffs when you prepare a PR. To keep just `/archify`, see the [Archify README](https://github.com/tt-a1i/archify).

7 - Install Cloudflare's security audit skill, user-wide (upstream installs by copy, not by link)
```powershell
git clone https://github.com/cloudflare/security-audit-skill.git $HOME\src\security-audit-skill
New-Item -ItemType Directory -Force $HOME\.claude\skills | Out-Null
Copy-Item -Recurse $HOME\src\security-audit-skill\skills\security-audit $HOME\.claude\skills\security-audit
```
To update: `git -C $HOME\src\security-audit-skill pull`, delete `$HOME\.claude\skills\security-audit`, then copy again.

8 - Install the be-delusional skill, user-wide, at the commit skill-vetter checked (copy only its folder: the rest of that repo runs an install script and adds git hooks)
```powershell
git clone https://github.com/DannyMac180/skills.git $HOME\src\dannymac180-skills
git -C $HOME\src\dannymac180-skills checkout --detach a2d3ed4bec23a5ca2fb32507a192416cb799d20d
New-Item -ItemType Directory -Force $HOME\.claude\skills | Out-Null
Copy-Item -Recurse $HOME\src\dannymac180-skills\be-delusional $HOME\.claude\skills\be-delusional
```
To move to a newer commit: run `skill-vetter` on it first, then update the commit in `install.ps1` and here.

9 - Install Agent-Reach, user-wide, at the commit skill-vetter checked. `install.ps1` does it: the skill file is a template it fills in, so there is no plain copy step. It installs `uv` if it's missing and puts uv's tool folder on `PATH`.

Don't run `agent-reach setup` or `agent-reach update`: they add the skill to every AI on the machine, or replace the vetted version. YouTube, web, GitHub and V2EX work right away. To turn on a login site, ask Claude for it ("add Reddit to Agent-Reach") and approve the prompt. To remove it all: `agent-reach uninstall`, `uv tool uninstall agent-reach`, then delete `$HOME\.claude\skills\agent-reach`.

To move to a newer commit: run `skill-vetter` on it first, then update the commit in `install.ps1`.

10 - Install Trail of Bits' devcontainer setup skill, user-wide
```powershell
claude plugin marketplace add trailofbits/skills
claude plugin install devcontainer-setup@trailofbits
```
Its containers need Docker (Docker Desktop with WSL2 on Windows).

11 - Optional CLIs for the tolab skills: [Gitleaks](https://github.com/gitleaks/gitleaks/releases) on `PATH` for `secret-scan`, and `cargo install --locked cargo-mutants` for `mutation-test`.

12 - Nothing to install for the harness and prompt audits: they ship with Claude Code. See [unhobbling](unhobbling.md).

> [!NOTE]
> **Copilot instead of Claude Code**
> Both skill sets also support GitHub Copilot CLI. Use `desloppify update-skill copilot` and pick Copilot in the `npx skills` installer.

## Per project, when needed
Python libraries, installed in the project's own virtual environment, not machine-wide.

- **PyMuPDF**: local PDF rendering, inspection and crops (schematics, datasheets). AGPL v3: fine for your own and open-source projects, check the license before shipping it in closed code.
  ```powershell
  pip install --upgrade pymupdf
  ```
- **MarkItDown** (optional): documents to Markdown for extraction and indexing.
  ```powershell
  pip install 'markitdown[all]'
  ```

## Per repo
1 - Open a terminal at the repo root

2 - Install Pocock's skills as editable files (pick the skills + the agent when prompted)
```powershell
npx skills@latest add mattpocock/skills
```
Make sure to select `setup-matt-pocock-skills` and `git-guardrails-claude-code`.

> [!WARNING]
> **One install method only**
> Don't also install the Claude Code plugin (`/plugin install mattpocock-skills`). You get every skill twice.

3 - Install the Desloppify workflow skill for the agent
```powershell
desloppify update-skill claude
```
4 - Ignore Desloppify's local state
```powershell
Add-Content .gitignore ".desloppify/"
```
5 - Start the agent and run the setup skills
```powershell
claude
```
```
/setup-matt-pocock-skills
/git-guardrails-claude-code
```
Setup asks: issue tracker (pick **GitHub**: tickets, specs and bugs become GitHub issues, created with `gh`), triage labels (keep the defaults), where docs go. The repo needs a GitHub remote first (`git remote -v`).

6 - Paste the matching block from [CLAUDE.md templates](../templates/claude-md/) into the repo's `CLAUDE.md` and check the commands

7 - First health scan, to get a baseline score
```powershell
desloppify scan --path .
desloppify status --json
```
Exclude build output / generated code / vendored stuff:
```powershell
desloppify exclude target
```

## Update
```powershell
npx skills@latest update
pip install --upgrade "desloppify[full]"
desloppify update-skill claude
claude plugin update ponytail@ponytail
claude plugin update skill-creator@claude-plugins-official
claude plugin update playwright@claude-plugins-official
npx -y skills@latest add https://archify.si --skill archify --skill archify-pr --agent claude-code --global --copy --yes
claude update   # also updates /doctor prompt-audit and the claude-api audits
claude plugin update tolab@tolab-ai
```

## Work machines
> [!CAUTION]
> **Check your employer's policy first**
> Confirm what's allowed for Claude Code, third-party skills and pip/npm tools on corporate repos and machines before installing anything.
