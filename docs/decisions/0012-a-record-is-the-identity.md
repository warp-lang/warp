# 0012. A record is the identity, not a cache of it

**Status:** proposed for review. Closes [#151](https://github.com/warp-lang/warp/issues/151), and reverses a machine-local reading of [identity.md](../identity.md) §3 that was decided in conversation and written into no document here, in favour of what [design.md](../design.md) Q2 has said since it was written: an item's record is "committed with the repository". What it costs is one condition, `WARP-E0508 record-disagrees-with-tree`, in [diagnostics.md](../diagnostics.md) §3. Moves no contract version: `ids/` is not an object a client exchanges, no code gains or loses meaning, and `E0508` raises a condition no toolchain can raise yet — milestone 5 is `planned` ([roadmap.md](../roadmap.md) §3.3), which [versions.md](../versions.md) §5 prices at no version, the reading [0010](0010-a-rename-and-a-deletion-are-edits-of-their-own.md) and [0011](0011-the-digest-covers-the-whole-node.md) used. Moves no language version either: `VERSION` reads `0.1.0`, the whole specification as it stands, implemented nowhere. Changes no corpus case: a case holds no records and none is added ([corpus.md](../corpus.md) §3).

## The question

An item's ID is derived from the identity it was born with ([identity.md](../identity.md) §2), and one small file per item remembers that derivation (§3). The question is what that file is: **a cache** of an ID that can always be re-derived from the tree, or **the identity itself**, committed beside the tree and authoritative over it.

The machine-local reading answered "a cache". Under it a checkout holds no records, so every item is unregistered, every ID is a fresh birth, and — because §2 derives only from what the text says now — a rename is indistinguishable from a deletion plus a birth in any tree the toolchain did not itself edit. That reading made milestone 5's exit criterion unverifiable: `warpboot merge-check` is computed from two trees and a merge base ([0004](0004-merges-are-verified-not-performed.md)), a CI checkout has no records, and a rename on one branch with an edit on another reached the check as "one side removed an item and added another", or as a removal and an addition. "The merge keeps one ID" could not be checked in the place a merge lands. §1's last table row stated the cost as a property of the language; [#151](https://github.com/warp-lang/warp/issues/151) recorded what it cost in practice.

## Decision

**A record is the identity.** It is committed at `ids/<id>.id` with the tree it describes, and it is read as authoritative: where a record and the tree disagree, the toolchain refuses rather than re-deriving.

- **Where it lives.** `ids/` in the package root, one file per item, beside the modules ([files.md](../files.md) §3). It is committed, and the commit that registers an item is the commit that adds its record.
- **What it carries.** What §3 already said: `kind`, `module`, `birth`, `ordinal`, `name`, and `retired`. The file name is the ID.
- **What a clone reproduces.** Every ID, from the files it checked out. A rename is one rewritten line in a change's diff, and a reviewer reads it as a rename. §4 is the only rule for turning a tree and a directory of records into a mapping from items to IDs.
- **What a disagreement is.** `WARP-E0508 record-disagrees-with-tree`, which carries the record's value and the tree's and chooses neither. It fires on exactly the shapes the alternative's price list below names.
- **What is not a disagreement.** An item no live record names is unregistered and gets a birth ID (§4's second rule). Without that rule nothing new could enter a tree by text, and every corpus case — a package of items with no records — would be unreadable.

## Why the record wins

- **A cache that cannot be rebuilt is not a cache.** The machine-local record could be rebuilt only by a toolchain that had kept its own working copy. A clone, a CI checkout, a `git worktree`, and a file taken from a colleague all hold the tree and no records, so the "cache" was a second source of truth that existed on one machine and nowhere else. It is the only artefact the project stores that a checkout could not read.
- **The alternative cannot state the guarantee it exists for.** Milestone 5's criterion is "the merge keeps one ID". Only a committed file survives the merge, and the merge check reads trees ([0004](0004-merges-are-verified-not-performed.md)), so the guarantee is checkable exactly when its evidence is in the same commit as the code it is about.
- **A refusal is a fact and a reconciliation is a guess.** Under §4's old third rule the toolchain *inferred* a deletion from a record that named no item, and set `retired` when it accepted one. An inference that decides whether an item is alive or retired is the expensive kind: every patch, diagnostic, and review anchor downstream names items by that answer. Records make the two readings distinguishable, and the toolchain's job a comparison rather than a decision it has no grounds for.
- **The file count is the price, and it is small and bounded.** One small file per item, listed once at read time; and it is what makes two agents renaming two items touch two files and never conflict (§3). The alternative's price is unbounded: an identity nobody can verify.

## The alternative that lost

**Machine-local records**, written by the toolchain in its working copy and never committed. Priced at what [#151](https://github.com/warp-lang/warp/issues/151) found:

- **No record in a checkout.** A clone, a CI checkout, a `git worktree`, and a single file taken from another branch all hold the tree and no records.
- **A rename indistinguishable from a deletion plus a birth.** A branch that renames `parse_header` and a branch that edits it reach `merge-check` as "one side removed an item and added another", which it refuses as `WARP-E0501 unknown-item`, or as a removal and an addition, which is the distinction [0010](0010-a-rename-and-a-deletion-are-edits-of-their-own.md) and the contract's §2 exist to make.
- **The exit criterion unverifiable.** "The merge keeps one ID" has no artefact in CI to read. It could be asserted in a toolchain's own working directory, which is not where a merge lands.
- **And a checkout's identity changes when the branch changes.** §1's last row said the toolchain "re-derives what the text says", so checking out someone else's branch renames every item that branch moved and returns its ID to a birth; every patch, diagnostic, and review anchor in flight then names an ID the tree no longer has.

## What would reverse this

- **A rename recoverable from the history.** If the change record's rename map (contract §8) were committed and a checkout could read the changes that produced it, a merge could be checked against renames the log records, and the records could go back to being a working-copy index. It loses today because a checkout at a commit does not carry the log of changes to it, and 0004's check reads two trees and a merge base.
- **A measured file-count cost.** A package of a few hundred items is a few hundred small files. If a package reached six figures, one index file would be worth pricing — and its cost is the merge property itself: two agents renaming two items would conflict in one file, which is what §3's one-file-per-item exists to avoid.
- **A workflow in which disagreements are routine.** If renaming by text were the ordinary way items move, refusing would make the toolchain unusable, and identity would have to be re-derived with a warning. Nothing measures this: the corpus holds no records and `warpboot` derives every ID from text.
- **A rule that the tree wins.** If the specification decided that the text is the truth and a record that disagrees is rewritten, §4's third rule would become a repair. It loses for the reason in "Why the record wins": the repair is irreversible — it spends the ID — and silent.

## What this settles besides the question

**A `new` of a retired name gets a fresh ID.** §4's first rule matched a record by `kind`, `module`, and `name` and did not ask whether it was retired, while a `delete` leaves `name` and `module` where the item was: a re-created item would have inherited the spent ID, which the contract's §2 forbids. §4 now reads live records only, and §2's ordinal rule — the smallest number no record claims, a retired record still claiming its own — is the one that can be written down. [#123](https://github.com/warp-lang/warp/issues/123) asked which of the two readings wins; it can close against this section.

## What this does not decide

- **An item moving to another module.** A move rewrites `module` in the record (§3), and §4 of the contract still has no edit that performs one; [#122](https://github.com/warp-lang/warp/issues/122) is filed for it.
- **Two branches registering the same new name.** Each derives the same ordinal from the same records and so the same ID, and the merge meets `WARP-E0505 name-in-use` on the text, not a record disagreement. §4's third rule covers the case where the merge keeps two records for one item instead; nothing says whether that is reachable through a text merge, and this record does not find out.
- **A corpus case for `E0508`.** A case is a directory of `.warp` files ([corpus.md](../corpus.md) §1) and holds no records, so the condition cannot be written as one. It lands with the behaviour that raises it, in `warpboot`'s own tests and its per-code page ([diagnostics.md](../diagnostics.md) §6).
- **The contract and language versions.** Both stay where they are; see the status line.

## What it binds

[design.md](../design.md) Q2's cost sentence; [identity.md](../identity.md) §1, §3, §4, and §8; [files.md](../files.md) §3; [diagnostics.md](../diagnostics.md) §2 and §3; [roadmap.md](../roadmap.md) §3.3's milestone-5 deliverable and its first two exit criteria; [toolchain-api.md](../toolchain-api.md) §2; [corpus.md](../corpus.md) §3. It binds `warpboot`: `check` and `merge-check` read the records, raise `E0508`, and write records a client commits. It binds no digest: a record is not hashed and the revision does not see it ([identity.md](../identity.md) §6 covers modules and item nodes).

## Consequences

- **`identity.md` §3** says the records are part of the package and committed. **§4** is renamed "Reading identity from the records", and its third rule is an error rather than an inference of a deletion. **§1**'s last row and the paragraph under it say a text rename is refused, and name the one text edit the toolchain cannot see: deleting a record.
- **`files.md` §3**'s layout gains `ids/`, says it is committed, and says a record is text that no checkout converts; §6's "directory layout is not defined" keeps `ids/` as the one exception.
- **`diagnostics.md` §3** gains `E0508`, and §2's `5xxx` row covers a package the toolchain would not read as well as a request it refused.
- **`roadmap.md` §3.3** milestone 5's deliverable and its first two exit criteria say what is checkable and from what: a clone reads its IDs from the records it copied, and a merge's ID is the record's rather than a re-derivation.
- **`toolchain-api.md` §2** stops saying the record's production never reaches a client. It reaches one in exactly one way, which is the refusal.
- **`design.md` Q2** and **`corpus.md` §3** say what the rule means where a tree has no records.
- **`warpboot`** needs its own issue and PR after this merges: read `ids/` as authoritative, raise `E0508` where a live record names no item of its own, write a record on registration and on a rename, and have `merge-check` read the records of the merged tree. Until it does, it derives from text, which is what this record says is wrong.
