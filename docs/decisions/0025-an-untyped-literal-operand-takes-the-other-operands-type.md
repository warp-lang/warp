# 0025. An untyped literal operand takes the other operand's type

**Status:** proposed for review. Closes [#245](https://github.com/warp-lang/warp/issues/245). What it settles is the row [decision 0024](0024-the-left-operand-is-the-expected-type.md) left to this issue: [types.md](../types.md) §7 types a binary operator's operand from its left neighbour, and §7's first bullet says an integer literal is untyped until its context fixes it, so `1 + n` with `n: U32` is an operand whose position writes a type the literal has not got. It decides that a literal operand takes the type the other operand has, that two literal operands leave `Int` by §8's default, and that a literal the other operand's type cannot hold is `WARP-E0203 literal-out-of-range`, which already exists, at the literal. Moves no contract version: no code is added, retired, or retyped, and `E0101` and `E0203` keep the conditions [diagnostics.md](../diagnostics.md) §3 gives them; what moves is a value the specification had not fixed, whether the other operand is a literal's context, which [versions.md](../versions.md) §7 prices as a clarification rather than as a code's meaning changed, the same reading 0024 pays for. Moves no language version: `VERSION` reads `0.1.0`, the whole specification as it stands and implemented nowhere, and no grammar form is added, removed, or retyped, because `1 + n` parses today and the question is what a checker does with it. Moves no digest: no node's keys or values change. Changes no corpus case that exists — [`tests/0026-type-mismatch-arithmetic`](../../tests/0026-type-mismatch-arithmetic/) types both operands in the signature and is untouched — and adds the two [corpus.md](../corpus.md) §7 asks for in the change that decides a behavior: [`examples/literal_operand`](../../examples/literal_operand/) for the accepted row and [`tests/0028-literal-operand-out-of-range`](../../tests/0028-literal-operand-out-of-range/) for the `E0203` row.

## The question

[types.md](../types.md) §7 states the two rules and never their interaction:

- "An integer literal is untyped until its context fixes it: `let n: U32 = 1` is a `U32`, `let n = 1` is an `Int`, and a literal outside its type's range is `WARP-E0203 literal-out-of-range`."
- "**A binary operator whose operands must agree is typed from its left operand.** … the left operand is typed first and its type is the one the right operand's position requires."

For `1 + n` with `n: U32`, the left operand is a binary operator's left operand, so 0024's rule says its type is the one the right operand's position requires; but the left operand is a literal, so it has no type to be that. "Its context" names an annotation, an argument, a return value, a condition, and a contract clause, and says nothing about the operand beside it. Two readings are representable and both obey every sentence:

- the literal is fixed to `U32` by `n`, so the row is two `U32`s and no code fires;
- the literal is `Int`, §7's default for a context that is silent, so the row is `WARP-E0101 type-mismatch` with `types.expected` `Int`, `types.found` `U32`, and a fix casting `n`.

The parity rule makes that a defect rather than a gap in the prose. [toolchain-api.md](../toolchain-api.md) §6 compares `types.expected` and `types.found` exactly, so one implementation may accept the row and the other refuse it, and the one that refuses may put `Int` in either field. No corpus case pins either reading: `tests/0026-type-mismatch-arithmetic` types both operands in the signature, so the literal never reaches an operand position.

## Decision

**An operand that is an untyped integer literal takes the type the other operand has.**

- **Which literals.** An integer literal standing as an operand of `+`, `-`, `*`, `/`, `%`, `&`, `|`, `^`, `==`, `!=`, `<`, `<=`, `>`, or `>=` — the operators 0024 names, because they are the ones whose two operands must agree.
- **What the row is.** `1 + n` with `n: U32` is two `U32`s and is accepted. So is `n + 1`: this rule decides the literal's type and not the row's direction.
- **When both operands are literals.** Neither has a type to give, so both take §8's default and the row is an `Int` row: `1 + 2 + n` with `n: U32` is `E0101` with `types.expected` `Int` and `types.found` `U32`, because `1 + 2` is decided before `n` is reached (0024's chain rule).
- **When the type cannot hold the literal.** `4294967296 + n` with `n: U32` is `WARP-E0203 literal-out-of-range` at the literal, which is §7's first bullet's code and its span. It is not also `E0101`: one mistake is one code.
- **A shift is not one of them.** `<<` and `>>` are outside 0024's rule because their operands need not agree, and the count is a `U32` whatever the value's type is ([grammar.md](../grammar.md) §5). A literal count is therefore a `U32` and never its neighbour's type.
- **Every other position is unchanged.** An annotation, an argument, a return value, a condition, a contract clause, and a tuple member write the type they require, and §7's first bullet types the literal there as it always has.

**How this does not contradict 0024.** The two rules answer different questions. 0024 decides which of two known types a row is reported by, and a row whose operands have different known types still reports its right operand against its left one. This rule decides how an operand that has no type of its own acquires one. A literal has no type for 0024's rule to pick, so that rule has no answer for the row and this one supplies the missing operand; once both operands have a type, 0024's rule applies unchanged. No row has two answers.

## Why

- **It is what the sentence already promises.** §7's first bullet says a literal is "untyped until its context fixes it", and the operand beside it is a context that fixes it. The other reading has to read that bullet's examples as a closed list, which the bullet does not say, in order to conclude that a `U32` written against a literal does not reach it.
- **It is the reading that keeps constant arithmetic usable.** Under the alternative, `4294967295 & mask` with a `U32` mask is `E0101` and needs `(4294967295 as U32) & mask`; so does `n * 2` in every function that is not `Int`-typed. The language would make its own constants unspellable in operand position, and would ask the author to spell a conversion for a value whose type the row already writes.
- **It needs no lookahead.** The row is decided by the pair, and a literal neither requires a type of its neighbour nor blocks one: `1 + n + m` types `1 + n` first, which needs `n` and not `m`. 0024's argument for left-to-right — that each row is decidable from what is already to its left — survives, because this rule only ever derives the literal from an operand that is typed anyway.
- **It leaves the diagnostic's direction alone.** The fix is still a cast on the found expression (0024's Why), so a client knows one rule for every row. The alternative changes which rows are refused, not that direction: `a + b` with `a: Int` and `b: U32` keeps the cast on `b` either way.
- **It is one rule, not a default per operator.** `+`, `&`, and `==` behave alike, so a reader who learns `1 + n` knows `1 & n` and `n == 1` without asking which operator they are looking at.

## The alternatives that lost

- **The literal is `Int` and the row is `E0101`.** `1 + n` with `n: U32` becomes `types.expected` `Int`, `types.found` `U32`, with a fix casting `n` — the second reading the issue records. It costs the constant: every literal operand of a `U32` row needs a cast, and the fix it offers makes the code longer without making the program clearer. It also reads "its context" as a closed list of positions that write types, which the bullet does not say, and it makes the default `Int` apply to a literal that a type is in fact written against.
- **Widen the row to a numeric type both operands promote to.** §2 says there is "no implicit widening, narrowing, or sign change", so there is no promotion order to pick, and `Int` and `U32` are the same width with different signs (0024's rejected alternative).
- **Let the literal take the smallest type that holds it.** That needs an order over `Int`, `U32`, and their widths to search, which §2 does not give, and it would make `1` a `U32` beside a `U32` for a reason other than the row that wrote the `U32`.
- **Give an integer literal a type of its own until something fixes it** — an inference variable with a default, as some languages have. That is a larger change than this row: it makes every literal a unification problem and needs a rule for what happens when two of them meet a typed operand. It is a possible future decision, and it is not needed to answer `1 + n`.
- **Refuse the row and require a `let`.** `let one: U32 = 1` then `one + n` is a spelling the language accepts today, so the friction buys nothing but a second statement.

## What would reverse this

- **A rule that a literal's context is only a position that writes a type,** so that an operand is never a literal's context. Then `1 + n` is `E0101` with `Int` against `U32` and the cast on `n`, which is the first alternative above; it would be a new decision, not a correction of this one, because nothing in the text argues for it.
- **A literal that carries its own type until defaulted.** If integer literals became an inference variable with a default, a row would be typed by unification and the operand's neighbour would no longer be what fixes the literal. That supersedes this record rather than contradicting it.
- **A second implementation that reads it the other way and a specification change that prefers it.** [repositories.md](../repositories.md) §4 decides a parity disagreement by the specification, not by the older implementation.

## What this does not decide

- **A literal in a position that writes a type.** §7's first bullet and 0024's last bullet already settle an annotation, an argument, a return value, a condition, a contract clause, and a tuple member, and the default `Int` where the position writes none.
- **A shift's count.** [grammar.md](../grammar.md) §5 says a shift is by a `U32`, so a literal there is a `U32` and the row never reaches this rule.
- **Whether `-1` is one literal or a negation of one,** and which span `E0203` gives it. [grammar.md](../grammar.md) §5 has `-` as a unary operator and no negative literal token, and §7's first bullet speaks of "a literal outside its type's range", so both readings are representable and [#254](https://github.com/warp-lang/warp/issues/254) owns that question. This record uses positive literals in every example for that reason, and neither case below depends on the answer.
- **A string or float literal operand.** A float literal is an `F64` in every position (§7), so `1.0 + n` with `n: U32` is `E0101` `F64`/`U32` by 0024's rule and this rule adds nothing. A string literal in an operand position is decision 0020's type and `String` has no `+` (§7).

## What it binds

- **[types.md](../types.md) §7**: one bullet beside 0024's rule, stating that an untyped literal operand takes the other operand's type, that two literals leave `Int`, that a literal the type cannot hold is `E0203` at the literal and not also `E0101`, that a shift's count is a `U32`, and how it and 0024's rule answer different questions.
- **[examples/literal_operand](../../examples/literal_operand/)**: the accepted row, `1 + n` with `n: U32`, with the literal on each side.
- **[tests/0028-literal-operand-out-of-range](../../tests/0028-literal-operand-out-of-range/)**: the `E0203` row, `4294967296 + n` with `n: U32`, and the object it produces.
- **`warpboot` and `warpc`**: each types a literal operand as the other operand's type, reports `E0203` at the literal when it does not fit, and types two literal operands as `Int`. `warpboot` leaves an operand literal untyped today ([warpboot#140](https://github.com/warp-lang/warpboot/issues/140)); the corpus cases above land before it does, which [corpus.md](../corpus.md) §7 permits because `warpboot`'s CI reads the corpus at the commit `SPEC.lock` pins.
- **[#251](https://github.com/warp-lang/warp/issues/251)**: the cases for the integer half's other positions — an annotation, a call, a return, a tuple, a defaulted `let`, and a float in a `U32` position — are that issue's and not this record's; the operand position was left untyped precisely because this row was open, so it is this record's two cases and not that issue's.
