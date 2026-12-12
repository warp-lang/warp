# 0013. A record keeps the facts an item was born with, beside where it is now

**Status:** proposed for review. Closes [#155](https://github.com/warp-lang/warp/issues/155). What it changes is a record's fields: the four the ID's preimage reads become explicit and immutable, and a move rewrites the item's location and nothing else. Moves no contract version: a record is a file in a package, described by [identity.md](../identity.md) §3 and [files.md](../files.md) §3, not an object in [toolchain-api.md](../toolchain-api.md) — which is the same line [0012](0012-a-record-is-the-identity.md) drew when it said `ids/` is not an object a client exchanges. No code is added and none gains or loses meaning: the code for refusing a record that is not in §3's form is [#158](https://github.com/warp-lang/warp/issues/158), which is open for exactly that question, and this record adds none. Moves no language version either: no `.warp` file becomes valid or invalid, and `VERSION` still reads `0.1.0`. Moves no digest: a record is not hashed, and the preimage reads the same values it always read — `<module>` there already meant the module at birth, and what changes is the record's field names, not the ID's — so no ID and no revision moves. Changes no corpus case: a case holds no records ([corpus.md](../corpus.md) §3).

## The hole

An ID is derived from the identity an item was born with — its kind, birth module, birth name, and birth ordinal ([identity.md](../identity.md) §2) — and §3 said the record held `kind`, `module`, `birth`, `ordinal`, `name`, and `retired`, with `module` the item's **current** module and "a move rewrites `module`". Those two statements cannot both hold:

1. `fn one` is registered in module `a`: `{"kind":"function","module":"a","birth":"one","ordinal":0,…}`, ID `X`.
2. The item moves to module `b`. §3 rewrites the record's `module`. Its `birth` is still `one`, its `ordinal` still `0`, its ID still `X`.
3. A new `fn one` is created in module `a`. No record has `module: "a"` with `birth: "one"` — step 2 rewrote it — so the smallest free ordinal is `0` and the derivation produces `X` again.

Two items, one ID, against a contract that says an ID is never reused ([toolchain-api.md](../toolchain-api.md) §2). The record could not say otherwise: it held no birth module, so nothing in a clone could tell that `X` was born in `a`. And the hole was reachable two ways — by a patch, once the edit vocabulary gains a move ([#122](https://github.com/warp-lang/warp/issues/122)), and by a hand move, which §1's last table row already treats as a refusal rather than a repair.

## Decision

**A record carries the facts an item was born with, immutably, beside the place it is now.**

```json
{"kind":"function","birth_module":"header","birth_name":"parse_header","ordinal":0,"module":"http","name":"read_header","retired":false}
```

- **The birth facts are `kind`, `birth_module`, `birth_name`, and `ordinal`**, in the order the preimage reads them ([identity.md](../identity.md) §2). They are written once, when the item is registered, and nothing rewrites one: not an edit, not a merge, not a repair, not a re-reading of the tree.
- **The current location is `module` and `name`.** A move rewrites `module` and nothing else; a rename rewrites `name` and nothing else. A deletion sets `retired`, and a revert restores it.
- **The ordinal search runs over birth facts.** The smallest ordinal free for a kind, birth module, and birth name is searched across every record — retired ones included — by the four values it was born with, not by where its item now stands. A moved item keeps claiming its ordinal, so step 3's new `fn one` in `a` derives ordinal `1` and a different ID.
- **The ID's preimage reads birth facts only**, and the record now carries every one of them, so a clone recomputes each ID from the records alone, and a record's file name is the ID its own four facts derive.
- **A record that does not carry `birth_module` and `birth_name` is refused, not read.** Reading it as a birth at its current location is precisely the bug this record removes. Which code refuses a file in `ids/` that is not in §3's form is [#158](https://github.com/warp-lang/warp/issues/158)'s question, and this record deliberately adds no code to the catalog: a second code for one condition would be worse than one.
- The keys stand in that order and every one of them is present, because registration is idempotent — two branches registering the same new item must write identical bytes ([identity.md](../identity.md) §3).

## Why this and not the other two

The issue named three repairs. This one wins because it is the only one that makes the record say what §2 already claimed:

- **The ID's preimage is untouched.** No item's ID changes, no revision moves, no corpus case is affected. A repair that changed the derivation would renumber every item in every future package.
- **The record becomes checkable against itself.** With the birth facts present, a reader derives the ID from the record alone; without them, the record's file name is an assertion nothing local can contradict.
- **§1's table is untouched.** A move keeps the ID, and no row of it has to change.

## The alternatives that lost

- **Keep only the current location, and derive ordinals from it.** This is the bug stated as a rule. It works only while no item has ever moved, and needs the ordinal search to read a field a move rewrites; the first move either releases an ordinal (two items, one ID) or must be forbidden, and forbidding it contradicts §1.
- **Count ordinals by kind, birth name, and ordinal, ignoring the module.** It closes the hole with no new field, and it costs a promise §2 makes: two items of one name in two modules would no longer differ by ordinal, so the second `fn one` in another module would derive an ordinal of its own only by accident. It also makes the preimage's birth module a value nothing reads, which is a field the spec would carry and not use.
- **Retire an item on move.** It contradicts §1's "the item moves to another module … same ID" row outright, and it spends an ID for an event that changed no code.
- **A separate file per item holding the birth facts**, so the record only ever holds the location. It doubles the file count — the price [0012](0012-a-record-is-the-identity.md) already paid once — to separate two halves that a move and a rename never write at the same time, and it splits one identity's facts across two files a merge could take one of.

## What would reverse this

- **A move that must be forbidden.** If the language ever decided an item cannot change module except by a deletion and a birth, a record's birth module would equal its current module forever, and the split would be dead weight. Nothing points that way: §1's table promises the opposite.
- **An ordinal rule that cannot collide by construction.** If an ID's ordinal came from something no two branches could choose twice — a per-item nonce, a registration commit — the ordinal search would not need the birth facts, and only the birth module would stay. That is a change to §2's preimage, and it is [#149](https://github.com/warp-lang/warp/issues/149)'s question, not this one's.
- **A measured cost to the extra field.** One short string per record. If a package's records ever became large enough for their bytes to matter, the field would be the first thing to price; nothing measures this, and a package of a few hundred items is a few hundred lines.

## What this does not decide

- **Which code refuses a record that is not in §3's form**, or whether an extra key is an error: [#158](https://github.com/warp-lang/warp/issues/158).
- **How `check` finds the package whose records it reads**: [#156](https://github.com/warp-lang/warp/issues/156).
- **What a patch returns when a package's records disagree with it**: [#157](https://github.com/warp-lang/warp/issues/157).
- **Two branches that birth one name and derive one ordinal**: [#149](https://github.com/warp-lang/warp/issues/149). This record makes the ordinal search read the right fields; it does not make two simultaneous births differ.
- **The edit that performs a move.** A move rewrites `module` in the record, and the contract's §4 still has no edit that asks for one ([#122](https://github.com/warp-lang/warp/issues/122)).
- **The span and parameters of an `E0508` diagnostic**: [#154](https://github.com/warp-lang/warp/issues/154), decided separately and landing separately.

## What it binds

[identity.md](../identity.md) §2 — the preimage's slots named as birth facts and the ordinal search stated over them; §3 — the record's seven keys, their order, and which of them a move or a rename writes; §4.2 — the unregistered item is born where it stands, and the ordinal is searched over birth facts. [files.md](../files.md) §3 — the record's shape, field by field, in the layout. [design.md](../design.md) Q2's sentence about what a record carries. [roadmap.md](../roadmap.md) §3.3's rename exit criterion. It binds `warpboot`: a record is written with the four birth facts, a move rewrites `module` only, the ordinal search reads birth facts, and a record without them is refused. It binds no digest, no corpus case, and no contract object.

## Consequences

- **`identity.md` §2** names the preimage's slots `birth module` and `birth name`, and says the ordinal search reads birth facts and counts a retired record's ordinal as claimed.
- **`identity.md` §3** shows a record whose location and birth place differ, states the key order, and says a move rewrites `module` and nothing else.
- **`identity.md` §4.2** states the unregistered case — an item no record names is born where it stands — and that the search never reads a record's current module.
- **`files.md` §3** lists the seven keys with what each holds and whether it is a birth fact, a location, or state.
- **`design.md` Q2** and **`roadmap.md` §3.3** stop describing the record as carrying only the current name and module.
- **`warpboot`** needs its own issue and PR after this merges, naming this one: write `birth_module` and `birth_name` at registration instead of `birth`, search the ordinal over birth facts, rewrite `module` alone on a move, refuse a record that lacks a birth fact, and update the `E0508` fixtures that spell a record. Until it does, it writes the old six-key record, which this decision calls malformed.
