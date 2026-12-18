---
name: io-contract
description: Pin down every input and output of a tool, script, command, API or feature into a strict written contract before anything is built. Use at the end of any grilling session (grill-me, grill-with-docs, grilling) whose plan builds something that takes input and produces output, before /to-spec, /to-tickets or any code. Also use when the user asks to define, lock or check inputs and outputs, or a contract.
---

# io-contract

Grilling settles *what* to build. This step settles *exactly what goes in and what comes out*, and writes it down so a fresh session can build and test it without asking anything.

The user is often less precise than they think. Your job is to refuse vagueness, not to fill it in. A guess you write down silently is a bug in the contract.

## When it runs

- Right after grilling ends (the user confirmed a shared understanding), whenever the plan builds something with inputs and outputs: a CLI, script, function, endpoint, hook, skill, job, file converter, device command.
- Skip it for plans with nothing to build (a trip, a decision, a purely visual change with no data in or out) and say so in one line.
- Nothing gets built, specced or ticketed until the contract is **Locked**. If the user asks to skip it, say what is still undefined and ask once to confirm. A skip is recorded in the contract file as `Status: Skipped by user`, with the open items listed.

## The interview

Reuse grilling's format: numbered questions in rounds, each with your recommended answer, worded so "yes" accepts it. Questions about one field can share a round; questions that depend on an earlier answer wait for the next round.

Finding facts is your job (existing types, file formats, APIs, the code the tool plugs into). Look them up instead of asking. Decisions are the user's.

Cover every item below for every input and every output. If an item truly does not apply, the user must say so and the contract records `n/a` with the reason.

**Each input**
1. Name, as it appears to the caller (flag, argument, field, env var, file).
2. Type and exact format: units, encoding, case, date/time format and time zone, number precision, file type and schema.
3. Source: who or what supplies it (user typing, another tool, a file path, stdin, a sensor, an API).
4. Required or optional. If optional: the exact default.
5. Valid values: ranges, allowed set, max length or size, regex or schema.
6. Missing: what happens, exactly (error text and code, or the default).
7. Invalid: what happens, exactly. Never "handled gracefully".
8. A literal example value.

**Each output**
1. Name and where it goes: stdout, stderr, a file path, a return value, an HTTP response, a message, a register, a log.
2. Type and exact format, same rigor as inputs. For text output, the exact shape (JSON schema, columns, line format).
3. When it is produced: always, only on success, only on change.
4. Exit codes or status codes, each with its meaning.
5. A literal example value.

**The tool as a whole**
1. Purpose in one sentence: "Given `<inputs>`, it produces `<outputs>`."
2. How it is invoked (command line, function signature, route, trigger, schedule).
3. Errors: every failure the user can name, each with its exact output, exit code and whether partial results are kept or rolled back.
4. Side effects: everything it writes, sends, deletes, changes or calls outside its own output. Mark each one-way door (see `## One-way doors` in CLAUDE.md).
5. Idempotency: what happens if it runs twice with the same input.
6. Limits: max input size, time limit, rate, concurrency, platforms.
7. Out of scope: inputs it will refuse and jobs it will not do.

## Strictness rules

Reject an answer and ask again, with two or three concrete options, when it contains any of these:

- Hedge words with no value behind them: "some", "etc.", "and so on", "appropriate", "reasonable", "standard", "normal", "as needed", "usually", "probably", "should be fine", "TBD", "later", "whatever".
- Behaviour with no observable result: "handle it", "deal with it", "fail gracefully", "show an error", "log it". Ask *which* text, *where*, *which* exit code.
- A type with no format: "a date", "a number", "a file", "text", "JSON". Ask which format, unit, range or schema.
- A placeholder example: `foo`, `<path>`, `...`, `x`. Examples use real-looking literal values.

When you reject an answer, say in one short line why, then give the options. Don't lecture.

## Examples are the contract's test

Before locking, write **at least three examples** with literal values, each in the form *exact input → exact expected output (including exit code and side effects)*:

1. A normal case.
2. A boundary case (empty, max size, zero, first/last value, time zone edge).
3. A failure case (missing or invalid input).

Add one more for each error and each side effect the user named. Ask the user to confirm each expected output. These become the first acceptance tests in `/to-tickets` and `/tdd`.

## The two-builder check

Before locking, check the contract the way a builder would:

- Imagine two engineers building from this file alone, without talking to anyone. Run every example through both builds in your head. Wherever the two could produce different output, error, file or side effect, the contract is still ambiguous. Turn each such spot into a question for the next round.
- Check every input appears in at least one example, and every error and output appears in at least one example.

## Writing the contract

- Write it with the template in [`contract-template.md`](contract-template.md), in English.
- Write each behaviour rule as `WHEN <condition> THE TOOL SHALL <observable result>` (or `IF <unwanted condition> THEN …`), one rule per line.
- Save it to `docs/contracts/<tool-name>.md` in the repo the tool will live in, unless that repo already keeps specs or contracts somewhere else; then follow its convention. Outside a repo, ask where to save it.
- Write the file as you go (status `Draft`), so `/clear` or a crash doesn't lose it.
- Set `Status: Locked` and the date only when all of these are true:
  - every input and output item above is filled, or `n/a` with a reason the user gave;
  - no answer breaks a strictness rule;
  - the examples cover every input, output and error, and the user confirmed each one;
  - the two-builder check finds no gap;
  - **Open questions** is empty;
  - the user said the contract is right. Show them the whole file before asking.

## After locking

- Tell the user the contract is locked, where it is saved, and which command to type next (usually `/to-spec`; only the user starts it). The spec must embed or link the contract, and its testing decisions must start from the contract's examples.
- A locked contract is settled, like an ADR. Builders never change it silently. If building shows the contract is wrong or incomplete, stop, explain the gap, and ask the user. On their yes, update the file, add a line to its **Changes** log with the date and reason, and lock it again.

## Language

Questions go in whatever language the user writes in. The contract file is always in English. Code, names and literal values stay as they are.

## Credits

The ambiguity scan and the coverage check before locking borrow from the `/clarify` command in GitHub's [spec-kit](https://github.com/github/spec-kit). The `WHEN … SHALL …` rule format is EARS (Easy Approach to Requirements Syntax), as used in [Kiro](https://kiro.dev/docs/specs/concepts)'s specs. The round format and "facts are mine, decisions are yours" come from Matt Pocock's [grilling](https://github.com/mattpocock/skills) skill, which this step follows.
