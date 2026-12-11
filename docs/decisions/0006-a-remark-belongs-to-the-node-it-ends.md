# 0006. A remark belongs to the node whose line it ends

**Status:** proposed for review. Closes the gap filed as [#85](https://github.com/warp-lang/warp/issues/85). Moves no contract version: the tree is [grammar.md](../grammar.md) §7's, and the contract's objects — diagnostics, patches, revisions — do not change shape.

## Decision

A remark is prose about one line of code ([grammar.md](../grammar.md) §2.1), and the tree records *which* node's line it ends rather than a list of remarks per item:

- **Every node that owns a line owns its remark.** A `let`, an assignment, a `return`, a `break`, a `continue`, an expression statement, a field, a variant, and a `match` arm each gain `remark`, optional.
- **A multi-line node owns one remark per line it owns.** An item owns its first line (`remark`) and, when it prints a closing brace, its last (`close_remark`): a function's header reads `fn f() -> T { // note`, and a `type`'s closing `}` is the type's own line.
- **A block owns its trailing value's line and its own `}`.** `Block` gains `value_remark` and `remark`, so `x // note` as a block's value and `} // note` are both representable.
- **Doc text is unchanged.** A run of `//` above an item is still the item's `doc` and has one place in the tree.

Concretely, §7's table gains one optional field on the rows that print a line, and two on the rows that print several.

## Why

- **The alternative is a collision between two different programs.** A flat `remarks` list cannot say whether `// note` ended `let x = 1` or `let y = 2`, so those two programs are one tree, one digest, and one patch target. [identity.md](../identity.md) §2 derives an item's ID from its serialization and design Q1 calls the text and the tree equivalent; a tree that erases which line a comment was on makes both claims false, and makes a reviewer approving a digest approve a program that does not exist.
- **The printer already promises this.** §8 rule 6 says a remark prints "at the end of its line". A promise the tree cannot keep is either a lie in the specification or a rule with no input that exercises it; both are worse than a field.
- **It is where Rust's formatter landed**, for the same reason: a comment's position relative to code is data, and a formatter that keeps comments must keep that data.
- **It costs review, not tokens.** The language's token cost is unchanged — `remark` is a tree field, not syntax — and a program with no remarks serializes with the field absent, which is what §7's "no whitespace, keys in the order the table lists them" already requires of optional parts.

## Consequences

- **grammar.md §7** names `remark`, `close_remark`, and a block's `value_remark` on the rows that own those lines.
- **grammar.md §2.1** says the anchoring rule in the prose that defines a remark, so the tree's shape and the lexical rule cannot drift apart again.
- **`warpboot`** attributes each remark to the node it ends while parsing, and prints it at that line's end. Two programs that differ only in where a remark sits no longer print the same, and milestone 5's digests no longer collide on them.
- **A remark on a line no node owns is `WARP-E0003 misplaced-comment`.** The lines a remark may end are the ones §7 can name: an item's first and last line, a field, a variant, an arm, a statement, a block's trailing value. A remark after a compound expression's opening brace — `if c { // note` — or after `} else {` has no owner, so it is misplaced. That is a restriction §2.1 did not previously state, and it is the price of a tree that never has to guess: the alternative is a remark the tree stores without saying where it was.
- **`warp/tests/README.md`'s note that no case has a remark** stops being true: the corpus gains an example whose remarks sit on two different statements, which is the case that would have caught the collision.

## Alternatives considered

- **A remark names its node by path** — `remarks: [{ after: "body.1", text }]`. Rejected: it puts a structural path inside a tree that §7 otherwise keeps flat, and every node would need a path syntax the rest of the serialization does not have. A field on the node says the same thing with no new vocabulary.
- **Drop remarks from the tree and the language**, keeping doc text above items and prose in `instruction` items. Rejected: §2.1 exists to keep prose *about a line* where a reviewer will see it — at that line — and an `instruction` names items rather than lines. The rule that produced remarks would lose its object.
- **Keep the flat list and let the printer choose a line.** Rejected: that is what a first implementation does when the tree cannot answer, and it is exactly the erasure this decision removes.
- **Comments as a separate side-channel keyed by span.** Rejected: a tree with no spans ([grammar.md](../grammar.md) §7) would need one back, and [decision 0005](0005-a-span-names-an-item-or-a-file.md) gives spans to diagnostics rather than to trees.

## What would reverse it

If a node ever prints on several lines *inside* its own line — the printer never wraps, so this only happens if §8's rule 5 is reversed — a single `remark` per node stops being enough, and the field becomes a map from line index to remark. That is a change to the printer's rules rather than to this decision's premise.
