---
name: secret-scan
description: Find committed or staged secrets with gitleaks. Use before every commit (staged changes), on a repo's first review or before making a repo public (full history), and to install a gitleaks pre-commit hook.
---

# Secret scan

Needs `gitleaks` 8.19 or later on `PATH` (releases at github.com/gitleaks/gitleaks/releases). If it's missing, stop and say so; don't install it yourself.

Always pass `--redact` so no secret is printed into the session.

- **Staged changes, before a commit:** `gitleaks git --pre-commit --staged --redact --verbose`
- **Full history:** `gitleaks git --redact --verbose`
- **Files outside git:** `gitleaks dir --redact --verbose <path>`

Exit code 0 means clean, 1 means a finding. Report each finding as file, line, commit and rule, never the value.

## Pre-commit hook

When the user agrees, write `.git/hooks/pre-commit` (Git for Windows runs it too):

```sh
#!/bin/sh
exec gitleaks git --pre-commit --staged --redact --verbose
```

## On a finding

Never commit it. If it's only staged, unstage it and move the value to an ignored `.env` or the OS secret store. If it's already in history, tell the user the secret must be rotated first: rewriting history doesn't make a pushed secret safe, and the rewrite itself is theirs to do. A false positive goes in `.gitleaksignore` by its fingerprint, with the user's OK.
