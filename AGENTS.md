# Working in tolab-ai

Read claude/CLAUDE.md for the shared workflow and approval boundaries. Keep this toolkit free of machine paths and personal configuration. Use Archify for diagrams.

Use the astra skill for implementation iterations. Run the Python checks from the repository root before finishing.

- python -m unittest discover -s tests
- python -m unittest discover -s plugins/tolab/hooks

Check changed PowerShell scripts with PSScriptAnalyzer when available. Keep the existing Claude setup working.

## Rigor level

Rigor: Standard

Follow the Astra skill's testing and review rules for this level. A user override applies to the current task only. Fix required issues, report unrelated ones without changing them and list checks that did not run.
