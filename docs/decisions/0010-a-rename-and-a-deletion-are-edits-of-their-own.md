# 0010. A rename and a deletion are edits of their own

**Status:** proposed for review. Closes the gap filed as [#120](https://github.com/warp-lang/warp/issues/120). Extends [0007](0007-a-patch-carries-canonical-subtrees.md)'s refusal table with its seventh code without editing 0007 — a merged record is not edited to say something longer ([repositories.md](../repositories.md) §6), so the row is in [diagnostics.md](../diagnostics.md) §3 and named here. Moves no contract version: the patch vocabulary is a planned feature ([roadmap.md](../roadmap.md) milestone 5 is `planned`, and no implementation has ever decoded a patch), which [`versions.md`](../versions.md) §7's last row prices at neither version, and [0007](0007-a-patch-carries-canonical-subtrees.md) and [0008](0008-a-node-names-its-kind.md) left the number alone on the same reading — 0007 while adding six codes.

## Decision

An item's identity is the one property that survives its name ([identity.md](../identity.md) §1). §4's vocabulary could add an item, replace a part of one, and append an example, and could not change the name an item is called by or remove one at all. That left two failure modes. A **rename** could only be expressed as a `replace` that changes the `name` key inside a signature or an item, so a rename became a delete and a birth of the same code as far as the record, the change history, and a change summary could tell. A **deletion** had no expression at all: the nearest thing was `replace: "item"` with a different item, which leaves the old ID alive on code it was never given to — the reuse §2 forbids.

§4 gains two edits. Both are addressed by item ID like every other edit, both accept `expect`, and neither takes a `replace` part:

| Edit | Operand | Effect |
| --- | --- | --- |
| `rename` | the new name, as a JSON string | rewrites `name` in the item's record ([identity.md](../identity.md) §3); the item keeps its ID |
| `delete` | `null` | removes the item and sets `retired` in its record ([identity.md](../identity.md) §4); the ID is spent |

- **`rename`'s operand is a string, not a subtree**, because `name` is a string in every item node [grammar.md](../grammar.md) §7 defines — `fn`, `type`, `error`, `const`, `primitive`, `instruction`, and `skill` — so a name is spelled one way whether it stands in a subtree or in a rename, and there is no per-kind shape to get wrong. The keys stand in the order §7 gives the node that carries the name: the item and its `expect` stand where `public` stands, before it.
- **`delete` has no operand and writes `null`**, which is how [0008](0008-a-node-names-its-kind.md) writes a part the source does not have. A `true` flag would be a value with one legal setting, and every edit in §4 is an object whose operand key is present. Every other edit's operand is the thing it acts on; an absence has none, and `null` is the shape this specification already gives an absence.
- **The refusal is a `5xxx`, as every rejection is** (§4), and the condition is one none of 0007's six covers: `WARP-E0507 item-still-referenced`, fires when another item in the package resolves a reference to the item being deleted — from a body, a signature, an `example`, or an instruction's or a skill's `for`. The rejection carries the referring items in `related`, in §6's shape, so a client sees what has to change first.
- **The reference set is the state the patch produces, not the state it started from.** A patch that deletes a caller and its callee together is one change; refusing it because the caller still named the callee at the start would demand an intermediate revision that does not check, and §4's all-or-nothing rule already says a patch is one state or none.
- **A `rename` that takes a name already in use is `WARP-E0505 name-in-use`**, the code `new` gets. The condition is "the kind and name are already taken in that module by an item that is not retired", which does not depend on which edit asked for the name, and [diagnostics.md](../diagnostics.md) §4's first rule is that one condition is one code across every codepath. The row's wording widens to say so; its meaning does not.
- **§7's `change` gains `renamed` and `removed`.** `renamed` carries `was`, the name in `from`; `removed` carries only the item, kind, and name. Without them the summary could not describe either edit, and a reviewer would read a rename as a removal and an addition — the two entries this decision exists to keep apart.

## Why `replace` cannot express either

- **A rename expressed as `replace: "signature"`** works today in the narrow sense that it produces the right tree: the signature holds `name`, so the new bytes are the ones the client wanted. What it does not do is tell the toolchain **what happened**. The toolchain sees a name that changed and must decide whether the item was renamed or retired and re-created; the only thing that decides is which part the client happened to send. A client sending `replace: "item"` produces the same tree and the other answer, and a client that replaces a whole item and changes its name has, by the specification's own reading, re-created it (§2: re-creating code produces a new ID). So the ID's continuity depends on the client's memory of which verb it used, and the history records "signature changed" for a rename and for an interface change alike. [identity.md](../identity.md) §3 has a record whose `name` is rewritten "on every rename it performs", and §4 has a `retired` flag set when a deletion is accepted; with no `rename` and no `delete`, nothing performs one and nothing sets the other, so both are rules with no edit behind them.
- **A rename expressed as `replace: "item"`** is the same failure with more bytes sent: the whole item to change one string, and the same inference left to the toolchain.
- **A deletion has no expression at all.** `replace` and `append` and `new` add or rewrite. The one way to make an item stop existing is to overwrite it with a different one under the same ID, which is exactly the reuse §2 forbids, and which no reviewer can see as a retirement.

## Alternatives considered

- **`replace: "signature"` and `replace: "item"` with the new name, and nothing new.** Rejected, above: it makes the ID a property of the client's memory of its own edit rather than of the history, and it leaves the record's `name` rewrite and `retired` flag underivable from any edit.
- **A `replace` part named `none`, meaning absence.** Rejected: `replace`'s operand is `with`, a canonical node, and a part whose value is not a node gives one verb two operand types and two arities, which 0007's "an unknown key is refused" cannot then check. A client would also have to know that `replace: "none"` is a deletion and not a part some future kind has.
- **`{"delete": "<id>"}`, addressed by its own key with no `item`.** Rejected: every other edit is addressed by `item`, and a second addressing scheme means a client checks two shapes, a rejection can arrive with no `expect` to say it was computed against a stale item, and §3's "patches that touch the same item" cannot see a delete without a key lookup.
- **`{"item": id, "delete": true}`.** Rejected: a boolean whose only legal value is `true` is a second way to write nothing, and 0008 already fixes how this specification writes an absent value.
- **`rename` carrying a whole signature node.** Rejected: it sends an interface that is not changing, and it re-opens the inference — a signature whose name differs from the current one would again have to be read as a rename, so the edit would carry the ambiguity it exists to remove.
- **A single `retire` edit that also accepts a new name** — one verb, two meanings. Rejected: one condition is one code, and one edit is one thing done. A rename and a deletion are refused by different codes, rewritten differently in the record, and reported differently in the summary; a verb that does both would need a flag to say which, and the flag would be the two edits again.

## What would reverse this

- **If `replace: "item"` were redefined so that a changed `name` is an intention rather than a new item.** Then one edit would carry both meanings and `rename` would be redundant. Rejected as it stands because a canonical node is the tree and nothing else ([0008](0008-a-node-names-its-kind.md)), and a digest that depends on which verb produced a tree stops being a digest of the tree.
- **If identity were re-derived from the tree alone, with no record file**, a rename would be unobservable and `rename` would only be a summary hint. The edit survives that reading: what it writes is the record.
- **The refusal**: if a patch were allowed to leave a reference to a retired ID, `E0507` would go and the checker would report the reference instead. It fails as it stands because §2 never reuses an ID: an unresolved name is repairable by a later patch that declares the item, and a reference to a retired ID is not, so the repair has to be in the same patch or not at all.
- **The shape**: a rename whose operand grew — a name and a visibility, say — would need a subtree like `signature`, and the string would be the wrong shape.

## What this does not decide

- **Whether a rename changes the item's digest and the revision.** [identity.md](../identity.md) §6 and the roadmap's milestone-5 exit criterion say it changes neither; [grammar.md](../grammar.md) §7 puts `name` in the bytes §5 hashes, so it changes both. This record states neither: §4 says a `rename` produces the digest the item's tree has after it, which is true under either reading, and [#121](https://github.com/warp-lang/warp/issues/121) decides which.
- **What a `new` of a retired name derives** — a fresh ID, as §2 of the contract says, or the retired record's, as [identity.md](../identity.md) §4's first rule says. A `delete` leaves the record's `name` and `module` where the item last was and does not say what a later `new` gets; that is identity.md's rule and [#123](https://github.com/warp-lang/warp/issues/123) is filed for it.
- **An item moving to another module.** [identity.md](../identity.md) §1, §6 and §8, and §7's `moved`, all describe a move; §4 still has no edit that performs one, and `delete` plus `new` would retire the ID the move is supposed to preserve. [#122](https://github.com/warp-lang/warp/issues/122) is filed for it.
- **The contract version.** It stays `3.0.0`; see the status line.

## What it binds

`warpboot`'s `patch` — the decoder, the two record writes, and the two refusals — and any client that builds a patch. §4 and §7 of the contract, [diagnostics.md](../diagnostics.md) §3's catalog, and [files.md](../files.md) §2's sentence about a rename that is not a patch, which now says *file's*. It binds no digest: the bytes of every item are what they were, and only which edits can reach them changed.

## Consequences

- **`toolchain-api.md` §4** lists both edits with their request shapes, says what each does to the record, and gives both refusals.
- **`toolchain-api.md` §7** gains `renamed` and `removed` as `change` values, with `was`.
- **`diagnostics.md` §3** gains `E0507 item-still-referenced` and widens `E0505`'s firing condition to a rename; 0007's table is extended by that row and not edited.
- **`files.md` §2** loses the sentence's ambiguity: a file's rename is not a patch, and an item's is.
- **`identity.md` is unchanged.** §3's "on every rename it performs" and §4's "`retired` is set when the deletion is accepted as a patch" are what the two edits now do; nothing there contradicts §4, so nothing there was touched.
- **`warpboot`** gains the two decoder arms and the reference check, in a PR that names this record, after this one merges.
