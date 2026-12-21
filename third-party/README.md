# Third-party skills and tools

Skill sets written by other people that this setup uses. **None of their files live in this repo.** Each one installs from its upstream source so it keeps getting updates. This page records what is used and how it's installed.

Original skills are in [`plugins/tolab/skills/`](../plugins/tolab/skills/).

| Skill set | Source | What it's for | Scope | Installed by |
|---|---|---|---|---|
| Matt Pocock's skills | [mattpocock/skills](https://github.com/mattpocock/skills) | The per-change process: grill → spec → tickets → implement → review → PR | Per repo | `scripts/init-repo.ps1` (`npx skills@latest add mattpocock/skills`) |
| Desloppify | [peteromallet/desloppify](https://github.com/peteromallet/desloppify) | Codebase health score and fix loop | Machine CLI + per-repo skill | `install.ps1` (pip), then `init-repo.ps1` (`desloppify update-skill claude`) |
| Ponytail | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | Always-on "write less code" mindset | Machine plugin | `install.ps1` (`ponytail@ponytail`) |
| Harness and prompt audits | Built into Claude Code: `/doctor prompt-audit`, and the `claude-api` skill ([anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/claude-api)) for `/claude-api prompt-audit` and `/claude-api harness-audit` | Find agent restrictions that newer models no longer need. See [unhobbling](../docs/unhobbling.md) | Machine (ships with Claude Code) | Nothing to install; `claude update` keeps it current. Don't also install the `claude-api` plugin from `anthropics/skills` |
| Skill Creator | [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/skill-creator) | Benchmark and improve existing skills: evals, pass rate, time and tokens per version, A/B between versions, description tuning | Machine plugin | `install.ps1` (`skill-creator@claude-plugins-official`). Also inside `example-skills@anthropic-agent-skills`: install it one way only |
| Archify | [tt-a1i/archify](https://github.com/tt-a1i/archify) | Diagrams from a codebase, plan or idea (architecture, sequence, data flow, ERD…) as self-contained HTML, plus an architecture diagnosis (cycles, coupling, hotspots) and PR walkthrough diagrams | Machine skill | `install.ps1` (`npx skills add https://archify.si --skill archify --skill archify-pr --agent claude-code --global`) |
| Security audit | [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) | Security review of one change (diff review mode) or a full codebase audit with independently checked findings. Sentinel runs its diff review on every PR. MIT | Machine skill | `install.ps1` (clones to `~/src/security-audit-skill`, copies `skills/security-audit` to `~/.claude/skills/`; re-run to update) |
| Be delusional | [DannyMac180/skills](https://github.com/DannyMac180/skills/tree/main/be-delusional) | Rewrites a modest ask into an order-of-magnitude target (10x to 100x faster, half the code deleted, every past bug as a test) locked to a hard invariant and a proof bar, then stops. Atlas uses it on speed, cleanup or test-coverage tickets; Probe and Warden rerun the proof bar themselves instead of trusting the builder's number. skill-vetter: install (two text files, no scripts, hooks, MCP or network calls). Copy only its folder: the repo's own agent files run an install script and add git hooks. MIT | Machine skill | `install.ps1` (clones to `~/src/dannymac180-skills`, checks out the vetted commit `a2d3ed4`, copies `be-delusional` to `~/.claude/skills/`). Pinned: vet again before moving the pin |
| Devcontainer setup | [trailofbits/skills](https://github.com/trailofbits/skills/tree/main/plugins/devcontainer-setup) | Writes a `.devcontainer/` so agents run sandboxed in Docker. skill-vetter: install with care (the container runs Claude Code in `bypassPermissions`, forwards `ANTHROPIC_API_KEY` if set, mounts the project read-write and `~/.gitconfig` read-only; its Dockerfile pipes installers from claude.ai, fnm and GitHub releases into a shell; no hooks or MCP). Keep `ANTHROPIC_API_KEY` unset. CC-BY-SA-4.0 | Machine plugin | `install.ps1` (`devcontainer-setup@trailofbits`) |
| Gitleaks | [gitleaks/gitleaks](https://github.com/gitleaks/gitleaks) | Secret scanning for the tolab `secret-scan` skill. MIT | Machine CLI | Manual: binary from the releases page, on `PATH` |
| cargo-mutants | [sourcefrog/cargo-mutants](https://github.com/sourcefrog/cargo-mutants) | Mutation testing for the tolab `mutation-test` skill. MIT | Machine CLI (Rust) | Manual: `cargo install --locked cargo-mutants` |
| cargo-deny, Miri | [EmbarkStudios/cargo-deny](https://github.com/EmbarkStudios/cargo-deny), [rust-lang/miri](https://github.com/rust-lang/miri) | Run in CI by `templates/github/rust-ci.yml`: advisories, licenses and bans; undefined behavior in `unsafe` code | Per repo (CI) | Copy the template |
| Playwright MCP | [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp), via [claude-plugins-official](https://github.com/anthropics/claude-plugins-official) | Drive a real browser to validate review and approval flows end to end, offline against a local build | Machine plugin | `install.ps1` (`playwright@claude-plugins-official`) |
| PyMuPDF | [pymupdf/PyMuPDF](https://github.com/pymupdf/PyMuPDF) | Local PDF rendering and inspection: render schematic pages, search text, crop regions as evidence images. Fully offline. AGPL v3 | Per project (Python library) | Manual: `pip install --upgrade pymupdf` in the project's venv |
| MarkItDown | [microsoft/markitdown](https://github.com/microsoft/markitdown) | Optional: convert PDF, Word, Excel, PowerPoint and more to Markdown for agents to read and index. Also ships `markitdown-mcp` | Per project (Python library + CLI) | Manual: `pip install 'markitdown[all]'` (or only the formats you need, e.g. `'markitdown[pdf, docx, pptx]'`) |

## Proposed for future projects

Not installed. `tool-scout` suggests one when a project fits it. Run `skill-vetter` before installing any of them.

| Tool | Source | Fits | Notes |
|---|---|---|---|
| Godot MCP | [Coding-Solo/godot-mcp](https://github.com/Coding-Solo/godot-mcp) | Godot games | Edit, run and debug scenes. MIT |
| KiCad MCP | [mixelpixx/KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server) or [mixelpixx/Konnect](https://github.com/mixelpixx/Konnect) | PCB design | Konnect is the newer KiCad 10 plugin and is AGPL-3.0; the MCP server is MIT |
| esp-rs tooling | [esp-rs/esp-hal](https://github.com/esp-rs/esp-hal), [esp-rs/espflash](https://github.com/esp-rs/espflash), [probe-rs/probe-rs](https://github.com/probe-rs/probe-rs) | ESP32 Rust firmware | Libraries and CLIs, not agent skills. Flashing is a HITL step. Apache-2.0 |
| GhidraMCP | [LaurieWired/GhidraMCP](https://github.com/LaurieWired/GhidraMCP) | Reverse engineering | Ghidra over MCP. Apache-2.0 |
| ReVa | [cyberkaida/reverse-engineering-assistant](https://github.com/cyberkaida/reverse-engineering-assistant) | Reverse engineering of large binaries and firmware | Built to limit context use. Apache-2.0 |
| radare2 MCP | [radareorg/radare2-mcp](https://github.com/radareorg/radare2-mcp) | Reverse engineering | Has a read-only mode. MIT |
| Sculta | [wrong-nebula/sculta](https://github.com/wrong-nebula/sculta) | 3D models for printing or games | Headless Rust modeling engine with an MCP server. GPL-3.0 |
| Blender MCP | [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender) | 3D work Sculta can't do | Formerly `blender-mcp`. GPL-3.0 |
| Bambu Studio MCP | [JohanRouyer/BambuStudio-Advisor-MCP](https://github.com/JohanRouyer/BambuStudio-Advisor-MCP) | 3D printing | Analyze, slice and compare projects. Small project: vet carefully. MIT |
| Bambu printer MCP | [DMontgomery40/bambu-printer-mcp](https://github.com/DMontgomery40/bambu-printer-mcp) | 3D printing | Printer control. Must ask before every print. Several projects share this name; this is the most used. GPL-2.0 |
| Trail of Bits skills | [trailofbits/skills](https://github.com/trailofbits/skills) | Security work | The rest of the marketplace: static analysis, variant analysis, Rust review, constant-time analysis. CC-BY-SA-4.0 |
| unsafe-checker | [actionbook/rust-skills](https://github.com/actionbook/rust-skills/tree/main/skills/unsafe-checker) | Rust with `unsafe` or FFI | No license file in the repo |

## Rules

- **Never copy a third-party skill into `plugins/tolab/`.** To change one, write a new skill under a new name and note here which one it replaces.
- Install each one **once**, by one method. Two methods means duplicate skills.
- Only install from the official sources listed above.
- Adding one: run the tolab `skill-vetter` skill on its official source first and record its verdict in the PR, then add a row here, add the install step to `install.ps1` or `init-repo.ps1` (or mark it manual), and add it to the README table.
