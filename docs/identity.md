# Item identity, digests, and revisions

**Status:** draft for review. Settles [design](design.md) Q2 and Q3, and settles what a record is — the identity, not a cache of it — in [decision 0012](decisions/0012-a-record-is-the-identity.md). Depends on the canonical tree ([grammar.md](grammar.md) §7) and on the contract's rules for IDs ([toolchain-api.md](toolchain-api.md) §2).

§2 of the contract requires an item's ID to survive a rename, a move, and any change to its body, to be never reused, to be retired on deletion and restored on revert — and Q2 asked where that identity lives. The recommendation there was "derived IDs with a rename map in the change metadata", and this document makes that work by saying where the map lives, what makes it reproducible, and what hashes what. Without it, a fresh clone would have to derive IDs from current names, so one rename on one branch would invalidate every patch, diagnostic, and review anchor in flight on another. The records are committed, so a clone reproduces every ID from the files it checked out, and they are read as the identity rather than as a cache of it: a record that disagrees with the tree is an error ([decision 0012](decisions/0012-a-record-is-the-identity.md)).

## 1. What identity has to survive

| Event | Required outcome |
| --- | --- |
| A body, signature, effect, or contract changes | same ID |
| The item is renamed | same ID |
| The item moves to another module, or the file moves | same ID |
| The item is deleted | ID retired, never reappears |
| The item's code is re-created after deletion | **new** ID |
| The tree is edited as text outside the toolchain, e.g. `git checkout` of someone else's file | identity is read from the records (§4): an item no record names is unregistered and gets a birth ID, and a record that names no item of its own is `WARP-E0508 record-disagrees-with-tree`, refused and never reconciled |

The last row is the cost of storing text ([design](design.md) Q1) and it is stated rather than hidden: identity is recorded rather than re-derived (§4), so a rename made by editing text leaves its record naming the old place and is refused rather than read as a deletion and a birth. The one text edit the toolchain cannot see is the deletion of a record: an item whose record is removed in the same commit as its rename is unregistered, and its ID is a new birth — nothing in the tree says otherwise, and the commit that removed the record is where the change is visible. That is Q1a's problem arriving by a different road, and it does not get its own answer here.

## 2. The ID

```
w1:kb4m2nq7v3x0t8z5r1y6p9cwsd
```

- The prefix is `w1:` and the body is the first 130 bits of `sha256` of the preimage below, written in lowercase RFC 4648 base32 (`abcdefghijklmnopqrstuvwxyz234567`, without padding), which is exactly 26 characters.
- The preimage is the UTF-8 bytes of:

  ```
  warp-item-1 \n <kind> \n <birth module> \n <birth name> \n <birth ordinal>
  ```

  where `kind` is `function`, `type`, `error`, `constant`, `instruction`, or `skill` — the item kinds of the contract's §1, because an `example` is a part of the item above it and has no ID of its own; `birth module` is the item's module path at birth; `birth name` is its name at birth; and `birth ordinal` is the smallest non-negative integer that no record already claims for that `kind`, `birth module`, and `birth name`. The search reads the records' **birth facts** and nothing else (§3): a record claims the ordinal it was born with while it lives and after it is retired, and a record whose item has moved goes on claiming it, because a move rewrites where the item is and never what it was born as.
- The ID therefore depends only on the identity an item was born with, never on its current name, module, or content. A body edit cannot change it, neither can a rename, and neither can a move: all three change the tree or the record's current location, and the preimage reads four facts none of them writes.
- Two items cannot collide without a SHA-256 collision; two items of the same kind, birth module, and birth name differ by ordinal, which is how re-creating deleted code produces a new ID (contract §2).
- **The record carries those four facts** (§3), so a clone can check every file name in `ids/` against the facts its record holds without reading the tree, and a record's file name is the ID its own four facts derive.

## 3. The record

Every item has one record file: `ids/<26-character id>.id` in the package root, canonical JSON, one line:

```json
{"kind":"function","birth_module":"header","birth_name":"parse_header","ordinal":0,"module":"http","name":"read_header","retired":false}
```

- The keys stand in that order, and every one of them is present: the record is one line whose bytes two branches registering the same item must both produce, so its order is fixed here rather than by whichever JSON writer the toolchain uses.
- **A record holds two kinds of fact, and only one of them moves.**

  | Keys | What they are | What writes them |
  | --- | --- | --- |
  | `kind`, `birth_module`, `birth_name`, `ordinal` | the item's **birth facts** — the four values §2's preimage reads, in the preimage's order | nothing: written once, when the item is registered (§4) |
  | `module`, `name` | the item's **current location** | a move rewrites `module`; a rename rewrites `name` ([contract](toolchain-api.md) §4) |
  | `retired` | whether the ID is spent | a deletion sets it; a revert restores it (§4) |

- **A move rewrites `module` and nothing else; a rename rewrites `name` and nothing else.** No edit, no merge, no repair, and no re-reading of the tree may write a birth fact. `kind`, `birth_module`, `birth_name`, and `ordinal` are fixed at registration, and the only two ways a record stops saying them are a new record — a new birth, with a new ID — and the deletion of this one, which spends the ID. That is what keeps §2 true: an ordinal is claimed by the item that was born with it, wherever that item stands now and whether or not it still lives ([decision 0013](decisions/0013-a-record-keeps-its-birth-facts.md)).
- **The records are committed, and they are part of the package.** `ids/` sits beside the modules ([files.md](files.md) §3), and the commit that registers an item is the commit that adds its record, so a clone reproduces every ID from the files it checked out, a rename appears in a diff as one rewritten line, and CI can check that a merge kept an item's identity. A record is not a cache the toolchain could rebuild on demand: it is the identity, and §4 reads it as one ([decision 0012](decisions/0012-a-record-is-the-identity.md)).
- **One file per item is what makes this mergeable.** Two agents renaming two different items touch two different files and never conflict. A rename in one branch and an edit in another touch no common file. Only two renames of the same item conflict, and that conflict is correct. The cost is file count — one small file per item, in warpc's case a few hundred — which is a directory listing at read time.
- A record is written by the toolchain when the item is registered (§4) and on every rename or move it performs.
- Registering is idempotent: the record's content is fixed by the item's kind, its birth module and birth name, and the ordinals no record claims — and an item being registered for the first time is born where it stands, so its birth facts are its current place — so two branches registering the same new item write identical bytes and a merge keeps one copy.
- This is the record's whole shape: seven keys, in that order, every one of them present. A file in `ids/` that is missing one of them — in particular a `birth_module` or a `birth_name` — is not a record in this form, and reading it as a birth at its current place is the mistake §2 rules out.

## 4. Reading identity from the records

The tree says what the code is; the records say which item it is. For each item in the tree, in file order:

1. If a **live** record — one whose `retired` is `false` — has the item's `kind`, `module`, and `name`, which is the record's current location (§3), the item has that record's ID, which is its file name.
2. An item no live record names is **unregistered**: its ID is derived as a birth (§2), using the smallest ordinal no record claims for that kind and for the module and name the item has now — an unregistered item has no other place to have been born at, and the record written for it will say so. The ordinal is searched over the records' **birth facts**, never over where their items currently stand: a retired record goes on claiming its ordinal, and a record whose item has moved goes on claiming the one it was born with, so re-created code gets a new ID and never the spent one, and the derivation is the same in every clone because the records it counts are the ones committed beside it.
3. **A live record that does not name exactly one item is an error**, `WARP-E0508 record-disagrees-with-tree` ([diagnostics.md](diagnostics.md) §3), and never something to reconcile: the toolchain cannot know whether the tree or the record is right, and the two readings are opposite repairs — renaming the item back, or retiring the record and giving the code a new ID. Two live records that name one item are the same disagreement seen from each of them, and each produces its own diagnostic. What it names and what it carries are these:

   - **Its span is the record's file**: `{"file": "ids/<26-character id>.id", "from": 0, "to": <the length of the record's canonical text>}`. A record is addressed by its path from the package root the way a file is, and the case this code exists for has no item to span. The offsets are byte offsets into the record's own bytes, which §3 fixes as one canonical line ending in `\n` and a checkout never converts ([files.md](files.md) §1); the span is the whole record's claim and stops before its line ending, because which of its keys is wrong is exactly what is not derivable, so the extent is the text `record` carries ([decision 0014](decisions/0014-a-record-disagreement-spans-the-record.md)).
   - **The top-level `item` is absent.** §6 of the contract makes `item` present exactly when the span is an item's ([toolchain-api.md](toolchain-api.md) §6), and this one is a file's.
   - **It carries three `message.params`.** `item` is the ID its file name gives it, a string. `record` is the record's canonical JSON text — its one line, without the line ending — so a client shows what the file says rather than a re-encoding of it. `tree` is the list of items the tree holds at the record's `kind`, `module`, and `name`, the triple the record claims: each an object `{"item": "<id>", "kind": "<kind>"}`, empty where the tree holds none, one entry in the ordinary case, and two where a text merge has left two items of one kind and name in one module. It is read at `kind` as well as at `module` and `name` because one module may hold a type and a function of one name ([diagnostics.md](diagnostics.md) §3's `E0505`), and the empty case is `[]` rather than `null` because the contract spells an empty set that way (`related`, `incomplete`) and does not want a second way to say none.
4. A retired record names nothing and is not checked: its `name` and `module` are where the item was, and the deletion that retired it was a patch.

Reading never writes, and neither does it repair: a disagreement is reported, and the toolchain reads nothing further from that package. Registration writes the record when a patch that includes the item is accepted, and a check on a hand-edited tree reports an unregistered item with its derived ID so an agent can use it in a patch; the record reaches the repository with the commit that carries that patch.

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
- An interface digest is the SHA-256 of the canonical bytes of that signature **after substituting, for every declared type named in it, that type's representation digest** — the digest of its fields and variants, recursively ([decision 0024](decisions/0024-a-representation-digest-covers-the-declarations-it-reaches.md)). The substitution is what makes the cache sound: adding a field to `Header` changes what a caller of `parse_header` must know even though `parse_header`'s own text is untouched. **What stands in the replaced position is settled below** ([decision 0025](decisions/0025-a-substituted-type-keeps-its-path-and-its-arguments.md)): the head of the `named` node only, so that the arguments the source wrote survive and `Pair<U32>` is not `Pair<String>`.
- A type's **representation digest** covers what a user of the type can come to know: the declaration and every declaration it reaches, as §7 of [grammar](grammar.md) writes each of them, with the declaration's own `name` left out and every reference written as a path. It is a second digest with a second job — the item digest of §5 covers the name and the revision moves ([decision 0011](decisions/0011-the-digest-covers-the-whole-node.md)) — and its preimage, and the reason a declaration that contains itself terminates, are settled below ([decision 0024](decisions/0024-a-representation-digest-covers-the-declarations-it-reaches.md)).
- Bodies are not in an interface, and neither are doc text, remarks, examples, or instructions: changing a body never invalidates a caller, and changing an example invalidates only the item that owns it.
- A check is keyed by `(item digest, sorted interface digests of every item and type the item names directly, checker version)`. Two clients at the same revision get the same key, which is what makes a shared cache answer the same question twice.

### The representation digest's preimage

A representation digest is `sha256:` followed by the lowercase hex SHA-256 of the UTF-8 bytes of the canonical JSON object

```
{"kind":"representation","types":[ …one entry per reachable declaration… ]}
```

written by [grammar.md](grammar.md) §7's serialization rules, which are the bytes every digest in this section hashes:

- **`types` holds the declaration and every declared type reachable from it** — through a field's type, a variant's fields, a type argument, a reference's referent, a union's arm, a tuple's member, or a function type's parameter or return type — each exactly once, sorted by `path` in byte order, segment by segment, a path that is a prefix of another before it.
- **An entry is §7's node for that declaration**, restricted to the two parts [decision 0007](decisions/0007-a-patch-carries-canonical-subtrees.md) calls its `signature` and its `body`: for a `type`, `public`, `type_params`, `fields`, `variants`; for an `error`, `public`, `fields`. `kind` comes first, as §7 writes it, and `name` is replaced in place by `path`, the declaration's module path as an array of segments. No `examples`, `doc`, `remark`, or `close_remark` key appears anywhere in an entry, so editing a comment or an example rechecks nobody.
- **Every `named` type inside an entry is written as §7 writes it, with its `path` resolved**: `Span` written inside module `header` and `header::Span` written anywhere are one node. A name that resolves to a type parameter, to the built-in `List` or `Map` ([types.md](types.md) §2), or to no item is left as the tree has it — none of the three is a declaration, so none is reached and none is an entry.
- **A declaration `std` holds is in the set like any other**, read from the commit [types.md](types.md) §10 pins, so a digest is a function of the package and the pin and never of the `ids/` records.

**Recursion costs nothing, because `types` is a set and not an unfolding.** `type Node { next: List<Node> }` reaches `Node`, writes it once, and stops; a package's finitely many declarations are the base case "recursively" was missing. There is no depth limit and no cycle marker, and an entry is a function of one declaration alone, so the set's own order is the only ordering rule.

For `type Header { magic: U32 }` in module `header` the preimage is one entry, and the digest is `sha256:b5c28b4283a38c372293783ecc5a505c81c8a6cf4029e65789c10f8870673c98`:

```json
{"kind":"representation","types":[{"kind":"type","path":["header","Header"],"public":false,"type_params":[],"fields":[{"name":"magic","ty":{"kind":"prim","name":"U32"}}],"variants":[]}]}
```

**A rename is visible to every item that writes the type's name.** An entry carries the declaration's path and so does every reference in the set, so renaming a type moves its own digest, the digest of every declaration above it, and the interface digest of every signature that names any of them. What the exclusion of `name` buys is narrower than it looks and is worth stating: a path is how a type is written ([types.md](types.md) §10), a rename leaves every item that wrote the old path naming nothing until `check` reports `WARP-E0102 unresolved-name` for it, and a cached answer for such an item must not survive. A rename therefore costs every item whose text names the type, which is exactly the set of items the rename breaks.

### The substituted form

A `named` type that resolves to a declaration is written, wherever a type stands, as

```
{"kind":"representation_ref","path":[ …the declaration's module path… ],"digest":"…","args":[ …the written arguments, substituted… ]}
```

- **The head is replaced and the arguments are kept.** `Pair<U32>` and `Pair<String>` differ in `args` and nowhere else. Dropping them would give one digest to two instantiations, and a caller passing the old one would never be rechecked — `WARP-E0101 type-mismatch` answered from a cache with a green.
- **`path` is the resolved declaration's module path**, so `Span` written inside module `header` and `header::Span` written anywhere are one form, and `IoError` inside `std` and `std::IoError` elsewhere are one: two spellings of one type ([types.md](types.md) §10) do not become two digests. The path is also what tells `Meters` from `Feet` — two types with one shape are two types ([types.md](types.md) §4), and the shape alone is one digest.
- **`digest` is that declaration's representation digest**, written in full, `sha256:` and lowercase hex.
- **`args` holds the arguments the source wrote**, in source order, each substituted by this rule, and `[]` when none is written.
- **A `named` that resolves to no declaration is written as the tree has it**, with only its `args` substituted: a type parameter, the built-in `List` or `Map` ([types.md](types.md) §2), or a name that resolves to nothing. `List<Header>` is therefore a `named` node for `List` with one substituted argument.
- **Every key is present, in the order above.** The object is not a node of the tree — no `.warp` file contains it, the printer has no rule for it, and no patch carries it — and its `kind` is no table's name, which is how a reader is told so.

A reference, a union, a tuple, or a function type is not substituted: each is written as §7 of [grammar](grammar.md) writes it, with the substitution applied wherever a declared type stands inside it.

The interface digest's preimage is the item's `signature` node — [decision 0007](decisions/0007-a-patch-carries-canonical-subtrees.md)'s keys for its kind, `kind` first and in §7's order — substituted throughout and hashed as `sha256:` plus hex. For module `header`'s `parse_header`, whose return type is `Header | BadMagic`, it is 548 bytes and hashes to `sha256:b3110a4c0c3ca140a4255cc76833a5110218a2cfb69ee2541d61980f87239d75`:

```json
{"kind":"fn","public":true,"name":"parse_header","type_params":[],"params":[{"name":"bytes","ty":{"kind":"ref","lifetime":null,"ty":{"kind":"prim","name":"Bytes"}}}],"returns":{"kind":"union","arms":[{"kind":"representation_ref","path":["header","Header"],"digest":"sha256:b5c28b4283a38c372293783ecc5a505c81c8a6cf4029e65789c10f8870673c98","args":[]},{"kind":"representation_ref","path":["header","BadMagic"],"digest":"sha256:08465992524da7390563383c629980f29b46fb13e7042e87356577c46d7f6f6d","args":[]}]},"effects":[],"requires":null,"ensures":null}
```

Its `body`, `examples`, `doc`, and `remark` keys are absent, because a body is not in an interface and neither is documentation, so editing either rechecks no caller.


## 8. What this makes possible

- A patch names an item and an expected digest (contract §3), and the digest is defined, so "the item has changed since" is a decision rather than a guess.
- A diagnostic's span is item-relative and recomputed from the printed form (grammar §7), so a span survives a rename and a move.
- The parity rule can compare two implementations object for object, because every object names items and types by an ID both implementations derive the same way from the same text.
- The change summary (§7 of the contract) can report `moved` versus `modified`, because the record tells them apart.
- **A merge is checkable.** CI reads the merged tree and the merged records, and they name the same items or the merge is refused ([roadmap.md](roadmap.md) §3.3's milestone 5). Without a committed record there is nothing in a checkout for that check to read.
