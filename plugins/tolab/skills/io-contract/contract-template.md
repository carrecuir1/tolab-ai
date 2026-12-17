# Contract: `<tool-name>`

Status: Draft | Locked | Skipped by user
Locked on: YYYY-MM-DD
Spec: link to the spec issue once `/to-spec` creates it

## Purpose

Given `<inputs>`, it produces `<outputs>`. One sentence.

## Invocation

How it is called: exact command line, function signature, route and method, trigger or schedule.

```
<exact call, with real-looking values>
```

## Inputs

| Name | Type and format | Source | Required | Default | Valid values | If missing | If invalid | Example |
|---|---|---|---|---|---|---|---|---|
| | | | yes / no | value or n/a | | exact result | exact result | literal value |

Formats are exact: units, encoding, date/time format and time zone, precision, schema.

## Outputs

| Name | Destination | Type and format | Produced when | Example |
|---|---|---|---|---|
| | stdout / file path / return / response / … | | always / on success / on change | literal value |

### Exit or status codes

| Code | Meaning |
|---|---|
| 0 | |

## Behaviour rules

One rule per line, each with an observable result:

- WHEN `<condition or event>` THE TOOL SHALL `<exact observable result>`.
- IF `<unwanted condition>` THEN THE TOOL SHALL `<exact observable result>`.

## Errors

| Condition | Output (exact text and destination) | Code | Partial results kept or rolled back |
|---|---|---|---|

## Side effects

| What it writes, sends, deletes, changes or calls | One-way door? | Notes |
|---|---|---|

Idempotency: what happens when it runs twice with the same input.

## Limits

Max input size, time limit, rate, concurrency, supported platforms. `n/a` needs a reason.

## Out of scope

Inputs it refuses and jobs it does not do.

## Examples

Each example is an acceptance test. Literal values only, no placeholders.

### 1. Normal case

Input:
```
```
Expected output (and exit code, files, side effects):
```
```

### 2. Boundary case

### 3. Failure case

## Open questions

Must be empty before `Status: Locked`.

## Changes

| Date | Change | Reason |
|---|---|---|
