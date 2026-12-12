# 0024. A representation digest covers the declarations its type reaches

**Status:** proposed for review. Closes [#247](https://github.com/warp-lang/warp/issues/247). What it decides is the preimage of a type's **representation digest**: which keys of a `type` or an `error` node are hashed, in what serialization, and what makes a declaration that contains itself through `List`, `Map`, or a reference terminate ([types.md](../types.md) §4). [identity.md](../identity.md) §7 named the parts — "its fields and variants but not its name" — and [grammar.md](../grammar.md) §7 defines canonical bytes for the tree's nodes and for nothing else, so two faithful readings of one sentence hashed two different strings: for `type Header { magic: U32 }` the issue records `sha256:141d1244…` and `sha256:6f6a4218…`. It hashes one string now, and the digest is `sha256:b5c28b42…`.

Moves no contract version: it stays `4.0.0`. No object in [toolchain-api.md](../toolchain-api.md) gains, loses, or retypes a field — no such object carries a representation digest, and §5's cache key already says a key is "the item's own digest plus the digests of the interfaces it depends on". Moves no language version: `VERSION` stays `0.1.0`, no `.warp` file becomes valid or invalid, and `type Node { next: List<Node> }` was legal before this record and after it ([types.md](../types.md) §4, [#241](https://github.com/warp-lang/warp/issues/241)). Moves no digest: nothing computes one. [warpboot#93](https://github.com/warp-lang/warpboot/issues/93) stopped here rather than guess, and its comment records that `src/identity.rs` holds `id`, `item_digest`, `revision` and nothing else, so no item digest, no revision, and no ID moves — and no corpus case moves, because a case pins printed text and expected diagnostics and holds no digest ([corpus.md](../corpus.md) §3). Adds no code and retires none, and changes when no code fires.

## The question

[identity.md](../identity.md) §7 says an interface digest substitutes for every declared type named in a signature "that type's representation digest — the digest of its fields and variants, recursively", and that a representation digest "covers its fields and variants but not its name". [grammar.md](../grammar.md) §7's tables have no `representation` node, and its closing paragraph says only that identity.md "hashes exactly these bytes" — so the sentence names the parts and never writes the bytes. The issue priced the two readings: `{"fields": …, "variants": …}` hashes to `sha256:141d1244…`, and the `type` node's own keys with `kind` kept hash to `sha256:6f6a4218…`.

Three things are open, and the third is not a spelling question.

1. **Which keys are in the preimage**, in what order, and where `kind` stands.
2. **Recursion.** "Recursively" has no base case. `type Node { next: List<Node> }` is legal because a `List` owns heap storage, so unfolding the field's element type reaches `Node` again and never stops.
3. **What the digest is closed over.** §7's key is `(item digest, sorted interface digests of every item and type the item names directly, checker version)`, and the second component is **direct** only. A caller of `parse_header` has `parse_header`'s interface digest in its key and nothing deeper. So the caller's bytes must already contain everything the caller's check can come to depend on, however far below the signature it is reached.

## Decision

**A representation digest is the SHA-256 of the type's own declaration together with every declaration it reaches, written as one canonical JSON object.**

```
representation(T) = sha256: | hex(SHA-256(utf8(canonical JSON of the object below)))

{"kind":"representation","types":[ …one entry per reachable declaration… ]}
```

- **`types` holds `T` and every declared type reachable from `T`** — through a field's type, a variant's fields, a type argument, a reference's referent, a union's arm, a tuple's member, or a function type's parameter or return type — each exactly once, sorted by `path` in byte order, segment by segment, a path that is a prefix of another before it.
- **An entry is §7's own node for that declaration, restricted to the two parts [decision 0007](0007-a-patch-carries-canonical-subtrees.md) calls its `signature` and its `body`.** For a `type` that is `public`, `type_params`, `fields`, `variants`; for an `error`, `public`, `fields`. `kind` comes first, as §7 writes it, and the declaration's `name` is replaced in place by `path`, its module path as an array of segments. No documentation key appears anywhere in an entry — `examples`, `doc`, `remark`, `close_remark`, at any depth — so a field's trailing remark is not part of the digest and a `type` or an `error` holds no block, where `value_remark` could occur.
- **Every `named` type inside an entry is written exactly as §7 writes it, with its `path` resolved.** `Span` written inside module `header` and `header::Span` written anywhere are one node, `["header","Span"]`. A name that resolves to a type parameter, to the built-in `List` or `Map` ([types.md](../types.md) §2), or to no item at all is left as the tree has it: none of the three is a declaration, so none is reached and none is an entry.
- **The digest is `sha256:` followed by the lowercase hex of the hash**, the form §5 gives an item's digest and §6 the revision.
- **Recursion costs nothing, because `types` is a set and not an unfolding.** `type Node { next: List<Node> }` reaches `Node`, writes it once, and stops; the base case §7 left unstated is that a package has finitely many declarations. There is no depth limit, no cycle marker, and no traversal order to reproduce: the entries are sorted by path, and an entry is a function of one declaration alone.
- **A declaration `std` holds is in the set like any other**, read from the commit [types.md](../types.md) §10 pins ([decision 0016](0016-std-is-one-file-in-the-pin.md)).

### The rule in [identity.md](../identity.md)'s words

`RD(T)` is `sha256:` + hex of the canonical JSON of `{"kind":"representation","types":[…]}`. Every object in it is written by [grammar.md](../grammar.md) §7's serialization — UTF-8, no whitespace, keys in the order that section lists, strings escaped its way — because §7's closing paragraph says those bytes decide every digest the contract mentions. The object is not a node of the tree: no `.warp` file contains it, the printer has no rule for it, and a patch carries no such subtree.

**Worked example, and the issue's example.** Module `header`, one declaration:

```warp
type Header {
    magic: U32
}
```

The preimage is 186 bytes and hashes to `sha256:b5c28b4283a38c372293783ecc5a505c81c8a6cf4029e65789c10f8870673c98`:

```json
{"kind":"representation","types":[{"kind":"type","path":["header","Header"],"public":false,"type_params":[],"fields":[{"name":"magic","ty":{"kind":"prim","name":"U32"}}],"variants":[]}]}
```

Neither of the issue's two readings survives: `sha256:141d1244…` was the `body` node alone, which has no `type_params` and no `public` (see the alternatives below), and `sha256:6f6a4218…` was a `type` node with `public`, `name`, and the four documentation keys dropped by a rule nothing states.

**A recursive declaration terminates.** Module `list`:

```warp
type Node {
    next: List<Node>
}
```

```json
{"kind":"representation","types":[{"kind":"type","path":["list","Node"],"public":false,"type_params":[],"fields":[{"name":"next","ty":{"kind":"named","path":["List"],"args":[{"kind":"named","path":["list","Node"],"args":[]}]}}],"variants":[]}]}
```

That is `sha256:e04cbe88c9d2cbba52c1369f4b827400b65fbd92f007f34c9dec5dc7c50b6d78`. `Node` appears twice in the preimage and its entry appears once: the field writes the path, the set writes the shape, and there is nothing to cut.

**A change below the type moves it.** Module `header`:

```warp
type Span {
    from: U32
    to: U32
}

type Header {
    span: Span
}
```

`RD(Header)` is `sha256:aa1d8ed734998bab411f914a28ce50cab2ac3e63e1f503ecae3fe40d48e4756e`, over both declarations:

```json
{"kind":"representation","types":[{"kind":"type","path":["header","Header"],"public":false,"type_params":[],"fields":[{"name":"span","ty":{"kind":"named","path":["header","Span"],"args":[]}}],"variants":[]},{"kind":"type","path":["header","Span"],"public":false,"type_params":[],"fields":[{"name":"from","ty":{"kind":"prim","name":"U32"}},{"name":"to","ty":{"kind":"prim","name":"U32"}}],"variants":[]}]}
```

Rename `Span`'s field `from` to `start`, touching nothing in `Header`, and `RD(Header)` becomes `sha256:28410b6e04ee9a8f55f910a1474dbd56b27d8554a4f993ddff4b4a6433715661`. The `Header` entry is byte-identical in the two preimages; the `Span` entry is what changed:

```json
{"kind":"representation","types":[{"kind":"type","path":["header","Header"],"public":false,"type_params":[],"fields":[{"name":"span","ty":{"kind":"named","path":["header","Span"],"args":[]}}],"variants":[]},{"kind":"type","path":["header","Span"],"public":false,"type_params":[],"fields":[{"name":"start","ty":{"kind":"prim","name":"U32"}},{"name":"to","ty":{"kind":"prim","name":"U32"}}],"variants":[]}]}
```

`RD(Span)` is a third object, because a representation digest is of a declaration and its reachable set and not of a whole package. It is one entry and 231 bytes, and it hashes to `sha256:032cefc377a6cf0b34ac8e2f367ae002b00a50b5fae95c5ea99652e411a7d78e`:

```json
{"kind":"representation","types":[{"kind":"type","path":["header","Span"],"public":false,"type_params":[],"fields":[{"name":"from","ty":{"kind":"prim","name":"U32"}},{"name":"to","ty":{"kind":"prim","name":"U32"}}],"variants":[]}]}
```

## Why

- **It is [grammar.md](../grammar.md) §7's writer, twice over.** An entry is a §7 node with `name` written as `path` and the documentation keys left out; a nested `named` is a §7 node with its path resolved. Interpretation: the writer needs a key filter, a name-and-path swap at the top of each entry, and resolution of the paths it already resolves to raise `E0102` — and no second JSON writer, no second escaping rule, no second key order. That is the property [decision 0011](0011-the-digest-covers-the-whole-node.md) bought when it refused to hash "the item minus a key": two implementations of this rule differ only if one of them has a bug, not because they read one sentence two ways.
- **`signature` ∪ `body` is [decision 0007](0007-a-patch-carries-canonical-subtrees.md)'s own partition, not a list invented here.** §7's five parts are `item`, `signature`, `body`, `docs`, and `examples`. A representation is everything a user of the type can come to know and nothing a reader merely reads: not the docs and not the examples, which §7 also excludes from every interface, so editing a comment or an example rechecks nobody.
- **The set is what makes the key sound, and the key is why there is a digest at all.** §7's key names only what an item names **directly**, so a dependent's answer cannot be repaired by asking a second question: whatever a caller of `parse_header` can reach through `Header` has to be in `parse_header`'s interface digest already. Take `type Header { span: Span }` and rename `Span.from` to `start`. A caller that wrote `header.span.from` is now wrong — `WARP-E0102 unresolved-name` at the field — and under a preimage that stood `Span`'s name where its shape belongs, `Header`'s digest would not move, `parse_header`'s interface digest would not move, and the caller's key would not move: a cache hit serving a green answer over code the language rejects. That is the failure [#248](https://github.com/warp-lang/warp/issues/248) names for erasing a type argument, reached through a field instead of through an argument.
- **A path is what makes it nominal, and nominal is what the language is.** [types.md](../types.md) §4: "Two types with identical fields are different types." `type Meters { value: F64 }` and `type Feet { value: F64 }` have the same shape, and a digest that wrote only that shape could not tell a signature taking `Meters` from one taking `Feet`, so a change between them would keep the callee's digest and the caller would never be rechecked.
- **Termination is a property of the encoding, not a limit on it.** Every total rule the issue priced either truncated the unfolding or stood a name at the cycle, and both make the digest a function of *where in a traversal* the type was reached. A set has neither problem: two runs, two implementations, and two starting points inside the same strongly connected component produce the same bytes.
- **The digest is a function of the tree and the pin, never of the registry.** No item ID, no record, and no `ids/` file is read, so a clone, a build machine, and a check on a hand-edited tree that has never registered anything all compute the same number.

## The alternatives that lost

- **The `body` node alone ([0007](0007-a-patch-carries-canonical-subtrees.md)'s shape: `{"fields": …, "variants": …}`).** This is the issue's first reading, `sha256:141d1244…`, and it is the cheapest rule on the table: an existing node, hashed with no filter at all. It loses two things a user must know. `type_params` is not in it, so `type Pair<A> { first: A }` and `type Pair<A, B> { first: A }` digest alike and a change to a type's arity would leave every user's key where it was — a `Pair<U32, U32>` would keep checking against a declaration that now takes one. And `public` is not in it either, so a type made private would leave a user in another module with a cached green and no `WARP-E0304 private-item`. Both are keys of §7's node and both are things a user's check reads; a rule that drops them needs a second list of what a user is allowed to know.
- **A reference to a declared type contributes its path and no shape.** This is the reading that recursion "costs nothing" by never descending — the digest is over the declaration's own shape and a nested type is a name. It terminates for every program §4 accepts and needs no cycle rule at all, and it is unsound in exactly the case above: `Header { span: Span }` would not move when `Span`'s fields changed, and a caller reading `span.from` would be answered from a cache that predates the rename. It does not even buy the rename promise it is reached for, because the path it writes is the name, so a rename moves it anyway. It is one word shorter than the rule above and one whole failure wider.
- **A depth limit.** Unfold to `N` levels and stop. `N` is a number two implementations have to agree on, it is a number no sentence of the specification produces, and a change deeper than `N` is invisible — the same unsoundness as the previous alternative, at a depth nobody can see in the source.
- **A cycle marker: stand the type's name where it would recur.** This is total and it terminates, and it makes the digest *path-dependent*: the bytes for `C` reached inside `A` differ from the bytes for `C` reached as a root, because the set of types above it differs. Two implementers then disagree on well-formed input without either being careless — one inlines a nested type's own digest where the other cuts positionally — and that is the one thing a shared cache key may not do.
- **Unfold with each named type's own digest inlined.** It has no solution, so it is not an alternative so much as the shape the problem cannot take: if `RD(A)` contains `RD(B)` and `RD(B)` contains `RD(A)`, no pair of finite strings satisfies both. A digest of a cycle has to be a digest of a finite object, which is what choosing a set is for.
- **Use the item ID where a name would go, so a rename costs nobody a check.** An ID survives a rename ([identity.md](../identity.md) §2), so `{id, digest, args}` would be rename-stable and nominal at once. It loses on availability and on what a digest is: `std/` ships no `ids/` — this repository holds no `.id` file at all — so a signature naming `std::IoError` could not be digested, and every digest would become a function of registry state rather than of the tree and the pin.

## What would reverse this

- **A key that closed over reachability.** If §7's second component were "the interface digests of every item and type the item reaches, transitively" rather than the ones it names **directly**, a shallow representation — the declaration's own node minus its name and docs, with every nested type written as a path — would be sound again, and it would be a tenth of the bytes and none of the traversal. That is a change to the key formula, it moves every key that exists, and it is a different decision about the cache rather than a clarification of this one.
- **A measurement.** If hashing the reachable set dominated `check` on a package of warpc's size, the rule could keep its shape and its soundness and lose its cost: an entry is a function of one declaration, so a client may memoize each entry's bytes and re-hash only the array. Nothing measures this today, because nothing computes a digest yet.
- **A language without nominal types.** [types.md](../types.md) §4 makes types nominal and says so in one line. If identity were structural, `Meters` and `Feet` would be one type and the paths in an entry could go; the digest would then be a function of shapes, and this record would be about hashing a tree.

## What this does not decide

- **The interface digest, and what stands in a signature where a declared type is named.** [#248](https://github.com/warp-lang/warp/issues/248) decides that, and its record is the next number in this series; this one fixes the value such a substitution carries.
- **Whether a representation digest is invariant under renaming a type parameter.** It is not: `type_params` and the `named` nodes that write `A` carry the parameter's spelling, so renaming `A` to `T` moves the digest. Alpha-normalizing would mean writing a bound parameter as its position, in `type_params` and at every use, which is a substitution form of its own; it over-invalidates today and it is not observable in any implementation yet.
- **Which digest a *type* contributes to the second component of a key.** [#246](https://github.com/warp-lang/warp/issues/246) asks it, and this record is independent of the answer: the bytes above hold whether a type enters a key by its representation digest or by its interface digest. It is worth saying plainly that the answer cannot be a digest with no shape in it — a type's `signature` is `public`, `name`, `type_params` ([0007](0007-a-patch-carries-canonical-subtrees.md)), so an answer built from it alone would leave a type's own check keyed by nothing that moves when one of its fields moves.
- **Whether a `rename` should be refused while references to the old path stand.** A `delete` is, with `WARP-E0507 item-still-referenced`; a `rename` is not, so a lone rename is accepted and leaves every item that wrote the old path naming nothing until `check` reports `E0102` for each ([decision 0010](0010-a-rename-and-a-deletion-are-edits-of-their-own.md), [diagnostics.md](../diagnostics.md) §3). That is what makes a rename's cost, below, the set of items it breaks. Filed as its own question rather than settled here.
- **The contract version and the language version.** Both stay where they are; see the status line.
- **Whether a `type` and an `error` of the same shape should digest alike.** They do not: `kind` is first in an entry, and [decision 0002](0002-error-cases-in-the-return-type.md) makes them two declarations of a nominal type.

## What this binds

- **[identity.md](../identity.md) §7**: the representation-digest bullet is replaced by the rule and its reasoning, and the cycle rule is stated where the recursion is. The section keeps its promise that the digest excludes a type's own name — an entry has no `name` key — and loses the claim that a rename costs no user a check (see below).
- **[#248](https://github.com/warp-lang/warp/issues/248)'s record**: the substituted form carries this digest as its `digest` value, and this record says nothing about that form's other keys.
- **`warpboot` [#93](https://github.com/warp-lang/warpboot/issues/93), [#94](https://github.com/warp-lang/warpboot/issues/94)**: `src/identity/representation.rs` or its like, over the existing `src/canonical.rs` writer, with the three tests the issue asks for — a field added to `Header` moves `RD(Header)` and a caller's interface digest, a body edit moves neither, and `type Node { next: List<Node> }` terminates with one entry.
- **No corpus case.** A digest is not observable in a case: it pins the printed form and the expected diagnostics ([corpus.md](../corpus.md) §3). The recursive declaration is already legal under [types.md](../types.md) §4 and is [#241](https://github.com/warp-lang/warp/issues/241)'s case, which lands with the type checker.

## Consequences

- **`type Header { magic: U32 }` has one representation digest**, `sha256:b5c28b42…`, and `type Node { next: List<Node> }` has one, `sha256:e04cbe88…`. Two implementations can now be compared on the number rather than on their reading of a sentence.
- **A field change anywhere below a type rechecks everyone above it.** That is the soundness §7 promised and could not previously be checked; it is also the widest invalidation in the design, and it is why the set has to be sorted and each entry independent — the cost is recomputed bytes, never a different answer.
- **Renaming a declared type is not free.** An entry carries the type's path and every reference inside the set carries it too, so a rename moves the digest of the renamed type, of every declaration above it, and of every signature that names any of them. [identity.md](../identity.md) §7's "a rename costs the type its own check entry and no user's" cannot hold and is corrected: an item that writes a path is an item a rename breaks, `check` will report `E0102` for it, and its cached answer must not survive.
- **Two declarations in one strongly connected component share a representation digest**, because the reachable set is the same set. A change to either rechecks the users of both: the price of a digest that is a property of a graph rather than of a path.
- **`warpboot` gains one computation and no new writer.** The bytes are its writer's bytes with a key filter and a resolved path; the only new code is the walk that collects the reachable declarations and sorts them.
