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
| Playwright MCP | [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp), via [claude-plugins-official](https://github.com/anthropics/claude-plugins-official) | Drive a real browser to validate review and approval flows end to end, offline against a local build | Machine plugin | `install.ps1` (`playwright@claude-plugins-official`) |
| PyMuPDF | [pymupdf/PyMuPDF](https://github.com/pymupdf/PyMuPDF) | Local PDF rendering and inspection: render schematic pages, search text, crop regions as evidence images. Fully offline. AGPL v3 | Per project (Python library) | Manual: `pip install --upgrade pymupdf` in the project's venv |
| MarkItDown | [microsoft/markitdown](https://github.com/microsoft/markitdown) | Optional: convert PDF, Word, Excel, PowerPoint and more to Markdown for agents to read and index. Also ships `markitdown-mcp` | Per project (Python library + CLI) | Manual: `pip install 'markitdown[all]'` (or only the formats you need, e.g. `'markitdown[pdf, docx, pptx]'`) |

## Rules

- **Never copy a third-party skill into `plugins/tolab/`.** To change one, write a new skill under a new name and note here which one it replaces.
- Install each one **once**, by one method. Two methods means duplicate skills.
- Only install from the official sources listed above.
- Adding one: run the tolab `skill-vetter` skill on its official source first and record its verdict in the PR, then add a row here, add the install step to `install.ps1` or `init-repo.ps1` (or mark it manual), and add it to the README table.
