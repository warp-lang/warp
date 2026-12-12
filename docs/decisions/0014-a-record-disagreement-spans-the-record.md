# 0014. A record disagreement's span names the record, and its `tree` names what is there

**Status:** proposed for review. Closes [#154](https://github.com/warp-lang/warp/issues/154). What it settles is how `WARP-E0508 record-disagrees-with-tree` is addressed and what its three parameters hold: its span is the record's file, it has no top-level `item`, `record` is the record's canonical text, and `tree` is a list read at the record's kind, module, and name. Moves no contract version: `E0508` raises a condition no toolchain can raise yet — milestone 5 is `planned` ([roadmap.md](../roadmap.md) §3.3) — which [versions.md](../versions.md) §5 prices at no version, the reading [0012](0012-a-record-is-the-identity.md) used for the code itself; and the span borrows a shape §6 of the contract already has rather than adding one. Moves no language version: no `.warp` file changes meaning and `VERSION` still reads `0.1.0`. Changes no corpus case: a case holds no records, so the condition cannot be written as one ([corpus.md](../corpus.md) §3). Adds no code: this writes down what one existing code carries.

## The question

[identity.md](../identity.md) §4.3 gave `E0508` three parameters — `item`, `record`, `tree` — and no span, while [toolchain-api.md](../toolchain-api.md) §6 allows a diagnostic's span to name an item or a file and requires the span to be exact. A record is neither:

- `ids/<id>.id` is not a `.warp` file, so "byte offsets into the file's normalized text" ([files.md](../files.md) §1) said nothing about what a record's text is.
- **When the record names no item, there is no item to span** — which is exactly the case the code exists for, so the two choices were not interchangeable.
- `tree` had no written shape. §4.3 said it was "the item the tree holds at the record's `module` and `name`, as its ID and kind, or `null` where it holds none": two fields, no statement of how they become one parameter, and no value for a tree that holds several items at that place.

## Decision

**The span names the record's file, and the parameters say what the record claims and what the tree holds.**

```json
{
  "code": "WARP-E0508",
  "severity": "error",
  "span": { "file": "ids/kb4m2nq7v3x0t8z5r1y6p9cwsd.id", "from": 0, "to": 136 },
  "message": {
    "template": "record-disagrees-with-tree",
    "params": {
      "item": "w1:kb4m2nq7v3x0t8z5r1y6p9cwsd",
      "record": "{\"kind\":\"function\",\"birth_module\":\"header\",\"birth_name\":\"parse_header\",\"ordinal\":0,\"module\":\"http\",\"name\":\"read_header\",\"retired\":false}",
      "tree": []
    }
  },
  "related": []
}
```

`136` is the length of that record's canonical text in bytes, and the span covers exactly the bytes `record` carries; the file's line ending is outside it. The record's `docs` URL and the absence of `fix` are §6's, not this record's: a fix is "none" for `E0508` because which of the record and the text is right is not derivable, so the field is absent, as it is for every code without one.

- **The span borrows the file case.** A record is addressed by its path from the package root the way a file is, and the case the code exists for has no item to span, so the item case is not available where it would matter. Its offsets are byte offsets into the record's own bytes, which §3 of [identity.md](../identity.md) fixes as one canonical line ending in `\n`, and which a checkout never converts ([files.md](../files.md) §1).
- **The span covers the record's whole claim**, `0` to the length of its canonical text, and stops before the line ending. Which of the record's keys is wrong is precisely what is not derivable — that is why the code offers no fix — so the record's whole claim is the extent of the disagreement, and the bytes `[from, to)` are exactly the value `record` carries, which a client can check without opening the file.
- **The top-level `item` is absent.** §6 makes `item` present exactly when the span is an item's, and a client must read `item` as optional; this diagnostic says so by not carrying one.
- **The ID is a parameter, not the address.** `message.params.item` is the ID the record's file name gives it, so the link from the diagnostic to the identity survives even though the span is a file's.
- **`record` is the record's canonical JSON text**, its one line without the line ending: a client shows what the file says rather than a re-encoding of it, and a reviewer comparing a record in a diff sees the same bytes in both places.
- **`tree` is a list of `{"item", "kind"}`**, read at the record's `kind`, `module`, and `name` — the triple the record claims:
  - empty where the tree holds no item there,
  - one entry in the ordinary case, which is what `warpboot` emits today in a different shape,
  - two where a text merge has left two items of one kind and name in one module, which is a tree the toolchain refuses elsewhere but which the identity reader meets before any check runs.

## Why

- **The two places §6 has are item and file, and a record is a file.** The alternative was a third shape, and a third shape would make every client that reads a span handle a case exactly one code can produce. A record is a path in the package, exactly like a module's file; the only thing §6 needed was a sentence saying what its bytes are.
- **Exactness is satisfied by the whole record.** §6 requires the span to be exact, and the record's disagreement is with its claim as a whole: naming a key would be a guess about which half of a record-and-tree pair is wrong, which the code explicitly refuses to guess.
- **`kind` is part of the read because a name is not unique across kinds.** `WARP-E0505 name-in-use` keys on an item's kind and name in a module, so a module may legally hold a `type header` and a `fn header`. Reading `tree` at `module` and `name` alone would leave a reader unable to say which item the record was about — and would make the diagnostic's own answer wrong in a case the language allows.
- **A list is what answers "several".** §4.3 said "or `null` where it holds none", which had no value for the tree that holds two, and that tree is reachable: a text merge of two branches that each added an item of one kind and name leaves two.
- **`[]` rather than `null`.** The contract already spells an empty set `[]` — `related` is always present and empty when nothing is related, `incomplete` likewise — so an empty `tree` is `[]` and `null` would be a second way to say the same thing. The parameters are values a template renders, not canonical nodes, so [decision 0008](0008-a-node-names-its-kind.md)'s `null` rule does not reach them.

## The alternatives that lost

- **An item span.** It is unavailable in the case the code exists for, and a client that had to read a span as an item when there is no item would report a disagreement about an ID it invented. Ruling it out is the whole question.
- **A third span shape for a record**, e.g. `{"record": "ids/….id", …}`. Every client that reads spans — a renderer, an editor, a harness — would need a branch for one code, and the parity rule would have a shape only one diagnostic produces. The file case already says "a path in the package and a byte range in it".
- **No span, with the record named in `message.params`.** It is the smallest change, and it costs the one thing §6 requires: a client that wants to show the reader the record has only a parameter to render and no address it can open. Reading a diagnostic without a span would become a third case in §6 for one code.
- **`tree` as `{"item", "kind"}` or `null`.** It is what `warpboot` does today, and it cannot express two items at one place, which a text merge produces.
- **`record` as a parsed object rather than text.** It would put a shape in `params` that no document defines — the record's fields are §3's, but the parameter's encoding would be invented here — while the text is the one form that is already fixed, byte for byte, by §3.

## What would reverse this

- **A client that must address the record as an item.** If items ever gained an address for a record — a synthetic item per record — the span would move to the item case and the top-level `item` would come back. [Decision 0005](0005-a-span-names-an-item-or-a-file.md) rejected synthetic items for files for the same reason it would fail here: a record is not a thing with an identity that survives renames, and its path changes when the package is laid out differently.
- **A merge check that refuses a duplicated kind and name before identity is read.** If the toolchain could not reach a tree holding two items at one kind, module, and name, `tree` could be a single object again. That is an ordering change in the toolchain's read, not a decision here, and it would still leave `null` for the empty case.
- **A record format with more than one line.** If a record stopped being one canonical line, `to` would stop being the file's length and the span would have to name a range inside it. Nothing proposes that: one line is what makes registration idempotent and a diff readable ([identity.md](../identity.md) §3).

## What this does not decide

- **How `check` finds the package whose records it reads**, and how many times one disagreement is reported when two paths name one package: [#156](https://github.com/warp-lang/warp/issues/156).
- **What a patch returns for a package whose records disagree**: [#157](https://github.com/warp-lang/warp/issues/157).
- **Whether a record that is not in §3's form is refused, and with what code**: [#158](https://github.com/warp-lang/warp/issues/158). This record's span says how a record disagreement is addressed; it says nothing about a file in `ids/` that is not a record.
- **Whether a record's file name is checked against the ID its birth facts derive**: [#158](https://github.com/warp-lang/warp/issues/158) again, and the decision that puts a record's birth facts in it ([#155](https://github.com/warp-lang/warp/issues/155)) states the invariant without giving it a code.

## What it binds

[identity.md](../identity.md) §4.3 — the span, the absent `item`, and the three parameters. [diagnostics.md](../diagnostics.md) §3's `E0508` row — the span is a file's, and `tree` is a list. [toolchain-api.md](../toolchain-api.md) §6 — a record is a file's place, and what its offsets are into. It binds `warpboot`: `E0508` is spanned at `ids/<id>.id` from `0` to the record's length, `record` is rendered as the canonical line, and `tree` is a list of `{"item", "kind"}` read at the record's kind, module, and name, `[]` where none. It binds no digest, no revision, and no corpus case.

## Consequences

- **`identity.md` §4.3** states the span, says the top-level `item` is absent, and gives each parameter a shape; `tree`'s read is now at kind, module, and name rather than at module and name.
- **`diagnostics.md` §3's `E0508` row** says the span is a file's and what `tree` holds.
- **`toolchain-api.md` §6** says a record is a file's place and what its bytes are, so the "one of two places" rule holds without a third.
- **`warpboot`** needs its own issue and PR after this merges, naming this one: emit the record's path as the span with `0` to its length, stop emitting a top-level `item` for `E0508`, render `record` as the canonical text, and change `tree` from `{"item", "kind"}` or `null` to a list that is `[]` where the tree holds none. Until it does, its `E0508` is addressed differently from this record, which the parity rule would report as a difference between two implementations.
