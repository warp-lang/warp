# 0024. A binary operator's operand is typed from its left neighbour

**Status:** proposed for review. Closes [#238](https://github.com/warp-lang/warp/issues/238). What it settles is which of a binary operator's two operands the position requires, which [types.md](../types.md) §7 leaves open: it says arithmetic, bitwise operators, and comparison are "between values of the same type", and [diagnostics.md](../diagnostics.md) §3 says `E0101` "carries `types.expected` and `types.found`" — neither says which operand's type is `expected`. It decides that the left operand's type is the one the right operand's position requires, so `a + b` with `a: Int` and `b: U32` is `types.expected` `Int` and `types.found` `U32` with the fix casting `b`. It holds for every binary operator whose two operands must agree — arithmetic, bitwise `&`, `|`, and `^`, and comparison — and not for `<<` and `>>`, whose operands need not agree. Moves no contract version: the same programs raise `E0101`, the object's fields are the ones §6 already defines, and the fix is still a cast of the found expression to `types.expected`; what moves is a value the specification had not fixed, which [versions.md](../versions.md) §7 prices as a clarification rather than as a code's meaning changed. Moves no language version: `VERSION` reads `0.1.0`, the whole specification as it stands and implemented nowhere, and no grammar form is added, removed, or retyped. Moves no digest: no node's keys or values change. Adds no code and retires none: `E0101`'s condition is unchanged, and the record says which operand is the one it reports. Changes no corpus case: `tests/0026-type-mismatch-arithmetic` already pins this reading, and the cases that reach the other positions are [#237](https://github.com/warp-lang/warp/issues/237).

## The question

[types.md](../types.md) §7 states the requirement three times and never the direction:

- "Arithmetic is between values of the same type, so `Int + U32` is `WARP-E0101 type-mismatch` with a fix that inserts a cast."
- "Bitwise `&`, `|`, `^`, `<<`, and `>>` are defined on `Int` and `U32` between two values of the same type."
- "Comparison `==`, `!=`, `<`, `<=`, `>`, `>=` is between values of the same type."

[diagnostics.md](../diagnostics.md) §3's row names the two fields and not their contents: "An expression's type is not the type its position requires …; carries `types.expected` and `types.found`". For an argument, a return value, a `let` annotation, a condition, or a contract clause the position itself writes the type, so there is nothing to choose. For a binary operator's operands the position is the other operand, and nothing says which one is the position and which one is in it.

The parity rule makes that a defect rather than a gap in the prose. [toolchain-api.md](../toolchain-api.md) §6 compares `types.expected` and `types.found` exactly, so for `a + b` with `a: Int, b: U32` one implementation may emit `Int`/`U32` with a cast on `b` and the other `U32`/`Int` with a cast on `a`, and both obey every sentence the specification writes. The case object is decided by whoever wrote the checker first, which is the outcome [repositories.md](../repositories.md) §4 exists to prevent.

## Decision

**For a binary operator whose two operands must agree, the left operand's type is the type the right operand's position requires.**

- **Which operators.** Arithmetic's `+`, `-`, `*`, `/`, and `%`; bitwise `&`, `|`, and `^`; and comparison's `==`, `!=`, `<`, `<=`, `>`, and `>=`. `<<` and `>>` are not among them, because their operands need not agree — the count is a `U32` whatever the value's type is ([grammar.md](../grammar.md) §5) — so a shift has no two types to choose between.
- **What the diagnostic says.** The left operand is typed first and its type is `types.expected`; the right operand's type is `types.found` when the two differ. For `a + b` with `a: Int` and `b: U32`, that is `Int` and `U32`.
- **What the fix does.** It casts the right operand to the left one's type: `a + (b as Int)`. The rule for every other position is unchanged — the fix casts the found expression to `types.expected` — and this record only says which expression is the found one here.
- **A chain reads left to right.** `a + b + c` is `(a + b) + c`, so `a + b` is typed first and `c`'s position requires its type, which is `a`'s. Each operator's row is decided by what is already to its left, so no row needs an operand that comes later.
- **The result's type is not part of this.** Arithmetic and bitwise operators yield their operands' type, and comparison yields `Bool` (§7, [grammar.md](../grammar.md) §5). The rule is about which operand's type an operand's *position* requires, and it is why `a == b` with `a: Int` and `b: U32` reports the same two strings a `+` would.
- **A position that is not an operand is unchanged.** An argument, a return value, a `let` annotation, a condition, and a contract clause write the type the position requires, and `types.expected` is that type. Nothing about them moves.

## Why

- **It is the reading that needs no lookahead.** If the right operand were the position, `a + b + c` would require `c`'s type at `a`'s position, so a reader — and an implementation that types an expression as it builds it — would have to reach the end of the chain before deciding the start of it. Left to right is the order the grammar's precedence already gives the tree ([grammar.md](../grammar.md) §5), and it makes each row decidable from the row to its left.
- **It is one rule for every position, not a second one for operands.** [diagnostics.md](../diagnostics.md) §4.4 says a fix is offered where applying it can be promised, and every fix in the contract casts the found expression to `types.expected`. The left operand being the expected type is what keeps that sentence true here; the other reading makes the fix cast the *expected* expression instead, which is the same repair written backwards and a second rule for a client to know.
- **It is what the diagnostic already says.** `E0101` reports "an expression's type is not the type its position requires". The right operand is the expression that is not the left operand's type; calling the left one "found" would report the operand that is already right.
- **It is what the reference implementation does.** `warpboot` reads the left operand as the required type and emits `{"expected": "Int", "found": "U32"}` with the cast on the right (`warpboot`#79), and `tests/0026-type-mismatch-arithmetic` pins it. A record that ruled the other way would make the first verified case in the corpus wrong on the day it lands, for a reading no sentence asks for.
- **A reader's expectation runs that way.** `Int + U32` is read as "an `Int`, plus a `U32`", and a language that refuses the sum because the second value is not the first one's type is refusing the second value, not the first.

## The alternatives that lost

- **The right operand is the position's type.** Then `a + b` with `a: Int, b: U32` is `types.expected` `U32`, `types.found` `Int`, and the fix casts `a`. It costs the chain: `a + b + c` cannot be typed left to right, because the leftmost operand's type is only known after the rightmost, and it makes every such row depend on the whole chain rather than on its left neighbour. It also flips `0026`'s two fields and its fix, and it is not what the reference implementation does.
- **Whichever operand is "wider", or the numeric promotion of the two.** §2 says there is "no implicit widening, narrowing, or sign change", so there is no order to promote by, and `Int` and `U32` are not ordered by width anyway: both are 32 bits, and only the sign differs.
- **Report the pair as `types.found`.** `types.found` would be a rendering of two types, and §9's table has no form for one — it renders a type, not a pair — so the field would carry prose the parity rule compares exactly and no client can parse.
- **Leave it to the implementations.** That is today's state. The parity rule cannot be met in it, and the first two implementations disagree on the first program that mixes numeric types.

## What would reverse this

- **A rule that an operand's type is decided by the operator rather than by its neighbour.** If a future operator had a fixed result type that both operands had to meet — the shape a generic `fn` with a bound would have, and §5 has no bounds — the position would be the operator's type and neither operand would be "the expected one". No operator in the language has that today.
- **A diagnostic that reports the pair rather than one expression.** If `E0101` were retyped to carry an operator's two operand types — a contract `MAJOR` — the question would disappear rather than be answered, and the record would go with the field.
- **A second implementation that reads it the other way and a specification change that prefers it.** [repositories.md](../repositories.md) §4 decides a parity disagreement by the specification, not by the older implementation, so this record could be superseded; nothing in the text argues for the other reading, so it would be a new decision and not a correction of this one.

## What this does not decide

- **How an untyped integer literal operand is fixed.** §7's first bullet already says a literal is untyped until its context fixes it, and this record adds no rule for it: it says which operand's type a position requires, not how a literal gets one. [#245](https://github.com/warp-lang/warp/issues/245) owns the interaction, because `1 + n` with `n: U32` is decided by §7's literal rule and by nothing here.
- **A cast's direction in any other position.** An argument, a return value, a `let` annotation, a condition, and a contract clause write the type the position requires, so the fix's direction is already determined there and no choice exists.
- **`<<` and `>>`.** Their operands need not agree, so no row of theirs has two types to choose between. What a shift of a mismatched count is, if anything, is §7's and [grammar.md](../grammar.md) §5's existing rule and is not touched here.

## What it binds

- **[types.md](../types.md) §7**: one bullet stating the rule for every binary operator whose operands must agree, with the `Int + U32` example's two fields and the side the cast goes on, and naming the operators it covers.
- **[diagnostics.md](../diagnostics.md) §3**: `E0101`'s condition column names a binary operator's right operand among the positions, and its fix column says which operand the cast goes on. The template, the parameters, and the governed-by cell do not change.
- **[diagnostics.json](../diagnostics.json)**: regenerated from §3 by `tools/diagnostics_catalog.py`. No code, template, parameter, or fix boolean moves — the fix column still begins "insert a cast" — so the file's content is unchanged.
- **`warpboot` and `warpc`**: each types a binary operator's left operand first, reports the right operand's type against it, and casts the right operand. `warpboot`#79 already does; `warpc` inherits the rule when it checks expressions.
- **[#237](https://github.com/warp-lang/warp/issues/237)**: the corpus cases, which `0026-type-mismatch-arithmetic` already carries for this position and which need no change.
