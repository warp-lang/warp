# Toolchain API contract

**Status:** draft for review. **Contract:** 3.2.0, cut against language 0.1.0 ([versions](versions.md)).

This is the interface between agents and the Warp toolchain. [The design](design.md) explains why it exists; this document says exactly what crosses it. `warpc` is written to satisfy this contract, and a client can be written against it before `warpc` exists. Where implementation and contract disagree, the contract wins until it is amended.

Nothing here depends on the grammar. The parts that do — the replacement language of §4 and the tree serialization of §5 — are named as open in §11.

## 1. Terms

- **Item** — a function, type, module member, constant, instruction block, or skill. The unit of identity, editing, checking, and review.
- **Tree** — the canonical syntax tree of one item.
- **Digest** — `sha256:` plus the SHA-256 of an item's or a revision's canonical serialization. Identifies a tree without comparing it.
- **Revision** — the digest of the whole state a client last saw.
- **Patch** — a list of structural edits against a revision.
- **Change** — one accepted patch, with its metadata.

## 2. Item identity

Every item has an ID, an opaque string of the form `w1:` followed by 26 lowercase base32 characters. Clients must not parse it, sort by it, or derive meaning from it; §9 Q2 decides how it is produced ([identity.md](identity.md) §2), and how it is stored reaches a client in exactly one way — an item's ID is read from the record committed beside it, and a record that disagrees with the tree is refused with `WARP-E0508 record-disagrees-with-tree` rather than re-derived ([identity.md](identity.md) §4, [decision 0012](decisions/0012-a-record-is-the-identity.md)).

Rules:

- An item's ID does not change when its body, signature, or name changes.
- An ID is never reused for a different item, even after the original is deleted.
- Deleting an item retires its ID. Re-creating the code produces a new ID; reverting the deletion restores the old one.
- Every reference in every object below is by ID. Names appear only as display text.
- An ID that no longer exists is an error the client must handle, not a warning to ignore.

## 2.1 Instruction items

An instruction block and a skill are items. They have IDs, they are patched in §4, they appear in the summary in §7, and they are checked.

```json
{
  "item": "w1:3x9m4kcq7v0cdtp8rz5n3bau2",
  "kind": "instruction",
  "scope": { "module": "w1:0m2n8xjq4b7cy5raz3dk6pewu", "items": ["w1:7k3q9r2mx8tb0c4vdh5n6s1pa"] },
  "text": "Never pass untrusted bytes to `parse_header`; call `validate` first.",
  "references": ["w1:7k3q9r2mx8tb0c4vdh5n6s1pa", "w1:9f2m1xqke7v0cdtp8rz5n3bau"]
}
```

- An instruction's `text` is prose, because prose is what reaches a model. Everything around it is not: the scope is a set of item IDs, and every item the text refers to is declared in `references`.
- A reference that no longer resolves is `WARP-E0412 unresolved-instruction-reference`, with a fix when the referent can be identified — a rename or a move, from the change record. A skill naming a toolchain command or flag that does not exist fails the same way.
- Instruction and skill items are not exempt from anything: they are edited by patch, they are summarised, and a change to them is visible to review.

## 3. Revisions and concurrent edits

Every request carries the revision the client last saw. Two clients at the same revision may both submit; the toolchain resolves them structurally:

- Patches that touch **disjoint items** are merged. A rebased patch is applied to the new revision and the client receives the revision it produced.
- Patches that touch **the same item** are rejected for the later one, with the IDs that conflicted and the two patches, so the client can re-read and retry rather than guess.
- An edit may carry an **expectation**: the digest the target item had when the edit was computed. If the item has changed since, the edit is rejected even if the surrounding tree still parses. This is what prevents the "applied three lines off" failure.
- Application is all-or-nothing. A partially applied patch never reaches a revision.
- A patch is idempotent under the same `request_id`: a resent patch returns the same result and applies nothing twice.

## 4. Editing

```json
{
  "op": "patch",
  "contract": "3.2.0",
  "request_id": "a3f1c2d0",
  "revision": "sha256:1f0e...",
  "edits": [
    {
      "item": "w1:7k3q9r2mx8tb0c4vdh5n6s1pa",
      "expect": "sha256:9b2c...",
      "replace": "body",
      "with": { "...": "subtree" }
    },
    {
      "item": "w1:7k3q9r2mx8tb0c4vdh5n6s1pa",
      "replace": "examples",
      "append": [{ "...": "subtree" }]
    },
    {
      "item": "w1:2aax0k3jv7b1c4tp8rz5n3bau",
      "expect": "sha256:6d1e...",
      "rename": "parse_request_header"
    },
    {
      "item": "w1:9f2m1xqke7v0cdtp8rz5n3bau",
      "expect": "sha256:0c47...",
      "delete": null
    },
    {
      "new": { "kind": "function", "name": "parse_header", "...": "..." },
      "in": "w1:0m2n8xjq4b7cy5raz3dk6pewu"
    }
  ]
}
```

- `replace` names one part of an item: `signature`, `body`, `docs`, `examples`, or `item` for the whole thing. Nothing else is replaceable.
- **A subtree is a canonical node** ([decision 0007](decisions/0007-a-patch-carries-canonical-subtrees.md)): the object [grammar.md](grammar.md) §7 lists, its keys in §7's order, read as JSON — the same bytes whose hash is the digest an edit expects, so a client can compute it without a second encoding. `signature` is the item's interface keys for its kind, `body` is the node that holds its body, `docs` is an array of strings, and `examples` is an array of example objects. `append` adds to the end of `examples` and to nothing else, and a part an item does not have — `body` on a `primitive` — is not replaceable.
- **An unknown key in a subtree is refused, not ignored.** §10 lets a client ignore fields it does not know in a response, where the toolchain may be newer; a request is the other direction, and applying a node while dropping what it did not understand would apply a patch the client did not write.
- **`rename` carries the new name and nothing else** ([decision 0010](decisions/0010-a-rename-and-a-deletion-are-edits-of-their-own.md)), and it is the one edit whose shape is the same for every kind: its operand is a JSON string, because that is the value [grammar.md](grammar.md) §7 gives the `name` key of every item node, so a name is spelled one way whether it stands in a subtree or in a rename. It sends no subtree because the name is the only key it changes, and sending a whole signature would make a client restate an interface that is not changing, while leaving the toolchain to infer from which part was sent whether a new name is a rename or a re-creation. The keys stand in the order §7 gives the node that carries the name: the item and its `expect` stand where `public` stands, before it.
- **`rename` writes the record, and the item keeps its ID.** A name is not the item's code: accepting a `rename` rewrites `name` in the item's record ([identity.md](identity.md) §3), which no other edit does, and the ID survives (§2). What does move is the item's digest and the revision, because `name` is a key of the canonical node ([identity.md](identity.md) §5, [decision 0011](decisions/0011-the-digest-covers-the-whole-node.md)): the edit changes no part of the item, and the item's bytes change all the same.
- **`delete` carries no operand, and writes `null`.** `null` is how [decision 0008](decisions/0008-a-node-names-its-kind.md) writes a part that is not there, and every edit here is an object whose operand key is present; a `true` flag would be a value with one legal setting. Accepting a `delete` removes the item from its module and sets `retired` in its record ([identity.md](identity.md) §4): the record stays, so the ID is spent: §2 forbids giving it to a different item, and the record is what says so.
- **A `delete` is refused where the item is still referenced.** `WARP-E0507 item-still-referenced` fires when another item in the package resolves a reference to it — from a body, a signature, an `example`, or an instruction's or a skill's `for` — and the rejection carries those items in `related`, in §6's shape, so a client can see what has to change first. The reference set is the state the patch produces, not the state it started from: a patch that deletes a caller and its callee together is one change, and refusing it would demand an intermediate revision that does not check.
- **A `rename` is refused where the name is taken.** `WARP-E0505 name-in-use` is the code `new` already gets for one condition, and one condition is one code whichever edit produced it.
- There is **no text edit operation**. The printer's output is not an input. A client holding text converts it to a tree first, with `op: "parse"`, and is told where the conversion was not exact.
- Response: the new revision, the digest each edit produced (a `delete` produces none: there is no tree after it), and — if any edit was rejected — one rejection per edit, with a code from the `5xxx` class ([diagnostics.md](diagnostics.md) §3), the edit it came from, and `current`: the item as it is now, in canonical form, so a client can retry without re-reading.
- **A rejected patch changes nothing.** No edit is applied, no record is registered, and the revision is the one the request carried. A patch resent under the same `request_id` returns the first response and applies nothing a second time.

## 5. Checking

```json
{
  "op": "check",
  "contract": "3.2.0",
  "revision": "sha256:1f0e...",
  "only": ["w1:7k3q9r2mx8tb0c4vdh5n6s1pa"]
}
```

```json
{
  "contract": "3.2.0",
  "revision": "sha256:1f0e...",
  "status": "errors",
  "diagnostics": [ "... §6 ..." ],
  "checked": 4,
  "cached": 3,
  "incomplete": [{ "item": "w1:55cd...", "because": "w1:7k3q..." }]
}
```

- `status` is `ok`, `errors`, or `incomplete`. `incomplete` means an item could not be checked because something it depends on failed; `because` names it. An agent must not read `incomplete` as passing.
- `only` narrows the request but never to a lie: an item whose dependencies changed is rechecked regardless.
- Cache keys are the item's own digest plus the digests of the interfaces it depends on. Two clients at the same revision get the same answer, from cache or not.

## 6. Diagnostics

```json
{
  "code": "WARP-E0132",
  "severity": "error",
  "item": "w1:7k3q9r2mx8tb0c4vdh5n6s1pa",
  "span": { "item": "w1:7k3q9r2mx8tb0c4vdh5n6s1pa", "from": 118, "to": 131 },
  "message": {
    "template": "effect-not-declared",
    "params": { "effect": "io", "callee": "w1:9f2m1xqke7v0cdtp8rz5n3bau" }
  },
  "fix": [
    {
      "title": "Declare the `io` effect",
      "edits": [ { "item": "w1:7k3q...", "replace": "signature", "with": { "...": "subtree" } } ]
    }
  ],
  "docs": "https://github.com/warp-lang/warp/blob/main/docs/diagnostics/WARP-E0132.md",
  "related": []
}
```

Rules:

- **Codes are stable and append-only.** `WARP-<W|E|N><four digits>`: warning, error, note. Retiring a code is allowed; reusing one for a different problem is not. Changing what a code means or when it fires is a breaking change to this contract.
- **One template per code, parameters not prose.** The human sentence is rendered from the template by the toolchain, so the same mistake always produces the same sentence and tests can compare objects instead of strings.
- **The span is exact**, and it names one of two places. The item case gives byte offsets into that item's printed form; the file case gives byte offsets into the file's normalized text ([files.md](files.md) §1), and into the raw bytes only when the file is not UTF-8. A span is one or the other, never both: `{"item": "w1:…", "from": 118, "to": 131}` or `{"file": "lexer/scan.warp", "from": 0, "to": 3}` ([decision 0005](decisions/0005-a-span-names-an-item-or-a-file.md)). A record is a file's place rather than a third one — `ids/<26 characters>.id` from the package root, offsets into the record's own bytes, which are one canonical line ending in `\n` that a checkout never converts ([files.md](files.md) §1) — so `WARP-E0508`'s span is `{"file": "ids/…", "from": 0, "to": <the record's length>}` ([decision 0014](decisions/0014-a-record-disagreement-spans-the-record.md)).
- **`item` is present exactly when the span is an item's.** A diagnostic about a file has no item to name, because there is no tree yet, and absent is how it says so. A client must read `item` as optional rather than as always present.
- **`types` appears only when a diagnosis compares two types**, as `expected` and `found`, each rendered the one way [types.md](types.md) §9 renders a type; a mismatch is that comparison. A diagnosis that could not find what it needed — an unresolved name, a call with the wrong number of arguments — names what it looked for in `message.params` instead, and an effect error names the effect there, carrying no `types`, because an effect is not part of a type and a type's one rendering never contains one ([model.md](model.md) §9).
- **`fix` is machine-applicable.** Applying every edit in a fix, against the revision the diagnostic was reported on, produces a tree for which that diagnostic no longer fires. A fix that cannot be guaranteed is not offered.
- **A file-level diagnostic carries no fix.** The replacement language of §4 addresses items, so there is nothing a fix about a file could name; those repairs are reported by their code and made by hand. A fix is offered only where applying it can be promised.
- **`severity: "error"` blocks.** `warning` does not, and `note` never appears alone.
- **`related`** carries the other locations a reviewer needs (the callee, the declaration, the earlier definition), each with the same span shape.

## 7. The semantic change summary

This is what a reviewer reads. It is generated from the tree diff and the diagnostics, never hand-written.

```json
{
  "contract": "3.2.0",
  "from": "sha256:1f0e...",
  "to": "sha256:44a1...",
  "items": [
    {
      "item": "w1:7k3q9r2mx8tb0c4vdh5n6s1pa",
      "kind": "function",
      "name": "parse_header",
      "change": "modified",
      "signature": { "effects": { "added": ["io"] }, "params": { "added": 0, "changed": 0 } },
      "contracts": { "preconditions": { "added": 1, "removed": 0 }, "errors": { "added": 1 } },
      "examples": { "added": 2, "changed": 0, "removed": 0 },
      "body": "changed"
    },
    { "item": "w1:2aax0k3j...", "kind": "function", "name": "write_header", "change": "added" },
    { "item": "w1:9f2m1xqke7v0cdtp8rz5n3bau", "kind": "function", "name": "validate_header", "change": "renamed", "was": "check_header" }
  ],
  "dependents_affected": ["w1:55cd9z1h..."],
  "summary": "`parse_header` now performs `io`; one precondition and one error case added; two examples added; `check_header` renamed to `validate_header`. One dependent rechecked."
}
```

- `summary` is one generated sentence, and it is the first thing shown.
- `body` reports `changed`, `unchanged`, or `moved`; it never contains a text diff. A reviewer who wants text can ask the toolchain to print both revisions.
- `change` is `added`, `modified`, `renamed`, or `removed`. A `renamed` entry carries `was`, the name the item had in `from`, and no part counts, because a rename changes none. A `removed` entry carries only the item's ID, kind, and name, because there is no tree left to compare. A rename is never reported as a removal and an addition, and a deletion is never reported as a rewrite: that difference is what the ID is for ([decision 0010](decisions/0010-a-rename-and-a-deletion-are-edits-of-their-own.md)), and a reviewer reading the summary must not have to reconstruct it from two entries.
- `dependents_affected` lists items whose checks changed because of this change, which is the question a reviewer actually asks about blast radius.
- Instruction and skill items appear as entries of their own, with `"kind": "instruction"` or `"kind": "skill"` and the new text quoted in the summary rather than diffed. Instructions are input to agents, so a change to one is named in the generated sentence and never left to be found.

## 8. Change records

Every accepted patch produces a record, returned with the new revision:

```json
{
  "change": "c:8f2a1c",
  "author": { "kind": "agent", "id": "agent:capy/warp-1", "model": "..." },
  "task": "OLI-12",
  "parent": "c:7d0b93",
  "revision": "sha256:44a1...",
  "checks": { "status": "ok", "diagnostics": 0, "cached": 12 },
  "committed": false
}
```

Traceability lives here, not in the language: the commit message references the change ID, and the toolchain keeps the record. `committed` records whether a revision reached the repository, so an uncommitted passing revision can never be mistaken for a landed one.

## 9. Transports

- **`warpc check --json [path]`** — one-shot, for CI and for agents that spawn a process per step. Writes **one** JSON object: the response of §5, diagnostics and status together. A stream of diagnostics as they are produced is what `serve`'s `subscribe` is for, and a client that wants one gets it there; a client that wants an answer gets one line.
- **`warpc serve`** — long-lived, JSON-RPC 2.0 over stdio. Same objects. Adds `subscribe` (stream diagnostics per item as they are produced), `revision` notification on accepted patches from any client, and `summary(from, to)`.
- Exit codes from the CLI: `0` ok, `1` diagnostics, `2` usage or contract mismatch, `3` incomplete.
- The CLI is a subset of `serve`: every CLI answer must be reproducible through `serve` with the same revision, and it is one response object rather than a fragment of a session.

## 10. Versions

- `contract` is a semantic version string, `"3.2.0"` today. Its parts mean what [versions.md](versions.md) §2 says: a `MAJOR` change breaks a client that worked, a `MINOR` change adds and removes nothing, and a `PATCH` changes no object at all.
- **Additions do not break clients.** A client must ignore unknown fields and unknown diagnostic codes rather than fail on them, which is what lets the contract add a field without coordinating with anyone.
- **A client sends `contract` with every request.** The toolchain answers with the version it speaks and refuses a request whose major it does not speak, rather than guessing at a version it was not written for.
- **A contract version declares the language version it was cut against** and applies to that version and every later one ([versions.md](versions.md) §4). A client pins the contract and never tracks the language.
- The language is versioned separately ([versions.md](versions.md) §1): syntax churn that changes no object does not move this version, and an object that changes moves this version before the syntax that produces it can be relied on.

## 11. Not yet specified

- **Sharing a cache between machines**, as opposed to between processes on one machine. The cache key is specified so this becomes a transport problem, not a design one.
- **The behavior of `serve` when two clients disagree about `contract`**, beyond refusing the older one.
