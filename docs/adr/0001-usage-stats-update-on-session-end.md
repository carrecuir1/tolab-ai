# Usage stats update on session end, and are never auto-committed

The tolab plugin logs every tool and skill call to a local journal (`~/.claude/journal/YYYY-MM.jsonl`). The stats built from it are kept in git, so they can be compared over time: `<repo>/.claude/ai-usage.json` for each project, and `docs/ai-usage.json` in tolab-ai for all projects.

The stats must stay current without the user running anything. So a `SessionEnd` hook rebuilds both files from the journal when each session ends. The readable report is separate: the user asks for it with `/generate-report`.

The hook writes files but never commits them. An automatic commit would land on whatever branch happens to be checked out, sometimes `main`, which breaks the git rules in `claude/CLAUDE.md`. The stats go in with the next normal commit, on a branch.

## Consequences

- `ai-usage.json` often shows as modified, including on branches about something else. That is expected. Commit it with the change at hand or leave it.
- The hook finds tolab-ai through `TOLAB_AI_DIR`, because the plugin runs from a cached copy. Without it, only the project's file is written.
- The journal is local, so the stats assume one machine. A second machine would overwrite the files with its own counts.
- Tool inputs are never logged, so the journal and the stats can't leak secrets.
