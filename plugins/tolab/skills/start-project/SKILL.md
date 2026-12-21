---
name: start-project
description: Kick off a new project or large feature with the Tolab Industries roles. Atlas asks where tickets go, grills the user, writes AGENTS.md, CLAUDE.md and PLAN.md, gets the plan approved and files the tickets, then hands the build to Forge. Skip for small one-off edits.
---

# Start project

Run this as Atlas (`claude --agent tolab:atlas`), because it needs the user's answers. Atlas plans and approves. Forge and the other roles build.

## 1. Preflight

Stop and report if one fails:

- `ANTHROPIC_API_KEY` is not set, so Claude Code uses the subscription. Report only set or not set. Never print a value.
- `git status --short` is clean, or this is a new folder.

## 2. Ask where tickets go

Always ask, even in an existing repo:

1. **GitHub issues** in the project's repo (default).
2. **Files**, one `.tasks/NN.md` per ticket.

For GitHub, check `gh auth status` and the `origin` remote. If there is no GitHub repo yet, propose a private one with `gh repo create <name> --private --source . --remote origin` and create it only after the user says yes. Without a repo, fall back to files and say so.

## 3. Define the project

1. Ask at most 5 questions: goal, what is out of scope, stack, constraints, how we know it works. Then ask the rigor level: Light, Standard or Full.
2. Run the `tool-scout` skill and show its suggestions. Anything the user wants that isn't installed goes through `skill-vetter` first.
3. Grill until the plan is shared, then run `io-contract` for anything with inputs and outputs.
4. Write these files. If one exists, add what is missing instead of overwriting it.
   - `AGENTS.md`: architecture, conventions, build and test commands, `Rigor: <level>` and `Tickets: github` or `Tickets: files`.
   - `CLAUDE.md`: first line `@AGENTS.md`.
   - `PLAN.md`: the table below.
5. Show the plan and wait for the user's approval before any ticket or code.
6. Commit the approved files. In a repo that already has a `main` branch, commit on a branch and open a PR.

| # | Ticket | Files | Done when (command) | Rigor | Status |
|---|--------|-------|---------------------|-------|--------|

Every ticket needs a command that proves it is done. In the Ticket column, link the issue or the `.tasks` file.

## 4. File the tickets

One brief per ticket: goal, files allowed, the locked io-contract excerpt, acceptance examples, done-when command, rigor level, and HITL for any one-way door. A fresh session builds from the brief alone. Run Atlas's ready check on each brief and close its gaps before filing.

- GitHub: `gh issue create --title "NN: <ticket>" --body-file <brief>`, labelled `ready-for-agent`, or `ready-for-human` on HITL tickets.
- Files: write `.tasks/NN.md` with a `Ready: yes` line.

## 5. Hand off

Tell the user to start Forge in a fresh session: `claude --agent tolab:forge`. Forge runs the tickets in PLAN.md order with Probe, Mold, Rivet, Ledger, Warden, Sentinel and Tracer, and escalates scope or design questions back to Atlas.

## 6. Log and retro

Ledger adds one row per finished ticket to `ROUTING_LOG.md`:

| Date | Ticket | Roles and models | Passed first try | Fix rounds | Notes |
|------|--------|------------------|------------------|------------|-------|

After 10 tickets, Atlas reads the log and proposes changes to the roles or their effort levels.

Before the user clears context, do a short retro and update PLAN.md so a fresh session can continue.

Every summary that ends a run, Forge's or yours, closes with 2 to 4 skills to run next and one line each on why they help this project, such as `/retro`, `desloppify scan --path .`, `/improve-codebase-architecture`, `/quiz-me`, the `security-audit` skill's full audit, or `/be-delusional` for speed, cleanup or test work that a benchmark or test suite can prove.
