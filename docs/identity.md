# Item identity, digests, and revisions

**Status:** draft for review. Settles [design](design.md) Q2 and Q3. Depends on the canonical tree ([grammar.md](grammar.md) §7) and on the contract's rules for IDs ([toolchain-api.md](toolchain-api.md) §2).

§2 of the contract requires an item's ID to survive a rename, a move, and any change to its body, to be never reused, to be retired on deletion and restored on revert — and Q2 asked where that identity lives. The recommendation there was "derived IDs with a rename map in the change metadata", and this document makes that work by saying where the map lives, what makes it reproducible, and what hashes what. Without it, a fresh clone has to derive IDs from current names, so one rename on one branch invalidates every patch, diagnostic, and review anchor in flight on another.

## 1. What identity has to survive

| Event | Required outcome |
| --- | --- |
| A body, signature, effect, or contract changes | same ID |
| The item is renamed | same ID |
| The item moves to another module, or the file moves | same ID |
| The item is deleted | ID retired, never reappears |
| The item's code is re-created after deletion | **new** ID |
| The tree is edited as text outside the toolchain, e.g. `git checkout` of someone else's file | the toolchain re-derives what the text says |

The last row is the cost of storing text ([design](design.md) Q1) and it is stated rather than hidden: identity is maintained by the toolchain, so a rename made by editing text looks like a deletion and a birth. That is Q1a's problem arriving by a different road, and it does not get its own answer here.

## 2. The ID

```
w1:kb4m2nq7v3x0t8z5r1y6p9cwsd
```

- The prefix is `w1:` and the body is the first 130 bits of `sha256` of the preimage below, written in lowercase RFC 4648 base32 (`abcdefghijklmnopqrstuvwxyz234567`, without padding), which is exactly 26 characters.
- The preimage is the UTF-8 bytes of:

  ```
  warp-item-1 \n <kind> \n <module> \n <birth name> \n <birth ordinal>
  ```

  where `kind` is `function`, `type`, `error`, `constant`, `instruction`, or `skill` — the item kinds of the contract's §1, because an `example` is a part of the item above it and has no ID of its own; `module` is the item's module path at birth; `birth name` is its name at birth; and `birth ordinal` is the smallest non-negative integer for which no record already exists for that kind, module, and name.
- The ID therefore depends only on the identity an item was born with, never on its current name, module, or content. A body edit cannot change it, and neither can a rename.
- Two items cannot collide without a SHA-256 collision; two items of the same kind and name in the same module differ by ordinal, which is how re-creating deleted code produces a new ID (contract §2).

## 3. The record

Every item has one record file: `ids/<26-character id>.id` in the package root, canonical JSON, one line:

```json
{"kind":"function","module":"header","birth":"parse_header","ordinal":0,"name":"parse_header","retired":false}
```

- `module` and `name` are the item's **current** location; `birth` and `ordinal` are immutable. A rename rewrites `name`; a move rewrites `module`.
- **One file per item is what makes this mergeable.** Two agents renaming two different items touch two different files and never conflict. A rename in one branch and an edit in another touch no common file. Only two renames of the same item conflict, and that conflict is correct. The cost is file count — one small file per item, in warpc's case a few hundred — which is a directory listing at read time.
- A record is written by the toolchain when the item is registered (§4) and on every rename or move it performs.
- Registering is idempotent: the record's content is a function of the tree and the name the item is born with, so two machines registering the same item write identical bytes and a merge keeps one copy.

## 4. Deriving identity on read

For each item in the tree, in file order:

1. If a record exists whose `kind`, `module`, and `name` equal the item's, the item has that ID.
2. Otherwise the item is **unregistered**: its ID is derived as a birth (§2), using the smallest ordinal no record claims for that kind, module, and name.
3. A record matching no item in the tree has been deleted: its `retired` is set when the deletion is accepted as a patch, and the record stays forever.

Reading never writes. Registration happens when a patch that includes the item is accepted, and a check on a hand-edited tree reports unregistered items with their derived IDs so an agent can use them in a patch.

## 5. Item digest

An item's digest is `sha256:` followed by the SHA-256 of its canonical bytes as [grammar.md](grammar.md) §7 defines them — the item's own node, whole, without its doc text's neighbours and without anything the toolchain added. **No key of the node is left out**, and `name` is a key of every item node, so a rename changes the digest even though it cannot change the ID (§2); [decision 0011](decisions/0011-the-digest-covers-the-whole-node.md) is why nothing is excluded. Two implementations that print the same text and derive the same tree produce the same digest from it; that is the property the parity rule is built on.

## 6. Revision

A revision is the digest of the whole state a client has seen (contract §1):

```
warp-revision-1 \n <package name> \n <module block for each module, sorted by module path>

module block = <module path> \n
             | <module path> \n <id> " " <item digest> \n   (once per item, sorted by id)
```

- Modules are sorted by path, byte order. Within a module, items are sorted by ID, byte order, not by source order: a move inside a file must not change the revision.
- A module with no items contributes its own line, so adding an empty file is a visible change.
- The revision therefore changes when an item's content changes, when an item is renamed, when an item is added, removed, or moved, and when the set of modules changes. A **rename** moves the revision because `name` is a key of the node the item digest covers (§5): the ID survives a rename (§2) and the digest does not, and those are two promises rather than one ([decision 0011](decisions/0011-the-digest-covers-the-whole-node.md)). Reordering two items inside one file still leaves the revision alone, because items are sorted by ID and not by source order. **A revision is not a commit**: it identifies a state of the tree, and the contract's `committed` field is what says whether that state reached the repository.

## 7. Interface digest, and the unit of checking (settles Q3)

**The incremental unit is the item.** Module granularity was the cheaper option and Q3 left it open; item granularity is what G6 promises, and the cost it warned about — interfaces must be exact — is paid here:

- An item's **interface** is its signature: parameter and return types, its effect set, its contract clauses, its type parameters, and its visibility.
- An interface digest is the SHA-256 of the canonical bytes of that signature **after substituting, for every declared type named in it, that type's representation digest** — the digest of its fields and variants, recursively. The substitution is what makes the cache sound: adding a field to `Header` changes what a caller of `parse_header` must know even though `parse_header`'s own text is untouched.
- A type's **representation digest** covers its fields and variants but not its name, so renaming a type does not invalidate its users' checks while changing a field does. It is a second digest with a second job: the name is excluded here on purpose, so a rename costs the type its own check entry and no user's, while the item digest of §5 covers the name and the revision moves ([decision 0011](decisions/0011-the-digest-covers-the-whole-node.md)).
- Bodies are not in an interface, and neither are doc text, remarks, examples, or instructions: changing a body never invalidates a caller, and changing an example invalidates only the item that owns it.
- A check is keyed by `(item digest, sorted interface digests of every item and type the item names directly, checker version)`. Two clients at the same revision get the same key, which is what makes a shared cache answer the same question twice.

## 8. What this makes possible

- A patch names an item and an expected digest (contract §3), and the digest is defined, so "the item has changed since" is a decision rather than a guess.
- A diagnostic's span is item-relative and recomputed from the printed form (grammar §7), so a span survives a rename and a move.
- The parity rule can compare two implementations object for object, because every object names items and types by an ID both implementations derive the same way from the same text.
- The change summary (§7 of the contract) can report `moved` versus `modified`, because the record tells them apart.
