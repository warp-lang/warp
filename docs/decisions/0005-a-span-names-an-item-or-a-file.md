# 0005. A span names an item's text or a file's

**Status:** proposed for review. Closes the gap filed as [#49](https://github.com/warp-lang/warp/issues/49), and moves the contract to `2.0.0` because it changes the shape of an object rather than adding to it.

## Decision

A diagnostic's `span` says where the problem is, and there are two places a problem can be before a tree exists:

```json
{ "item": "w1:7k3q9r2mx8tb0c4vdh5n6s1pa", "from": 118, "to": 131 }
{ "file": "lexer/scan.warp", "from": 0, "to": 3 }
```

- **The item case is unchanged.** Offsets are into that item's printed form, counted in bytes, which is what a patch, an editor, and a review comment can address.
- **The file case is new.** Offsets are into the file's *normalized text*: UTF-8, with `\r\n` normalized to `\n` ([files.md](../files.md) §1). A file that is not UTF-8 at all has no normalized text, so its offsets are into its raw bytes and the only diagnostic it can produce is `WARP-E0009`.
- **A diagnostic's top-level `item` is present exactly when its span is an item's**, and absent when the span is a file's. The repetition of the ID in both `item` and `span.item` stays, so a client can index either without parsing the other.
- **A file-level diagnostic carries no `fix`.** The replacement language addresses items ([contract §4](toolchain-api.md)), so there is nothing a fix could name. Three codes therefore stop offering one: `WARP-E0010 byte-order-mark`, `WARP-E0011 missing-final-newline`, and `WARP-E0016 missing-module-declaration`. Each is a one-line repair a person or an agent makes in a text editor, and each is named in the message.
- **The class is the codes'**, not the object's: `WARP-E00xx` are the file and syntax class ([diagnostics.md](../diagnostics.md) §2), and every code in it may appear with either span — a syntax error inside an item points at the item, one that a file cannot be parsed into an item for points at the file.

The contract goes to **`2.0.0`**. That is what the versioning rule costs on its first use: a client written against `1.0.0` may read `item` unconditionally and would fail on a file-level diagnostic, so this is a breaking shape rather than an addition ([versions.md](../versions.md) §2). Nothing implements `1.0.0`, which is why the cost is a number rather than a migration — and it is better to pay it than to make the first contract change the exception that proves the rule has no teeth.

## Why

- **The alternative is a lie of some kind.** An implementation could invent an item ID for a file, which the identity rules forbid (an item is a function, type, error, constant, instruction, or skill — [identity.md](../identity.md) §2); or it could omit a required field, which breaks every strict client; or it could report the eight file-level codes as plain text, which removes them from the catalog and from the parity rule at the moment they are the only diagnostics that exist.
- **These are the first diagnostics a compiler can produce.** [`files.md`](../files.md) §5 defines eight conditions that are decided by bytes: not UTF-8, a byte order mark, no final newline, a stray carriage return, a bad file name, two files with one module path, an unknown manifest key, no `module` item. The bootstrap wants them before its parser, because they are what a caller hits when a file was saved wrong — and a lexer's first errors arrive before any item is known too.
- **Two span shapes, one vocabulary.** A client renders "somewhere in this item" and "somewhere in this file" with the same code, severity, template, and parameters; only the address differs. A second array of findings would have duplicated every other field and forced every client to merge two lists.
- **The fix cost is small and visible.** No fix is offered where none could be applied, and the catalog says so in the column that already exists ([diagnostics.md](../diagnostics.md) §4).

## Consequences

- **`toolchain-api.md` §6** gains the file case, the rule about when `item` is absent, and the no-fix rule for file-level diagnostics; its header and every example move to `contract: "2.0.0"`.
- **`files.md` §5** loses three fixes and gains the reason.
- **`diagnostics.md` §3** records "none" for the three codes and says why in the row.
- **`warpboot` states `2.0.0`** in its contract constant and its tests, and its lexer can report `E0001 bad-escape` and `E0012 invalid-character` against a file before any item exists.
- **The parity rule compares spans too**, so both implementations must normalize line endings before computing a file offset. That is stated in the decision rather than discovered by a difference between Windows and Linux.

## Alternatives considered

- **A synthetic item per file**, so that every span stays item-relative. Rejected: an item is a thing with an identity that survives renames and is patched by reference. A file is addressed by its path, which changes when it moves, and giving files item IDs would make every file move a delete and a birth in the identity journal.
- **A second array of file findings in the check response.** Additive, so a `MINOR` — and rejected because it duplicates `code`, `severity`, `message`, `docs`, and `related` under a second name, and every client that renders diagnostics would have to merge two lists to get one ordered answer.
- **No file-level diagnostics: refuse the file with an exit code and a sentence on stderr.** Rejected: it removes eight catalogued codes from the contract, and it makes the first thing a compiler says about a broken checkout unparseable by the agent that produced it.
- **A file edit operation in the replacement language**, so that the three repairs stay machine-applicable. Rejected as premature: a text edit is the operation the contract exists to avoid, and a newline is not worth reopening that. If file-level repairs become common, this is the alternative to come back to.

## What would reverse it

If a client ever needs to address a *range of files* — a module-level warning that covers several — the file case's single path is not enough, and the span becomes a third shape rather than growing a list. And if the file edit turns out to be needed after all, the no-fix rule is the part that changes, not the span.
