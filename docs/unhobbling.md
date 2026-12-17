# Unhobbling: keep the setup out of the agent's way

Every rule, review step and helper tool in this setup was added to fix something an agent once got wrong. Newer models stop making many of those mistakes, and then the fix just costs tokens and time, or pushes the agent the wrong way. This page is the checklist for finding that kind of dead weight, plus the tools that do it for you.

Source: [Unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/) (Anthropic, Dec 2026). Read the post for the benchmark numbers; this is the short version.

## Run the audits

Both come with Claude Code. Update first, because the audit guidance changes with each model.

```powershell
claude update
claude
```

| Audit | Checks | Run it on |
|---|---|---|
| `/doctor prompt-audit` | `CLAUDE.md`, skills, commands, rules files | This repo (`claude/CLAUDE.md`, `templates/`, `plugins/tolab/`) and every project repo |
| `/claude-api prompt-audit` | Prompts, tool descriptions and skills of an agent you built on the Claude API | Your own agents' repos |
| `/claude-api harness-audit` | Agent loop code: loop limits, tools, context handling, sub-agents, budgets | Your own agents' repos |

Each audit writes a report (`file:line`, what's dated, why) and a proposed diff. It changes nothing unless you ask it to. Treat the diff like any other PR: read it, keep what you agree with.

Then measure. If the project has evals or a test suite, run it before and after applying the changes and compare score and cost. The guidance doesn't fit every setup.

When to run them: after a new model comes out, after `claude update` brings a big release, and whenever an agent feels slow or over-cautious for no reason.

## Checklist

Use it when writing or reviewing a `CLAUDE.md`, a skill or an agent harness.

**Verification**
- [ ] Check finished work against clear completion criteria (tests, the Desloppify gate), once, at the end.
- [ ] Send the exact failure back to the agent and cap the retries.
- [ ] No "double-check your work" rituals and no review step after every tool call or stage. Current models check their own work.

**Effort**
- [ ] No IMPORTANT / MUST / CRITICAL to squeeze out more effort. Use the model's effort setting instead.
- [ ] No forced visible reasoning (`<thinking>` tags, "think step by step", a "think" tool). Built-in thinking does this.
- [ ] Work looks shallow? Raise effort before adding instructions.

**Process**
- [ ] Give the goal, why it matters, and what "done" looks like.
- [ ] Prescribe steps only where their order or completeness really matters (one-way doors, the commit gate).
- [ ] Every rule you keep says when it applies and why.
- [ ] Delete rules that patched an old model's habit.

**Tools**
- [ ] Prefer a few general tools (shell, SQL, files) over many single-purpose ones.
- [ ] Keep a narrow tool only when it enforces a boundary or testing shows it helps.
- [ ] No two tools that do the same job.

**Sub-agents**
- [ ] Say when delegating is worth it; don't force it.
- [ ] No fixed sub-agent roles that mirror an org chart. Let the agent split work by the context each part needs.

**Time and budget**
- [ ] Show the agent the real time and token limits it has, and whether to finish fast or use what's there.
- [ ] Don't set budgets smaller than the job; keep hard limits only as a backstop.
- [ ] If it stops early, name the kinds of stops to avoid, but keep the approvals that must stay (one-way doors).
- [ ] Unattended runs (like the daily health PR) get a way to report problems: a missing file, a failing credential, a tool that silently failed.

## What stays

Unhobbling is not "remove every rule". Keep the ones that protect something:

- One-way doors, the git rules and no-secrets rules in `claude/CLAUDE.md`.
- The Desloppify gate: it's a completion check, not a ritual.
- Approvals a human has to give.

Re-run the audits as models improve. What counts as too much structure keeps moving.
