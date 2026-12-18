# Global instructions

Applies to every repo. Repo-specific commands and rules live in each repo's own `CLAUDE.md`.

## Working
- Plan in files, not in chat. Specs, tickets, `GLOSSARY.md` and ADRs live in the repo.
- When grilling settles a decision, write it to the spec issue or an ADR before the session ends. `/clear` keeps only files.
- When grilling ends on something to build that takes input and produces output, run the `io-contract` skill before `/to-spec` or any code. Nothing is built until its contract is Locked. A locked contract is settled like an ADR: never change it silently.
- Thin vertical slices. Every change is testable and reviewable alone.
- Run the repo's feedback loops (test, lint, format) before every commit. All must pass.
- If context gets long, suggest `/handoff` to a fresh session instead of pushing on.
- A pasted handoff summary has a full version in the OS temp folder (`*handoff*.md`). Read it before acting on the summary.
- User-invoked skills (`/to-spec`, `/to-tickets`, `/handoff`, `/wayfinder`, `/retro`) exist but only Thomas can start them. When one fits, tell him which to type.

## Domain language
- Terms in `GLOSSARY.md` are canonical. Never rename them.
- Decisions in ADRs are settled. Propose a new ADR instead of silently changing one.

## Comments
- Write a comment only when the code can't say why. Never restate what the code does.
- When you change code, update or delete every comment it makes wrong.
- Rust: every `unsafe` block has a `// SAFETY:` comment. Update it whenever the block changes.

## Docs
- Write a `.md` file only when Thomas asks for it or a skill produces it (grilling, `/to-spec`, `io-contract`, ADRs). No other plan, summary or notes files.
- If a `.md` file seems useful, suggest it to Thomas after the task instead of writing it.
- Edit existing docs only when your change makes them wrong.

## One-way doors
A one-way door is a change a `git revert` can't undo: deleting or rewriting data (destructive migrations, deleting files, records or branches), sending anything (emails, messages, notifications, webhooks), moving money, publishing (releases, public API or file-format changes others depend on), flashing hardware, rotating or revoking secrets. Everything else is a two-way door: reverting fixes it.
- Call it early. While grilling and in `/to-tickets`, mark every ticket that contains a one-way door as HITL (`ready-for-human`), never AFK.
- Make it two-way when you can: expand–contract migrations, a feature flag, a backup or dry run before the destructive step.
- Never walk through a one-way door yourself (send, delete real data, publish, migrate production). Stop and ask.
- Every PR states its door in `/pr`'s **Merge Danger** section. A one-way-door PR starts its title with `[one-way]` and only a human merges it.

## Git
- You may push branches and open PRs. Never force-push, `reset --hard`, delete branches or merge into `main`. I do that.
- Never commit secrets, `.env` files or `.desloppify/`.
