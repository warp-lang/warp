# Diagnostics

**Status:** draft for review. Allocates the codes the specification has been using, fixes what a code means, and names the templates the contract compares.

§6 of the [contract](toolchain-api.md) makes a diagnostic an interface: a stable code, a stable template, parameters rather than prose. The documents behind it have been minting codes as they needed one — twenty-eight are referenced across the specification — and nothing says which code means what, which of them carries a fix, or what its template is called. That is the last thing two implementations need in common, because the parity rule compares code for code and template for template.

## 1. The shape of a code

```
WARP-E0132
     | |
     | 132  the number, inside its class
     W|E|N  warning, error, or note
```

- The prefix is `WARP-`; the class letter is `W`, `E`, or `N`; the number is four digits.
- **Numbers are append-only and never reused.** A retired number stays retired; reusing one for a different problem is a breaking change to the contract ([§10](toolchain-api.md)).
- **Changing when a code fires, or what it means, is breaking** and renumbers nothing. It is recorded on the issue and in the PR.
- A warning that a later version promotes to an error keeps its number and moves class: `WARP-W1101` becomes `WARP-E1101`. The digits identify the problem; the letter identifies, today, whether it blocks.
- A note that appears alone is a bug in the implementation, not a use of the contract ([§6](toolchain-api.md)).

## 2. The classes

| Digits | Class | Documents |
| --- | --- | --- |
| `0xxx` | The file, the lexer, and the syntax tree | [files.md](files.md), [grammar.md](grammar.md) |
| `1xxx` | Names, types, and effects | [types.md](types.md), [model.md](model.md) §9 |
| `2xxx` | Values: ownership, literals, arithmetic, indexing, ranges | [model.md](model.md) §2–§4, §6, [types.md](types.md) §7 |
| `3xxx` | Declarations, modules, visibility, generics | [types.md](types.md) §4–§6, §10 |
| `4xxx` | Contracts, examples, instructions, skills | [contract §2.1](toolchain-api.md), [model.md](model.md) §10 |
| `5xxx` | A request the toolchain refused, or a package it would not read | [toolchain-api.md](toolchain-api.md) §4, [identity.md](identity.md) §4, [decision 0007](decisions/0007-a-patch-carries-canonical-subtrees.md) |
| `6xxx`–`9xxx` | Unallocated | — |

The digits are drawn from the class, not from the order codes were minted in: `E0412` is the twelfth problem in the contracts and instructions class, not the four-hundred-and-twelfth diagnostic overall. That is why codes already allocated out of sequence — `E0101`, `E0132`, `E0412` — keep their numbers rather than being renumbered into a tidy run. Renumbering is a breaking change and tidiness is not a reason.

## 3. The catalog

Every code in use, with the one condition that produces it, the template whose name appears in `message.template`, the parameters that template needs, whether a fix is offered, and the document that governs it.

This table is the only list of codes there is: [`diagnostics.json`](diagnostics.json) is generated from it by [`tools/diagnostics_catalog.py`](../tools/diagnostics_catalog.py), and CI fails when the committed file differs from what the tool produces, so a client — an editor offering a filter, a harness enumerating what to expect — reads the set without parsing this page, and the published set cannot disagree with it.

| Code | Template | Params | Fires when | Fix | Governed by |
| --- | --- | --- | --- | --- | --- |
| `E0001` | `bad-escape` | — | A backslash in a string is followed by a character that is not an escape | none | [grammar](grammar.md) §1 |
| `E0002` | `unexpected-semicolon` | — | A `;` appears where a statement ends | remove it | [grammar](grammar.md) §1 |
| `E0003` | `misplaced-comment` | — | A `//` line is neither doc text above an item nor a remark at the end of a line | move it to one of those places | [grammar](grammar.md) §2.1 |
| `E0004` | `empty-effect-set` | — | `effect {}` is written | remove the clause | [grammar](grammar.md) §2 |
| `E0005` | `mixed-type-body` | — | One `type` body holds both `name: Type` fields and variants | none | [grammar](grammar.md) §2 |
| `E0006` | `orphan-example` | — | An `example` has no item above it | none | [grammar](grammar.md) §2 |
| `E0007` | `chained-comparison` | — | `a < b < c`, a comparison whose operand is a comparison | parenthesize | [grammar](grammar.md) §5 |
| `E0008` | `missing-body` | — | A `fn` has no block and is not written `primitive` | add `{}`, or write `primitive` | [grammar](grammar.md) §2 |
| `E0009` | `not-utf8` | — | A source file is not valid UTF-8 | none | [files](files.md) §1 |
| `E0010` | `byte-order-mark` | — | A file begins with a byte order mark | none (file-level) | [files](files.md) §1 |
| `E0011` | `missing-final-newline` | — | A file's last line does not end with `\n` | none (file-level) | [files](files.md) §1 |
| `E0012` | `invalid-character` | — | A `\r` not followed by `\n`, or another control character, outside a string and a comment | none | [files](files.md) §1 |
| `E0013` | `bad-file-name` | — | A file name is not a lower-case identifier path | none: the repair is a file rename, which is not a patch | [files](files.md) §2 |
| `E0014` | `duplicate-module` | — | Two files derive one module path | none | [files](files.md) §2 |
| `E0015` | `unknown-manifest-key` | — | `warp.toml` has a key that is not `name` | remove the key | [files](files.md) §3 |
| `E0016` | `missing-module-declaration` | — | A file is empty or has no `module` item | none (file-level) | [files](files.md) §5 |
| `E0018` | `unterminated-string` | `offset` | A string literal reaches the end of its line without a closing quote; carries the offset of the opening quote | none | [grammar](grammar.md) §1 |
| `E0017` | `unknown-character` | — | A character that is not part of Warp: not punctuation the grammar accepts, and not a control character (`E0012`'s problem) | none | [grammar](grammar.md) §1 |
| `E0019` | `unexpected-token` | `allowed`, `found` | The token here is not one the grammar allows; carries what was allowed and what was found | none | [grammar](grammar.md) §2–§6 |
| `E0020` | `unclosed-delimiter` | `delimiter`, `at` | A `(`, `[`, `{`, or string interpolation opened and never closed; carries the delimiter and the offset it opened at | none | [grammar](grammar.md) §4 |
| `E0101` | `type-mismatch` | `types.expected`, `types.found` | An expression's type is not the type its position requires — an argument, a return value, a `let` annotation, a condition, a contract clause, or a binary operator's right operand, where the position requires the left operand's type or `Bool`; carries `types.expected` and `types.found` | insert a cast, where the two types are numeric or the difference is a literal's type; on a binary operator's operands it casts the right one, to the left one's type | [types](types.md) §7, §9; [model](model.md) §10 |
| `E0102` | `unresolved-name` | `path` | A path in a type, an expression, or a pattern names no item in scope; carries `path`, the path's segments | none: which item was meant is not derivable from the name | [types](types.md) §10 |
| `E0103` | `argument-count-mismatch` | `callee`, `takes`, `given` | A call's argument count is not the count of parameters its callee takes; carries `callee`, `takes`, and `given` | none: which argument was added or left out is not derivable | [types](types.md) §3 |
| `E0132` | `effect-not-declared` | `effect`, `callee` | A body calls a function whose effects are not a subset of its own; carries `effect` and `callee`. The entry point is not exempt: a `main` that performs `io` and declares none is this code | add the effect to the signature | [model](model.md) §9, [files](files.md) §4 |
| `E0201` | `use-after-move` | — | A moved value is used again | insert `clone(…)` | [model](model.md) §2 |
| `E0202` | `partial-move` | — | A field is moved out of a value | clone the field | [model](model.md) §2 |
| `E0203` | `literal-out-of-range` | — | A literal does not fit the type its context gives it | none | [types](types.md) §7 |
| `E0204` | `ambiguous-generic` | — | A call's generic arguments are inferable from neither its arguments nor its expected type | write `::<…>` | [types](types.md) §8 |
| `E0205` | `slice-range` | — | A `slice_*` call's offsets are known to be out of range at check time | correct the offsets | [stdlib](stdlib.md) §2 |
| `E0206` | `use-while-borrowed` | `place`, `borrow` | A place is used while a live borrow of it does not permit that use — assigned, moved, or mutably borrowed under a shared borrow, or borrowed, read, assigned, or moved under an exclusive one; carries `place` and `borrow`, the live borrow's kind, `shared` or `exclusive` | none: which of the two accesses must end first, or move, is not derivable from either alone | [model](model.md) §3 R1–R3, R7 |
| `E0207` | `assignment-to-immutable` | `place` | An assignment's target is a place neither rooted in a `mut` binding nor reached through an exclusive borrow; carries `place` | none: a parameter binding has no `mut` to add, so a fix that writes one would not stop the code firing where the place is a parameter | [model](model.md) §6 |
| `E0208` | `reference-outlives-referent` | `place` | A reference is used after its referent has been dropped: a `let`-bound borrow that outlives the scope owning the place it borrows; carries `place`, the referent | none: shortening the reference's scope and lengthening the referent's are opposite edits, and nothing in the program says which was meant | [model](model.md) §3 R1, R5; §4 |
| `E0209` | `returned-reference-not-derived` | — | A function returns a reference whose lifetime neither a parameter nor program data supplies — the return type elides to none under §4's rules, or the reference the body returns points into neither a parameter nor program data | none: which parameter the return was meant to derive from is not derivable, and returning an owned value changes the function's type | [model](model.md) §3 R5; §4 |
| `E0301` | `recursive-type` | — | A declared type contains itself without `List`, `Map`, or a reference between | none | [types](types.md) §4 |
| `E0302` | `unhashable-key` | — | A `Map` key type is not structurally hashable | none | [types](types.md) §6 |
| `E0303` | `module-path-mismatch` | — | A file's `module` item does not equal its derived path | rewrite the declaration, or move the file where one is determined | [types](types.md) §10, [files](files.md) §2 |
| `E0304` | `private-item` | — | A name resolves to an item not visible from the referring module | add `pub`, when both are in one package | [types](types.md) §10 |
| `E0401` | `effect-in-contract` | `effect`, `callee` | A `requires` or `ensures` expression calls a function that declares an effect; carries `effect` and `callee` | none: removing the call removes the guarantee the clause states | [model](model.md) §10 |
| `E0402` | `contract-calls-checked-function` | `callee` | A `requires` or `ensures` expression calls a function from which checking a contract is reachable: the callee declares a `requires` or an `ensures`, or a function it calls does; carries `callee` | none: dropping the callee's contract and rewriting the clause so it does not call it are opposite repairs, and nothing in the clause says which was meant | [model](model.md) §10 |
| `E0412` | `unresolved-instruction-reference` | — | An `instruction` or `skill` names an item that does not exist | from the change record, when the referent can be identified | [contract](toolchain-api.md) §2.1 |
| `E0501` | `unknown-item` | — | A patch edits an ID no item in the package has | none | [contract](toolchain-api.md) §4 |
| `E0502` | `expectation-mismatch` | — | An edit's `expect` is not the digest the target item has now | none: the client retries from `current` | [contract](toolchain-api.md) §3 |
| `E0503` | `not-replaceable` | — | An edit replaces a part the item's kind does not have, or appends to one | none | [decision 0007](decisions/0007-a-patch-carries-canonical-subtrees.md) |
| `E0504` | `malformed-subtree` | — | A subtree is not the shape its part has: an unknown key, a missing one, or the wrong kind of value | none | [decision 0007](decisions/0007-a-patch-carries-canonical-subtrees.md) |
| `E0505` | `name-in-use` | — | An item's kind and name are already taken in its module — by an item that is not retired, for a `new` naming one or a `rename` asking for one; or by a built-in collection, which holds the type names `List` and `Map` in every module | none | [identity](identity.md) §3; [types](types.md) §2 |
| `E0506` | `module-has-no-tree` | — | An edit's target module could not be read into a tree, so no edit to it can be applied | none | [files](files.md) §5 |
| `E0507` | `item-still-referenced` | — | A `delete` names an item that another item in the package still resolves a reference to, in the state the patch produces | none: the repair is the referring items' edits, in the same patch | [contract](toolchain-api.md) §4, [decision 0010](decisions/0010-a-rename-and-a-deletion-are-edits-of-their-own.md) |
| `E0508` | `record-disagrees-with-tree` | `item`, `record`, `tree` | A live record names no item of its own: its `kind`, `module`, and `name` match no item, or match an item another live record names too; its span is a file's, `ids/<id>.id` from `0` to the record's length, so the diagnostic has no top-level `item`; carries `message.params` `item`, `record`, and `tree` (the items at the record's `kind`, `module`, and `name`, `[]` where none) | none: which of the record and the text is right is not derivable, and the two repairs are opposite — the item's rename, or the record's retirement and a new ID | [identity](identity.md) §4 |
| `W0001` | `no-evidence-for-public-item` | — | A `pub` item has neither doc text nor an `example` | add either | [syntax](syntax.md) R12 |

## 4. What every row fixes, and what a new code owes

A code is a promise in four parts, and a row that cannot fill all four is not ready:

1. **One condition.** A code fires in exactly one situation. Two conditions that read alike are two codes — and, since the same mistake must always produce the same message, one condition is one code across every codepath. A condition that can stand in more than one place is still one code: a name that resolves to nothing is `WARP-E0102` whether it stands in a type, a call, or a pattern, because the span says where it stood and two codes would give one mistake two messages. Two conditions that are both about names stay two codes: `E0102` is a name that resolves to nothing and `E0304` a name that resolves to an item the referring module may not see, and neither substitutes for the other. The borrow rules are the same case in the other direction: R2's write under a shared borrow and R3's read under an exclusive one are one situation — a place used while it is still lent — so they are one code, `WARP-E0206`, and its `borrow` parameter says which kind of borrow the use broke.
2. **A template name** that is unique to it and appears verbatim in `message.template`. Templates are kebab-case and named after the condition, not after the fix.
3. **Parameters** that the template needs, named as the contract names them (`effect`, `callee`, `path`, `offset`), never a rendered sentence.
4. **A fix, or a statement of why none can be guaranteed.** Contract §6 requires that applying a fix makes the diagnostic stop firing. A fix that cannot promise that is not offered, and the row says so rather than leaving the column blank. The eight `0xxx` codes all answer "none" for one reason: a fix addresses an item's text, and a file that failed before it became items has none ([decision 0005](decisions/0005-a-span-names-an-item-or-a-file.md)).

## 5. Adding a code

- Its own issue, titled with its type, describing the condition and giving the smallest program that produces it.
- The number comes from its class's next free slot. Numbers are never chosen for readability; a gap is normal.
- If it is an error that a warning becomes, the digits are kept and only the letter changes.
- The row lands in this table in the same PR as the behavior that first raises it, and the per-code page (§6) is written then too. Where the unit that must refuse a program is blocked on the absence of a code, the code, its row, and the sentence that names it in the governing document land first, and the case and the page land with the behavior that first raises it.

## 6. Per-code pages

Contract §6 puts a URL in every diagnostic: `https://github.com/warp-lang/warp/blob/main/docs/diagnostics/WARP-E0132.md`. Those pages do not exist yet, and every diagnostic emitted today would carry a broken link.

- A page exists for every code in §3, before the code is shipped by any implementation.
- A page holds: the condition, a minimal program that triggers it, the diagnostic object it produces, and — when a fix is offered — the program after the fix. That is the same information a corpus case holds, which is why the two land together ([corpus.md](corpus.md) §7).
- The page is generated from the corpus case where one exists, so a page cannot drift from the behavior it documents. Until generation exists, the page is written by hand in the PR that adds the code and regenerated once the compiler can write it.

## 7. Not catalogued yet

- **Warnings beyond `W0001`.** Over-declaring an effect, unused locals, and unreachable `match` arms are candidates and each needs the issue that says what it is for. A warning nobody acts on is a diagnostic that trains agents to ignore the field.
- **Runtime failures.** Overflow, a missing key, a violated contract, and stack exhaustion abort ([model.md](model.md) §8); they are not diagnostics, because they are outcomes rather than findings, and the contract's transport carries findings.
- **The contract's own errors** — a malformed request, a version mismatch — are protocol failures with exit codes (§9 of the contract), not `WARP-` codes.
