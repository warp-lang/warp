# 0019. Nothing copies a value out of a borrow

**Status:** proposed for review. Closes [#196](https://github.com/warp-lang/warp/issues/196). What it settles is whether a value behind a live borrow can be produced as an owned copy: it decides that there is no such spelling, that `*v` on a `&V` with an unbounded `V` is a move R2 refuses, that `clone` is not a way around it because it takes a movable value, and that the corpus line which needed the spelling is what is wrong. Moves no contract version: no object [toolchain-api.md](../toolchain-api.md) describes changes shape. Moves no language version: `VERSION` reads `0.1.0`, the whole specification as it stands, implemented nowhere ([roadmap.md](../roadmap.md) §2), and no grammar form is added, removed, or retyped. Moves no digest: no node's keys or values change. Adds no code and retires none: the refusal is `WARP-E0206 use-while-borrowed` ([diagnostics.md](../diagnostics.md) §3), the code [#170](https://github.com/warp-lang/warp/issues/170) landed for a place used while it is still lent. Changes no corpus case here: [#178](https://github.com/warp-lang/warp/issues/178) rewrites `examples/forms` to what the rules allow.

## The question

`examples/forms/forms.warp:20` is the witness. `collect<'a, K, V>(cache: &'a Cache<K, V>, into: &'a mut List<V>)` iterates `cache.entries` and appends what the `for` binds. [grammar.md](../grammar.md) §5 makes iteration over a `Map<K, V>` yield `(&K, &V)`, so the body has a `&V` and a `List<V>` to put a `V` into. [Decision 0018](0018-a-dereference-denotes-the-referent.md) makes `*v` a place of type `V`; reading it copies when `V` is copyable and moves when it is not, and a move out of a live borrow is R2's refusal.

`V` is a type parameter with no bounds: [types.md](../types.md) §5 says a generic body may use its parameters only through the operations every type has — moving, borrowing, storing, matching, and `.len` where the parameter is a container — and copying is not one of them. So the checker knows nothing about an instantiation's copyability, `*v` is treated as a move, and R2 refuses it.

[#185](https://github.com/warp-lang/warp/issues/185) asked whether anything supplies the copy. `clone` is the language's one copying operation, and it cannot: [model.md](../model.md) §2 says it deep-copies *a movable value*. `clone(*v)` therefore performs the same move out of the same borrowed place, and `clone(v)` clones the reference, which the caller already had. No other document names a spelling for a value read out of a reference; a search of `docs/` finds only `clone` and the dereference rule 0018 lands.

## Decision

**There is no spelling. A value behind a live borrow cannot be copied out while the borrow is live, and the corpus line that needed it is what is wrong.**

- **`*v` on a `&V` with an unbounded `V` is a move, and R2 refuses it.** The dereference names the place (0018); without a bound nothing establishes that the instantiation is copyable, so the read moves, and R2 keeps a move out of a live borrow refused. That is a consequence of the rules as they stand, not a gap to fill.
- **`clone` takes a movable value, not a reference.** Passing `*v` moves the place the borrow protects, so `clone(*v)` is the same refused move; passing `v` passes the reference, so `clone(v)` yields a reference and not a `V`.
- **A builtin that copies through a reference is not the answer.** It would be a second spelling of copying, with no consumer but one corpus line, and it would disappear the day a bounds system let `V` be declared copyable. The answer is the bounds system, and it is not this record.
- **`examples/forms:20` is repaired as a corpus bug.** A `collect` that reads every `V` out of a shared borrow cannot be written for an unbounded `V`; [#178](https://github.com/warp-lang/warp/issues/178) rewrites it so the value it appends is copyable, where `*value` is a copy by 0018 and `into[into.len] = …` is the append idiom [decision 0017](0017-a-copyable-read-ends-its-borrow-at-the-read.md) accepts.

[model.md](../model.md) §2 states what `clone` does not do:

> `clone(x)` takes a movable value, not a reference: it cannot copy a value out of a live borrow, because passing `*v` moves out of the place the borrow protects and passing `v` clones the reference ([decision 0019](0019-nothing-copies-a-value-out-of-a-borrow.md)).

## Why

- **Copying is not an operation every type has.** [types.md](../types.md) §5's list is the whole of what a generic body may assume, and it is short deliberately: without bounds, a body that needs a copy is a body that needs a bound. Reading one out of a borrow is the sharpest case, because the read is a move exactly when the type is not copyable.
- **`clone`'s definition is why it fails, not its availability.** A clone is defined for a movable value (§2), and a value in a borrowed place is not one while the borrow is live. Making `clone` special for this case would exempt it from the rule every other call follows (R2) and would make the `insert .clone()` fix that `WARP-E0201` suggests a different operation from the one it names.
- **A second builtin is a second spelling, and the language has one.** R9's shape — no implicit conversions, one spelling per thing — is why [`types.md`](../types.md) §11 refuses aliases, and a `copy_of(value: &T)` would be the same mistake: a copy that is not `clone`, kept alive for one corpus line and dead once a bound exists.
- **The corpus is the acceptance test, so a case that needs a language feature it does not have is the bug.** [corpus.md](../corpus.md) §2 says every file in `examples/` checks `ok`; a file that needs an unstated builtin to check is a case claiming a language nobody wrote. Repairing the case says the true thing — this collect is over a copyable value — and leaves the language smaller.
- **The repair keeps the example's own sentence.** `collect` adds every value of a cache to a list through an exclusive borrow: with a copyable element type that is still exactly what it does, and `type Cache<K, V>`, the generic `apply`, the error, and the primitive forms around it are unchanged.

## The alternatives that lost

- **A `copy_of(value: &T) -> T` builtin.** One more builtin, for one corpus line; it is a second spelling of the copy `clone` already owns, and a future bounds system would delete its only caller. Nothing else in the language or the corpus asks for it.
- **`clone` takes a place and copies rather than moves.** It changes what `clone` is for every call, and its two existing fixes ([diagnostics.md](../diagnostics.md) §3, `E0201` and `E0202`) would then name an operation that reads through a borrow as if it were the value. It would also make R2's refusal disappear at `*v`, which is the check the language currently has.
- **A copy generated by the compiler at a use.** It is the same change, made invisible. §2's premise is that every copy and every move is written where it happens; a hidden copy is the one thing the model spends a section removing.
- **Bounds now, `fn collect<K, V: Copy>`.** It is the answer the language will want, and it is its own decision: bounds are absent by [types.md](../types.md) §5's design, not by omission, and adding them to repair one example is a language change where the corpus has a one-line repair.
- **Rewrite `collect` to hold `&V` — `into: &'a mut List<&'a V>`.** It avoids the copy, and it rests on the lifetime of what iteration yields outliving the loop, which no document states (0015 gives the yield's type, not its lifetime). That is a second silence spent to avoid one bad line, and it changes what the example collects.

## What would reverse this

- **A bounds system, or a structural `Copy` a parameter can require.** Then `fn collect<K, V: Copy>` is writable, `*v` copies, and the example's generic collect becomes legal. That is what changes this answer; a builtin does not.
- **A `Map` operation that yields owned values.** A `remove`-shaped iteration would let a caller move each value out instead of reading it through the borrow, and a generic collect could be written without a copy. Nothing proposes it, and `Map`'s operations are [#167](https://github.com/warp-lang/warp/issues/167)'s.
- **A borrow that is not live at the read.** Non-lexical lifetimes would not help: the borrow here is the one the `for` holds for the loop, and the read is inside it.

## What this does not decide

- **What `*r` is.** [Decision 0018](0018-a-dereference-denotes-the-referent.md) says it is a place of the referent's type, and this record only says what reading one that holds no copyable type does.
- **Which spelling the repair takes.** [#178](https://github.com/warp-lang/warp/issues/178) owns the corpus edit; this record says only that the form it repairs cannot be generic without a bound.
- **A `Map` whose key is a type parameter.** [#168](https://github.com/warp-lang/warp/issues/168) asks whether `Cache<K, V>` is hashable at all.
- **Which code refuses the read.** It is `WARP-E0206 use-while-borrowed` ([diagnostics.md](../diagnostics.md) §3); none is added here.
- **`clone` of a reference.** This record says `clone(v)` yields the reference, which is what the ruling states; whether a reference is itself a copyable value is not retyped here.

## What it binds

[model.md](../model.md) §2 — `clone` takes a movable value, and a value out of a live borrow is not one. It binds `warpboot` and `warpc`: each treats `*v` on a non-copyable referent as a move and refuses it with `WARP-E0206 use-while-borrowed` while the borrow is live, and each types `clone(*v)` as that same move rather than as a copy. It binds no digest, no revision, no contract version, and no corpus case.

## Consequences

- **`model.md` §2** gains the sentence above, beside the definition of `clone`.
- **No rule changes.** 0018, R2, R3, and 0017 are applied as they stand; nothing is added to `types.md` or to the model's borrow rules.
- **No grammar or code change.** No builtin is added, and no code is minted.
- **`examples/forms:19-20`** is rewritten by [#178](https://github.com/warp-lang/warp/issues/178) so the collected value is copyable; the rest of the file is unchanged.
