---
name: mutation-test
description: Check whether tests would catch a bug by mutating the changed Rust code with cargo-mutants. Probe runs it on Full-rigor tickets after the tests pass. Use when asked how strong a change's tests are.
---

# Mutation test

Needs `cargo-mutants` (`cargo install --locked cargo-mutants`). If it's missing, stop and say so.

1. Write the ticket's diff to a file outside the repo, for example `git diff origin/main > "$TMP/changes.diff"`.
2. Run `cargo mutants --in-diff "$TMP/changes.diff"`. Add `--package <name>` in a workspace. Keep `mutants.out/` out of git.
3. Read `mutants.out/missed.txt`. Each line is a change to the code that every test still passed.

Report each missed mutant as `file:line` and what changed, and say which test case from the plan would catch it. Missed mutants are test gaps for Mold to close, not code for Rivet to change. Timeouts and unviable mutants are not gaps.

`--in-diff` only covers mutants in changed code, not code whose testing the change weakened elsewhere. Run a full `cargo mutants` before a release.
