# 0015. An access reads through a reference, and `.len` is a `U32`

**Status:** proposed for review. Closes [#165](https://github.com/warp-lang/warp/issues/165). What it settles is what `r.field`, `r[i]`, and `r.len` yield when `r` is a `&T` or a `&mut T`, the type `.len` has on every type that has it, and the place such an access borrows. Moves no contract version: no object gains, loses, or retypes a field, and §7's `field` and `index` nodes already take a `base` expression, so `r.len` was one `field` node before this record and is one after it. Moves no language version either: `VERSION` reads `0.1.0`, the whole specification as it stands, implemented nowhere ([roadmap.md](../roadmap.md) §2), which [0008](0008-a-node-names-its-kind.md) left alone while it changed the digest of 22 corpus items and [0011](0011-the-digest-covers-the-whole-node.md) while it changed what a digest covers; no grammar form is added or removed. Moves no digest: no node's keys or values change. Adds no code: this record is the accepted side of the question, and the refusals an access can meet belong to [#170](https://github.com/warp-lang/warp/issues/170) and [#172](https://github.com/warp-lang/warp/issues/172). Changes no corpus case: the five below are already in `examples/` and already accepted by [corpus.md](../corpus.md) §2, and none is edited.

## The question

[grammar.md](../grammar.md) §5's postfix row parses `a[i]` and `a.name` on any expression, and [types.md](../types.md) §2 lists `.len` as a field on four types. Three things were missing, and the third is why the other two could not be left alone:

- **`.len`'s type was never stated**, not even on a bare `String`.
- **Nothing said whether `.` or `[` reach through a reference.** [types.md](../types.md) §3–§6 say what a reference is and that `l[i]` reads as a `&T` on a bare `List<T>`; [model.md](../model.md) §3 says what may be borrowed, and not what an access yields.
- **Five accepted cases depend on the answer.** [corpus.md](../corpus.md) §2 says every file under `examples/` checks `ok`, and these five cannot on the rules as they stood:
  - `shape/shape.warp:23` — `(to.x - from.x) * (to.y - from.y)`, where `to` and `from` bind `&Point` ([grammar.md](../grammar.md) §6: a pattern over a reference matches the referent and binds references).
  - `report/report.warp:21` — `name.len > 0`, with `name: &String`.
  - `first/first.warp:4` and `:10` — `requires values.len > 0`, and `values[values.len] = value`, with `values: &'a List<T>` and then `&mut List<T>`.
  - `loops/loops.warp:16-18` — `let mut found = values.len` and `while i < values.len`, with `values: &List<Int>`; `found` is then assigned `i`, declared `U32`, so `.len` is a `U32` there or the file is a type error.
  - `forms/forms.warp:19` — `for value in cache.entries`, with `cache: &'a Cache<K, V>`.

A reading that refuses them does not describe the specification this repository already asserts; it asks the corpus to be rewritten around a silence.

## Decision

**An access through a reference is an access on the referent, and `.len` is a `U32` everywhere it exists.**

[types.md](../types.md) §2 states the type of `.len` once, for every type that has it:

> `.len` is a built-in field on `String`, `Bytes`, `List<T>`, and `Map<K, V>`, and it is a `U32` on every type that has it: the number of bytes for `String` and `Bytes` and the number of elements otherwise. It is a field, not a call, because there is no method syntax (§12), and it is a `U32` on a reference to one of those types as well (§3).

[types.md](../types.md) §3 states what an access yields:

> **An access through a reference reads the referent.** `r.field` (a field name or a tuple index), `r[i]`, and `r.len` on a `&T` or a `&mut T` are one access through `r`: each is legal exactly when the same access on the referent is, and each yields what it yields there. `r.field` has the field's type or the tuple member's; `r[i]` is a `&E` for a `List<E>` or a `Map<K, E>` and a `U32` for a `String` or `Bytes`, exactly as §6 gives them on a bare value; and `r.len` is a `U32` (§2). Which place the access borrows, and how long that borrow lives, is [model.md](../model.md) §3's R7.

[model.md](../model.md) §3 states the borrow:

> **R7.** An access through a reference — `r.field` (a field name or a tuple index), `r[i]`, `r.len` — borrows the place it denotes, which is in the referent and not in the binding that holds `r`. The borrow is shared when `r` is a `&T`, and shared when `r` is a `&mut T` too unless the access is itself the place being assigned, which borrows exclusively. It is a temporary, so R1 ends it at the end of its statement, and what the access yields is [types.md](../types.md) §3's rule.

## Why

- **The corpus is the acceptance test.** Five files claim `ok` ([corpus.md](../corpus.md) §2) and were written on accesses the rules said nothing about. Landing a rule that refuses them would make the specification contradict its own corpus, which is the failure [#178](https://github.com/warp-lang/warp/issues/178) tracks.
- **The alternative writes every access twice.** `(*to).x`, `(*values)[0]`, `(*name).len`: each rewrite inserts a `deref` node in front of an access §5's postfix row already parses, so the corpus carries five more nodes to say what one rule says once, and each case stops showing the shape a caller writes when it holds a `&T`. It would also lean on `*`, whose typing no document states ([#185](https://github.com/warp-lang/warp/issues/185)) — a second silence spent to fix the first.
- **It only accepts more.** Reaching through takes no program away. It also states something the documents already imply: R4 says a place is borrowed from the place, and R1 already names a field access and an index among the temporaries it ends at a statement's end. A later record may refuse it in a place this record does not cover, and every program that compiles today would still compile.
- **`.len` is stated where its types are.** §2 is the section that lists what `.len` exists on, so it is the section that says what it is, and §3 refers to it rather than restating it. `loops.warp:16-19` is the witness that inference is not enough: `found` takes `values.len` and is then assigned `i: U32`.
- **The borrow belongs in `model.md`, not `types.md`.** §3 of [model.md](../model.md) owns what may be borrowed and for how long, so R7 carries the "which place" sentence and types.md §3 links to it. R1's temporary rule and R4's place rule already held; what neither said is which place an access through a reference names.

## The alternatives that lost

- **No reaching through: every access through a reference is written `*r`.** The five cases are rewritten, and #178's repair of `examples/` gains five edits that say nothing about the language; the form they are rewritten into (`*r`) has no typing of its own ([#185](https://github.com/warp-lang/warp/issues/185)).
- **`r.field` yields a reference to the field rather than the field's type.** Then `to.x - from.x` is a subtraction on `&Int`, which §7 refuses, and every read through a `&T` needs an explicit `*` — the same five rewrites in a different spelling.
- **An exclusive borrow for every access on a `&mut T` base.** `values.len` beside `values[i] = value` would then be two exclusive borrows of one place in one statement, and R3 would refuse `first.warp:10` on the access rule itself rather than on the narrower lifetime question [#184](https://github.com/warp-lang/warp/issues/184) records.
- **`.len` as `Int`.** It is the habit from other languages, and it is what `let mut found = values.len` would infer; `found = i` with `i: U32` is then `WARP-E0101`, and two of the five cases fail for a reason that has nothing to do with references.
- **A field lookup on the reference's own type** — `&T` has no fields, so `r.field` resolves nothing. It is the "no reaching through" row with a diagnostic instead of a rewrite, and it refuses the corpus just the same.

## What would reverse this

- **A reference that is not a place.** If a reference ever denoted a copy of the referent rather than a place in it, `r.field` would have no place to name and this rule would go with it. Nothing proposes it: R5 and R7 are both about a reference standing for a place it does not own.
- **A corpus that stops depending on it.** If the five cases were replaced with ones that write `*r` — a deliberate edit, not this record's — reaching through would be a preference rather than a requirement.
- **A `.len` that is not a count.** If `.len` ever yielded a cursor or an index type of its own, §2 would say that instead; nothing proposes it, and indexing a `Bytes` already yields a `U32` per byte.

## What this does not decide

- **What is refused, and with what code.** A field the referent's type does not have and an index on a type that has none belong to [#172](https://github.com/warp-lang/warp/issues/172) and [#170](https://github.com/warp-lang/warp/issues/170); no case is added and no code is touched here. A read of a non-copyable field through a reference moves out of a borrowed place, which [model.md](../model.md) §2–§3 already refuse and which #170's codes address.
- **A temporary borrow that outlives its read within one statement.** `examples/first/first.warp:10` needs the shared borrow its index's `.len` takes to end before the assignment's exclusive borrow begins, and R1 keeps it until the end of the statement; [#184](https://github.com/warp-lang/warp/issues/184) asks which answer holds. This record's rule does not change it.
- **What `*r` yields.** [grammar.md](../grammar.md) §5 parses it, and `examples/arithmetic` and `examples/forms` use it; [#185](https://github.com/warp-lang/warp/issues/185) states it.
- **What a string interpolation accepts.** `examples/hello/hello.warp:5` interpolates a `&String`; [#186](https://github.com/warp-lang/warp/issues/186) states what a hole takes.

## What it binds

[types.md](../types.md) §2 — `.len`'s type, stated once. [types.md](../types.md) §3 — what `r.field`, `r[i]`, and `r.len` yield and when they are legal. [model.md](../model.md) §3 — R7. It binds `warpboot` and `warpc`: each types a postfix access by its base's referent where the base is a reference, takes `.len` as a `U32` everywhere it exists, and borrows the referent shared — exclusively only when the access is the place being assigned — for the length of the statement. It binds no digest, no revision, no contract version, and no corpus case.

## Consequences

- **`types.md` §2** names `.len`'s type once, on every type that has it, and says a reference to one of those types does not change it.
- **`types.md` §3** gains the access rule; §6's rules for a bare index and §9's type rendering are unchanged.
- **`model.md` §3** gains R7; R1's lifetime and R4's place rule are unchanged, and R7 says so rather than editing them.
- **No `examples/` file changes.** The five cases were written to this rule; #178 corrects the four files that are wrong for other reasons.
