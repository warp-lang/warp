# 0017. A copyable read ends its borrow at the read

**Status:** proposed for review. Closes [#184](https://github.com/warp-lang/warp/issues/184). What it settles is when a temporary borrow ends: at the end of its statement for every temporary, or at the read whenever the value the read produces holds no reference. It decides the second, and it decides it for every temporary rather than for `.len` alone. Moves no contract version: no object gains, loses, or retypes a field, and the refusal this rule turns aside is R3's, whose code this record neither adds nor names. Moves no language version: `VERSION` reads `0.1.0`, the whole specification as it stands, implemented nowhere ([roadmap.md](../roadmap.md) §2), and no grammar form is added or removed. Moves no digest: whether a borrow ends at the read or at the statement's end is in no node, so no node's keys or values change. Changes no corpus case: `examples/first/first.warp:10` is already in `examples/` and already claimed `ok` by [corpus.md](../corpus.md) §2, it is not edited here, and [#178](https://github.com/warp-lang/warp/issues/178)'s repairs to `examples/` are untouched.

## The question

[model.md](../model.md) §3 R1 keeps a temporary borrow — "an argument, a method receiver, an index, a field access" — live until the end of its statement, and R7 ([decision 0015](0015-an-access-reads-through-a-reference.md)) makes an access through a reference a temporary that borrows the referent. R7's "unless the access is itself the place being assigned" settles the outer access of `values[values.len] = value`; it does not shorten the inner one. So with `values: &mut List<T>`, the index's `.len` takes a shared borrow of the referent that R1 keeps live to the end of the statement, the assignment takes an exclusive borrow of that same referent inside the same statement, and R3 refuses a program that `examples/first/first.warp:10` says is accepted.

The question is therefore one sentence about lifetimes, and its answer reaches past `.len`: `values[i + values.len] = value` has the same shape one access out, and a read that copies an element — `bytes[i]` on a `Bytes` is a `U32` — is the same question on another type. Both readings leave R7's outer access settled; they differ only in whether a borrow taken to produce a value that holds no reference is still live when the statement continues.

## Decision

**A borrow taken to produce a value that holds no reference ends when that value is produced.** R1's end-of-statement lifetime governs a temporary whose result is, or contains, a reference; a temporary whose result is copied is over at the read. The `U32` that `.len` produces is one such value, and so is a byte copied out of a `Bytes` or an index read out of a `String`; the `&T` that `list[i]` produces is not, and keeps its end-of-statement lifetime.

[model.md](../model.md) §3 R1 states it:

> **R1.** A borrow bound by `let` lives until the end of the enclosing block. A borrow that is a temporary — an argument, a method receiver, an index, a field access — lives until the end of the statement, except one taken to produce a value that holds no reference: that borrow ends when the value is produced, before the rest of the statement runs. So `values[values.len] = value` is accepted with `values: &mut List<T>`, because the `.len` produces a `U32`, which holds no reference, so its shared borrow is over before the assignment borrows `values` exclusively; `let x = &values[0]` followed by `push(values, v)` is still refused, because there `x` holds a reference. This is Rust's behavior before non-lexical lifetimes, with one departure: that rule keeps every temporary borrow to the end of its statement, and this one ends a copying read at the read. Every program rejected by it that Rust accepts is a program with a `let` that holds a borrow past its last use.

And R7's last sentence says where each access's borrow ends:

> It is a temporary, so R1 ends it — at the read when what the access yields holds no reference, and at the end of its statement otherwise — and what the access yields is [types.md](../types.md) §3's rule.

## Why

- **It accepts strictly more programs.** The borrow's lifetime only gets shorter, so no program this rule refuses was accepted before it, and R2 and R3 are the rules a shorter lifetime relieves. The direction a restriction may move is the one that accepts more ([model.md](../model.md) §3's cost paragraph says the same about non-lexical lifetimes).
- **The alternative makes an accepted example illegal and proves nothing more.** `examples/first/first.warp:10` is the append idiom, written the way a caller writes an append. Keeping the shared borrow live to the statement's end refuses it, and what the checker has gained by refusing it is a borrow that ends at the statement's end instead of at the read — a lifetime no program can observe, because the value produced is a `U32` copy. The only thing that changes is which programs exist.
- **It is the answer the corpus already assumed.** [corpus.md](../corpus.md) §2 says every file under `examples/` checks `ok`, and `first.warp:10` has claimed `ok` since [warp#82](https://github.com/warp-lang/warp/pull/82) added the `push` it belongs to. The rule that refuses it contradicts the corpus rather than describing it, which is the failure [#178](https://github.com/warp-lang/warp/issues/178) tracks.
- **It is one sentence, not a list of forms.** The rule is about a temporary's result, not about `.len` and not about indexing, so `values[i + values.len] = value` and every other copyable read in an exclusive-borrow position are decided by it without being named. A `.len`-shaped exception would leave the next copyable read to be argued about again.
- **A `let` still holds its borrow.** The one-line form is the whole test, exactly as [#184](https://github.com/warp-lang/warp/issues/184) puts it: `let n = values.len` then `values[n] = value` is accepted under either reading, so the two readings are told apart by `values[values.len] = value` alone.

## The alternatives that lost

- **Every temporary lives to the end of its statement (the reading as it stood).** `first.warp:10` is refused. The corpus case would have to be rewritten to bind the length first — `let n = values.len` on its own line — which makes the example stop showing the append a caller writes, and [#178](https://github.com/warp-lang/warp/issues/178)'s repair of `examples/` would gain an edit that says nothing about the language. The cost of the rewrite is a name and a line in every append in every Warp program forever, bought for a lifetime the checker cannot observe.
- **An exception only for `.len`.** It fixes `first.warp:10` and leaves `values[i + values.len] = value` and every other copyable read in an exclusive-borrow position to be decided later, by precedent from a rule about one field. That is the shape [diagnostics.md](../diagnostics.md) §4 refuses for codes — one condition, one code — and a scope cut by form rather than by what the value holds is the same mistake: the next copyable read is a second condition with no rule of its own.
- **End every temporary at its last use (non-lexical lifetimes).** It accepts this program and more, and it is a different decision: [model.md](../model.md) §12 postpones it as a cut with a cost, and this record does not take it. What it would also shorten is a temporary whose result is a reference, which R1's cost paragraph leaves in place.
- **Make the access exclusive and be done with it.** [Decision 0015](0015-an-access-reads-through-a-reference.md) already refused this: `values.len` beside `values[i] = value` would be two exclusive borrows of one place in one statement, and R3 would refuse the case on the access rule instead of on a lifetime.
- **Declare the corpus case wrong and let [#178](https://github.com/warp-lang/warp/issues/178) repair it.** That is the "the case is written differently" answer [#184](https://github.com/warp-lang/warp/issues/184) allows. It loses for the reason the first alternative loses, and it also asks a bug-fix issue to carry a language decision, against the ordering [repositories.md](../repositories.md) §4 sets: the specification changes first, and the case that demands it follows.

## What would reverse this

- **A copy that is not a copy.** If a value read out of a place could observe a write later in the same statement — a deferred read rather than the copy [model.md](../model.md) §2 defines — ending the borrow at the read would be unsound. Nothing proposes it: §2 says passing or assigning a copyable value copies it, and there is no interior mutability (§6).
- **A corpus that stops using the idiom.** If `first.warp:10` were written `let n = values.len` on its own line — a deliberate edit, not this record's — the rule would be a preference rather than a requirement, and [corpus.md](../corpus.md) §2 would no longer demand it.
- **A checker that cannot tell whether a temporary's result holds a reference.** Then the rule would have to be stated as a shorter list of forms rather than as a property of the value produced. Both compilers know [types.md](../types.md) §3's answer for every access, so this is not a gap today.

## What this does not decide

- **Non-lexical lifetimes.** A borrow bound by `let` still lives until the end of its block ([model.md](../model.md) §3 R1, §12). This record shortens temporaries only, and `let x = &values[0]` before a later `push(values, v)` is still refused for exactly that reason.
- **Which code a refused borrow reports.** The refusal is R2's or R3's, and no code in [diagnostics.md](../diagnostics.md) is added, renamed, or retyped here; the borrow-conflict codes belong to [#170](https://github.com/warp-lang/warp/issues/170) and [#172](https://github.com/warp-lang/warp/issues/172).
- **What an access yields.** [types.md](../types.md) §3 ([decision 0015](0015-an-access-reads-through-a-reference.md)) says that, and this record only says how long the borrow that yields it lives.
- **Evaluation order inside a statement.** The rule says the borrow is over before the rest of the statement runs; it does not order the statement's remaining subexpressions against each other, which no document states and no case depends on.
- **`examples/first`.** [#178](https://github.com/warp-lang/warp/issues/178) owns the corpus repairs and this record makes none. [#184](https://github.com/warp-lang/warp/issues/184)'s "how to tell it works" is satisfied by that file once a compiler implements R1 and R7: `examples/first` checks `ok` at that pin, and no edit to `examples/` is needed to get there.

## What it binds

[model.md](../model.md) §3 — R1's exception and R7's last sentence, which replace the end-of-statement lifetime those two sentences carried. It binds `warpboot` and `warpc`: each ends a temporary borrow when the value it produces holds no reference, and keeps every other temporary borrow to the end of its statement. It binds no digest, no revision, no contract version, and no corpus case. [Decision 0015](0015-an-access-reads-through-a-reference.md)'s sentence "It is a temporary, so R1 ends it at the end of its statement" is quoted there as the rule stood, and is superseded to that extent; 0015 is not edited, on [0008](0008-a-node-names-its-kind.md)'s precedent for 0006.

## Consequences

- **`model.md` §3 R1** gains the exception, with the one-line program that tells the two readings apart and the `let` that is still refused.
- **`model.md` §3 R7** ends its accesses at the read when they yield no reference, and points at R1 for the rest.
- **`model.md` §3's "What R1 costs"** says which programs must still be scoped: the ones whose read yields a reference. A read that copies is not one of them.
- **`types.md` §3 and `corpus.md` §2 are unchanged.** §3 defers the borrow's place and lifetime to R7, and R7 still owns it; §2's claim about `examples/` was already this rule's claim, and is now one the rules can meet.
- **No `examples/` file changes.** `first.warp:10` is accepted as written, and [#178](https://github.com/warp-lang/warp/issues/178) keeps its repairs.
