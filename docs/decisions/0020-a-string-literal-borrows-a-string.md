# 0020. A string literal is a borrow of a `String`

**Status:** proposed for review. Closes [#100](https://github.com/warp-lang/warp/issues/100). Settles the type `STRING` has in expression position, which no document stated: a literal whose text is in the source is a `&String`, a shared borrow of a `String` the program's data holds, and a literal with interpolation is a `String` built from its parts. It says what an owned `String` comes from — construction or concatenation, never a literal — and names the three corpus signatures that wrote `String` where a bare literal stood. Moves no contract version: no object [toolchain-api.md](../toolchain-api.md) describes gains, loses, or retypes a field, and the one row it touches, `E0209` in [diagnostics.md](../diagnostics.md) §3, names program data in a condition that already asked a returned reference for a lifetime. Moves no language version: `VERSION` reads `0.1.0`, the whole specification as it stands and implemented nowhere ([roadmap.md](../roadmap.md) §2), and no grammar form is added, removed, or retyped. Moves no digest: no node's keys or values change. Adds no code and retires none: the refusals are `WARP-E0101 type-mismatch` for a literal where an owned `String` is required and `WARP-E0209 returned-reference-not-derived` never fires on a reference into program data, both existing codes.

## The question

`types.md` §7 fixes the integer literal ("untyped until its context fixes it") and the float literal ("always `F64`") and said nothing about `STRING`. [grammar.md](../grammar.md) §5's `primary` makes `STRING` an expression and §3 makes `String` a primitive, so the form existed with no type.

There are two answers and no second string type to fall back on:

- **The literal is a `String`.** `types.md` §2 says `String` is owned and moves, so `let line = "hello, world\n"` binds a `String` and `&line` is the `&String` that `std::bytes_of(text: &String)` takes.
- **The literal is a `&String`.** `let line = "…"` binds a borrow, `&line` is a `&&String`, and the same call is `WARP-E0101 type-mismatch`.

Every function in the standard library's text surface takes `&String` or `&mut String`, so the answer decides how the first line of every Warp program is written. [#100](https://github.com/warp-lang/warp/issues/100) named the witness: [`warp-lang/hello-world`](https://github.com/warp-lang/hello-world) `main.warp` binds `let line = "hello, world\n"` and calls `std::bytes_of(&line)` — written for the first answer, one character from the second.

## Decision

**A string literal whose text is in the source has type `&String`.** It is a shared borrow of a `String` the program's data holds. That referent is owned by no scope and dropped by nothing, so it outlives every scope: R5's outlives clause can never be broken by it, no lifetime parameter names it, and none is written.

**A literal with interpolation has type `String`**, and it is a construction rather than a borrow: its text depends on values that exist only at run time, so those bytes are not in the program's data. R13's building is what produces them, and `types.md` §7 already calls building text with interpolation what the language does.

**A `String` value comes from construction or concatenation, never from a literal.** `std::string_from_bytes` and `std::slice_string` construct one, `std::push_string` grows one, and interpolation concatenates one.

What a program writes:

```warp
let line = "hello, world\n"                 // &String, borrowed from program data
let bytes = std::bytes_of(line)             // takes &String, so no second borrow
let text = "hello, {name}\n"                // String, built from its parts
let owned: String = "hello"                 // WARP-E0101: a literal is a borrow
```

## Why

- **There is no second string type.** [model.md](../model.md) §3: there is no slice type, so no `&str` beside `&String`. The literal's type must be one of the two forms the language has, and `&String` is the form that needs no copy.
- **Every string function takes a borrow.** `std`'s surface is [`std/std.warp`](../../std/std.warp), and every function over text in it takes `&String` or `&mut String` ([stdlib.md](../stdlib.md) §1). The literal is already the borrow a caller of one needs; the owned reading makes every caller write `&` for a borrow the literal already is.
- **A literal that allocated would be a runtime allocation for nothing.** `String` is owned and moves (§2); program data is owned by nothing. Reading a literal as a `String` therefore copies bytes the image already holds, at every use site, for a value no scope owns — and `String` has no `+`, so text is copied by construction ([types.md](../types.md) §7).
- **The corpus already writes literals where a `&String` is wanted.** `examples/header` calls `std::panic("accepted a header with the wrong magic number")` and `std::panic` takes `message: &String`; `examples/hello` interpolates a `&String` parameter into a `String`. Both are accepted as written and one of them is a literal in exactly the position this record types.

## The alternatives that lost

- **A literal is a `String` (owned, moves).** Every literal copies program data at every use, `let line = "x"` allocates for nothing, and the copy/move table would have to treat bytes in the image as a value some scope owns and drops. This is the answer `hello-world` was written for; its one call site changes ([hello-world#5](https://github.com/warp-lang/hello-world/issues/5)).
- **A literal is untyped until its context fixes it, as an integer literal is (§7).** One literal form would then have two types — `&String` with no expected type and `String` where one is — and the borrow-to-owned step is the implicit copy R9 forbids. The integer literal has a second type because its value has a second representation and no owner; a string literal's value has one representation and no owner, so there is nothing for a context to fix.
- **A `&'static String`, with the lifetime written.** It puts a lifetime in the type of every literal that no program can change and no checker needs. Program data is neither a parameter nor a scope, so no lifetime parameter can name it and §4 would still owe the return rule below; a spelling for it is a grammar form, and this record adds none.
- **Make `String` copyable.** §2's split is the model; making the one owning text type copyable without a collector is the aliasing case the model exists to refuse.

## What would reverse this

- **A second string type (a slice).** With `&str` beside `&String`, a literal would naturally be a slice and would borrow a slice rather than a whole `String`. [model.md](../model.md) §3 refuses the slice and calls itself the cut most likely to be revisited; this record does not reopen that.
- **A spelling for program data with an explicit lifetime**, if a compiler needed to tell a borrowed literal from an owned `String` at a site where both are in play. None does: they are already two types, and `WARP-E0101` names the difference.

## What this does not decide

- **What an interpolation accepts.** [#186](https://github.com/warp-lang/warp/issues/186) owns which expressions may stand in `{…}`; this record only says the interpolated literal's type is `String`.
- **A pattern's string literal.** [grammar.md](../grammar.md) §6 says a pattern's string literal has no interpolation and a pattern's type is the scrutinee's; nothing here changes that.
- **An infallible owned copy of a `&String`.** There is no spelling for one: the constructors that take existing text return `String | NotUtf8`, and `clone` takes a movable value ([decision 0019](0019-nothing-copies-a-value-out-of-a-borrow.md)). Filed as [#209](https://github.com/warp-lang/warp/issues/209); this record says what exists, not what the surface should grow.

## What it binds

- **[types.md](../types.md) §7** gains the two rules, beside the integer and float rules: the non-interpolated literal is a `&String` and the interpolated one is a built `String`; an owned `String` comes from construction or concatenation, and `let owned: String = "hello"` is `WARP-E0101`.
- **[model.md](../model.md) §3 R5** returns a reference derived from a parameter **or from program data**, and §4 says program data's lifetime is the program's: a reference to it outlives every scope, needs no lifetime parameter, and a function returns one without writing a lifetime.
- **[diagnostics.md](../diagnostics.md) §3's `E0209` row** gains "or program data" in its second clause. Before this record a literal had no type, so no program could be refused for returning one; the code's condition, template, parameters, and fix column do not change, and R5 is where the exception is written. If a reviewer reads the clause as the code's meaning changing, [versions.md](../versions.md) §7 prices that a contract `MAJOR`; that reading is not taken here.
- **The corpus.** `examples/remarks:9`, `examples/report:3`, `examples/report:11`, and `examples/shape:27` become `-> &String`: each returns a bare literal where `String` was written, and the change keeps what each teaches — a `match` or an `if` producing text. `examples/hello` and `examples/header` are unchanged, and every other `STRING` in the corpus is an `example`, `instruction`, or `skill` body or title, which is not an expression.
- **`warpboot` and `warpc`.** Each types a non-interpolated literal `&String` and allocates nothing for it; each accepts a function returning one without a lifetime parameter; each reports `WARP-E0101` for `let owned: String = "hello"`.

## Consequences

- **An owned `String` can no longer be built from a literal by writing one.** `IoError { path: "/tmp/x" }` is `WARP-E0101` because the field is a `String` and the literal is a `&String`; the program constructs the value through `std` or interpolation. That is the cost this record buys, and it is why [#209](https://github.com/warp-lang/warp/issues/209) exists.
- **`hello-world` loses one `&`.** `main.warp` and the README's quoted program change `std::bytes_of(&line)` to `std::bytes_of(line)`; the repository's own issue is [hello-world#5](https://github.com/warp-lang/hello-world/issues/5).
- **No expected diagnostic moves.** The four edited examples are in `examples/`, not `tests/`: no `expected.json` names their items, so no contract object and no digest in the corpus changes. `examples/`' files are unregistered packages ([corpus.md](../corpus.md) §3), so the edit moves no ID either.
