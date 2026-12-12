# 0018. A dereference denotes the referent as a place

**Status:** proposed for review. Closes [#185](https://github.com/warp-lang/warp/issues/185). What it settles is what `*a` denotes, what its operand must be, and whether it borrows: `*a` on a `&T` or a `&mut T` is a place of type `T` — the referent itself, not a copy of it — which reading copies or moves by [model.md](../model.md) §2's table, which is assignable exactly when the reference is `&mut T`, and which takes no borrow of its own. Moves no contract version: no object [toolchain-api.md](../toolchain-api.md) describes changes shape, and §7's `deref` node already carries a `value` ([grammar.md](../grammar.md) §7), so it was one node before this record and is one after it. Moves no language version: `VERSION` reads `0.1.0`, the whole specification as it stands, implemented nowhere ([roadmap.md](../roadmap.md) §2), and no grammar form is added or removed — §5's unary row already parses `*a`. Moves no digest: no node's keys or values change. Adds no code: an operand that is not a reference is the mismatch [diagnostics.md](../diagnostics.md) §3 already calls `WARP-E0101 type-mismatch`, and a read a live borrow refuses is `WARP-E0206 use-while-borrowed`, the code [#170](https://github.com/warp-lang/warp/issues/170) landed for a place used while it is still lent. Changes no corpus case: the lines this record makes legal are repaired by [#178](https://github.com/warp-lang/warp/issues/178), not here.

## The question

[grammar.md](../grammar.md) §5's unary row parses `*a` on any expression, and §7 has a `deref` node with a `value`. No document said what it yields, whether it denotes a place, what operand it accepts, or whether taking it borrows. [#165](https://github.com/warp-lang/warp/issues/165)'s rule (decision [0015](0015-an-access-reads-through-a-reference.md)) covers `r.field`, `r[i]`, and `r.len` and says nothing about `*`: `types.md` §3's access rule ends at "which place the access borrows", and the model's rules R1–R7 say nothing about what a `*` does.

A search of `docs/` for the claim finds only the two grammar passages — the parse and the node — so a checker implementing the corpus had to choose the typing itself, and the choice would then have been what a client depended on.

Two accepted cases already use the form. `examples/arithmetic/arithmetic.warp:22-23` is `fn read(place: &Int) -> Int { *place }`, and `examples/forms/forms.warp:20` assigns through it. Neither can be typed without an answer, and [#178](https://github.com/warp-lang/warp/issues/178) plans to repair `examples/loops` into `*value < 0` and `*values[i] == wanted` — the form the corpus is being corrected into would have had no rule behind it, which is exactly the failure [#178](https://github.com/warp-lang/warp/issues/178) exists to remove.

## Decision

**`*a` on a `&T` or a `&mut T` is a place of type `T`: the referent itself, not a copy of it. Reading that place copies when `T` is copyable and moves when it is not; a move out of a live borrow is R2's refusal. On a `&mut T` the place is assignable, which is what the exclusive borrow buys; on a `&T` it is not. It takes no borrow of its own — it uses the one the reference already holds — so R7 and [decision 0017](0017-a-copyable-read-ends-its-borrow-at-the-read.md) are unchanged.**

[types.md](../types.md) §3 states the typing, beside the reference rules:

> **A dereference denotes the referent as a place.** `*r` on a `&T` or a `&mut T` is a place of type `T`: the referent itself, not a copy of it. Reading it copies when `T` is copyable and moves when it is not (§2 says which types copy), and a move out of a live borrow is [model.md](../model.md) §3's R2. `*r` on a `&mut T` is assignable; `*r` on a `&T` is not. It creates no borrow of its own — it uses the borrow `r` already holds — so R7 and [decision 0017](0017-a-copyable-read-ends-its-borrow-at-the-read.md) are unchanged. `*` on an operand that is not a reference is `WARP-E0101 type-mismatch` ([diagnostics.md](../diagnostics.md) §3).

[model.md](../model.md) §3 states the borrowing as a rule of its own:

> **R8.** `*r` on a `&T` or a `&mut T` is a place of the referent's type — the referent itself, not a copy of it — and it creates no borrow of its own: it uses the borrow `r` already holds, so R1–R3, R7, and [decision 0017](0017-a-copyable-read-ends-its-borrow-at-the-read.md) are unchanged. Reading it copies when the referent's type is copyable and moves when it is not (§2's table says which), and a move out of a live borrow is R2's refusal. `*r` on a `&mut T` is assignable (§6); `*r` on a `&T` is not. `*` on an operand that is not a reference is `WARP-E0101 type-mismatch`.

## Why

- **A place is what `*` is for.** Reading through a borrow is what `r.field` and `r[i]` already do (0015); writing through one has no other spelling. There is no compound assignment and no method syntax (`model.md` §6, `types.md` §11), so `*r = value` on a `&mut T` is the only way a caller assigns to what it borrowed exclusively. A rule that yielded a copy rather than the referent would make `&mut` good for nothing but passing on.
- **The copy/move split is §2's, not a list of types.** Saying "copies when copyable and moves when it is not" makes `*r` on an `Int` a copying read and `*r` on a `String` a move without naming either, and it keeps the rule true for a declared type the day it is declared. A list would be the table in §2 written a second time, and the two would drift.
- **A move out of a borrow is already refused.** R2 says a place under a live shared borrow is not moved, and R3 says the same for an exclusive one. The record does not add a refusal; it says which place a `*` names, so the refusal that already existed applies to `*r` on a non-copyable `T`, which is what [#196](https://github.com/warp-lang/warp/issues/196) then records as the reason a generic value cannot be copied out of a borrow.
- **Taking no borrow is what makes it usable.** A `*` that took its own borrow of the referent would conflict with the borrow the reference already holds the moment the reference is used again in the same statement — `*r = *r + 1` would be two borrows of one place. Reusing the reference's borrow means R1–R3 decide when it is live, and R7 and 0017 need no change: an access through `.`, `[`, or `.len` still takes the temporary borrow it took before.
- **It changes no accepted case and unblocks two.** `examples/arithmetic:22-23` returns `*place` as an `Int`; the form is now typed by this record rather than by a reader's intuition. `examples/loops` and `examples/forms` are repaired to this rule by [#178](https://github.com/warp-lang/warp/issues/178).

## The alternatives that lost

- **`*r` yields a copy of the referent, always.** It cannot for a non-copyable `T` — `String`, `Bytes`, `List`, `Map`, a declared type (§2) — and making it one would require a hidden clone on every read, which is a silent cost where §2 makes every cost visible. It also makes `*r = v` impossible, because a copy is not a place.
- **`*r` yields a fresh borrow, `&T`, so a read needs `**r`.** It is Rust's `&*` spelled implicitly, and it doubles every use: `fn read(place: &Int) -> Int { *place }` becomes a type error, and `*r = v` needs a second dereference the grammar cannot express as a place. It also invents a borrow nothing needs; the reference already holds one.
- **`*r` accepts any operand and is refused later.** Then there is no rule to implement: the grammar parses `*0`, and the checker would have to guess what comes next. `WARP-E0101` is the catalog's code for an operand whose type is not the one its position requires, so it is the answer without minting one.
- **Refuse `*` entirely and write every read with `.` and `[`.** 0015's alternative already lost on the same ground: the five cases it lists are written the way a caller writes them, and `*r = v` has no substitute at all.

## What would reverse this

- **A reference that does not stand for a place.** If `&T` ever denoted a copy of the referent rather than a place in it, `*r` would have nothing to name and this rule would go with it. Nothing proposes it: R2, R3, and R5 are all about a reference standing for a place it does not own.
- **Assignment through a borrow without a place.** A `.set`-shaped operation on `&mut T` would make `*r = v` unnecessary, and then `*` could be a copy operator without losing anything. Nothing proposes it, and `types.md` §11 rules out method syntax for the reason there is nowhere for a method to live.
- **A grammar that stops parsing `*a`.** Then the node goes and this record goes with it; the corpus would need every `*` rewritten, a deliberate edit rather than this one.

## What this does not decide

- **How a value is copied out of a borrow.** `*v` on a `&V` with an unbounded `V` is a move R2 refuses, and nothing spells the copy. That is [#196](https://github.com/warp-lang/warp/issues/196), and it is what keeps `examples/forms:20` from being a one-line repair.
- **Which code a refused read reports.** It is `WARP-E0206 use-while-borrowed`, whose condition [#170](https://github.com/warp-lang/warp/issues/170) wrote; this record adds no code and changes no row of [diagnostics.md](../diagnostics.md) §3.
- **What an interpolation accepts.** `examples/hello/hello.warp:5` interpolates a `&String`; [#186](https://github.com/warp-lang/warp/issues/186) states what a hole takes.
- **Evaluation order inside a statement.** R8 says what the place is, not when it is read relative to other subexpressions; no document states that, and no case depends on it.
- **A `let` that binds through `*`.** `let x = *r` copies or moves by R8 and §2, and binds a value, not a borrow. Whether a later record wants a `let` that rebinds the place is not this one.

## What it binds

[types.md](../types.md) §3 — what `*r` denotes, its type, its operand, and that it takes no borrow. [model.md](../model.md) §3 — R8, which says the same about borrowing and points at R1–R3, R7, and 0017 rather than restating them. It binds `warpboot` and `warpc`: each types `*r` as a place of the referent's type, reads it as a copy or a move by §2's table, allows assignment only through a `&mut T`, and refuses a move out of a live borrow with `WARP-E0206 use-while-borrowed`. It binds no digest, no revision, no contract version, and no corpus case.

## Consequences

- **`types.md` §3** gains the dereference rule, after the access rule it complements; §2's table and §7's operator rules are unchanged.
- **`model.md` §3** gains R8; R1–R7 are unchanged, and 0017's lifetime rule is applied rather than restated.
- **No grammar change.** §5 already parses `*a` and §7 already has the node, so the record adds no production and no field.
- **No corpus case changes here.** `examples/loops:6,18` and `examples/forms:19-20` are repaired by [#178](https://github.com/warp-lang/warp/issues/178), which rests on this record and on [#196](https://github.com/warp-lang/warp/issues/196); `examples/first` and `examples/arithmetic` need no edit.
