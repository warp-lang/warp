# 0025. A substituted type keeps its path and its arguments

**Status:** proposed for review. Closes [#248](https://github.com/warp-lang/warp/issues/248). What it decides is the bytes of the **substituted form** an interface digest is built from: [identity.md](../identity.md) §7 substitutes "for every declared type named in it, that type's representation digest", and [grammar.md](../grammar.md) §7's tables have no node that carries a digest, so a substituted signature is an object that is not a tree and no paragraph wrote its bytes. The difference is observable before it is anything else — `sha256:…` and the 64 hex digits alone hash differently — and two readings of the sentence are not a spelling choice but a soundness one: if the whole `named` node is replaced, `Pair<U32>` and `Pair<String>` stand as one digest, and a callee that swaps one for the other keeps its interface digest while a caller passing the old instantiation is never rechecked.

This record supersedes the size of the change and nothing else: it moves no contract version (`4.0.0` stays — no object in [toolchain-api.md](../toolchain-api.md) is retyped, and §5's cache key already refers to a digest), moves no language version (`VERSION` stays `0.1.0` — no `.warp` file becomes valid or invalid), moves no digest (nothing computes one; [warpboot#93](https://github.com/warp-lang/warpboot/issues/93) stopped on [#247](https://github.com/warp-lang/warp/issues/247) and [#248](https://github.com/warp-lang/warp/issues/248) rather than guess, and its comment records that `src/identity.rs` holds `id`, `item_digest`, `revision` and nothing else), adds no code, retires none, changes when no code fires, and changes no corpus case ([corpus.md](../corpus.md) §3 — a case pins printed text and expected diagnostics and holds no digest).

It depends on [decision 0024](0024-a-representation-digest-covers-the-declarations-it-reaches.md), which fixes the digest this form carries. Merged alone, the form below would name a value the specification does not yet define, so the two land in order.

## The question

[identity.md](../identity.md) §7's first bullet is one sentence:

> An interface digest is the SHA-256 of the canonical bytes of that signature **after substituting, for every declared type named in it, that type's representation digest** — the digest of its fields and variants, recursively.

Read literally, "substituting X with Y" replaces the whole `named` node with a digest string. [grammar.md](../grammar.md) §7 writes a named type as `{"kind": "named", "path": […], "args": […]}`, so that reading erases `args`, and `Pair<U32>` and `Pair<String>` become the same bytes — the failure the issue states.

Three further things the sentence does not say, and each has more than one answer:

- **Is the whole object replaced, or only its head?** If only the head, what stands beside the arguments?
- **How do two spellings of one type become one form?** `IoError` written inside module `std` and `std::IoError` written anywhere name one declaration ([types.md](../types.md) §10), so a form that wrote the written spelling would give one type two digests.
- **What happens inside a node that is not the substitution's own position** — `List<Header>`, `Map<String, Header>`, `&Header`, `Header | BadMagic`, `(Header, U32)`, `fn(&Bytes) -> Header`? `List<Header>` names `Header` inside a `List`, so whichever node is replaced, the enclosing `named` node's `args` holds something §7's `named` row cannot write.

## Decision

**The substituted form replaces the head of a `named` node and keeps its arguments.**

```json
{"kind":"representation_ref","path":["header","Header"],"digest":"sha256:b5c28b42…","args":[]}
```

- **`kind` is first and is `representation_ref`**, which is no node's name in [grammar.md](../grammar.md) §7's tables. The object is not a tree node — no `.warp` file contains it, the printer has no rule for it, and no patch carries it — and a `kind` that no table lists is what says so to a reader: a client that looks it up fails loudly instead of mistaking it for a `prim` or a `named`.
- **`path` is the resolved declaration's module path**, as an array of segments: `["header","Header"]`. `Header` written inside module `header` and `header::Header` written anywhere are the same declaration and therefore the same bytes, and so are `IoError` written inside `std` and `std::IoError` written elsewhere.
- **`digest` is that declaration's representation digest**, the value [decision 0024](0024-a-representation-digest-covers-the-declarations-it-reaches.md) defines, written in full as `sha256:` followed by lowercase hex.
- **`args` is the arguments the source wrote**, in source order, each substituted by this same rule, and `[]` when none is written. They are not normalized, not β-reduced into the declaration's fields, and not dropped: `Pair<U32>` and `Pair<String>` differ here and nowhere else.
- **Every key is always present**, the rule §7 states for the tree's nodes, and in the order above. An implementation that writes `digest` before `path` has written a different digest for the same program, which is the class of disagreement this record exists to remove.

**The interface digest's preimage is the item's `signature` node, substituted throughout, hashed as `sha256:` plus the lowercase hex of the SHA-256 of its UTF-8 bytes.** The node is [decision 0007](0007-a-patch-carries-canonical-subtrees.md)'s `signature` for the item's kind, `kind` first as §7 writes a node, keys in §7's order: `fn` → `public`, `name`, `type_params`, `params`, `returns`, `effects`, `requires`, `ensures`; `primitive` → the same without the two contract clauses; `const` → `public`, `name`, `ty`; `type` → `public`, `name`, `type_params`; `error` → `public`, `name`; `instruction` and `skill` → `name`, `for`. Every key of the node is present, as §7 requires of every node.

- **A `named` node that resolves to no declaration is written as the tree has it**, with only its `args` substituted. A type parameter is one of those — `Pair<A>`'s `A` is not a declaration — and so are the built-in `List` and `Map` ([types.md](../types.md) §2), and so is a name that resolves to no item at all, which is `WARP-E0102 unresolved-name` and is the check's report to make rather than the digest's.
- **No normalization of a declaration's own type parameters takes place.** The digest carries the declaration with its parameters unexpanded, and the arguments at the use site say which instantiation this is. That is what makes the substitution a rule with no second algorithm in it: `Pair<A>`'s digest is one string, and `Pair<U32>` is that string beside `U32`.

### Where a substitution stands

| Written | Substituted bytes |
| --- | --- |
| `Header` | `{"kind":"representation_ref","path":["header","Header"],"digest":"sha256:b5c28b42…","args":[]}` |
| `List<Header>` | `{"kind":"named","path":["List"],"args":[{"kind":"representation_ref","path":["header","Header"],"digest":"sha256:b5c28b42…","args":[]}]}` |
| `Map<String, Header>` | `{"kind":"named","path":["Map"],"args":[{"kind":"prim","name":"String"},{"kind":"representation_ref","path":["header","Header"],"digest":"sha256:b5c28b42…","args":[]}]}` |
| `&Header` | `{"kind":"ref","lifetime":null,"ty":{"kind":"representation_ref", … }}` |
| `&'a mut Header` | `{"kind":"ref_mut","lifetime":"'a","ty":{"kind":"representation_ref", … }}` |
| `Header \| BadMagic` | `{"kind":"union","arms":[{"kind":"representation_ref", … Header …},{"kind":"representation_ref", … BadMagic …}]}` |
| `(Header, U32)` | `{"kind":"tuple","items":[{"kind":"representation_ref", … },{"kind":"prim","name":"U32"}]}` |
| `fn(&Bytes) -> Header` | `{"kind":"fn","params":[{"kind":"ref","lifetime":null,"ty":{"kind":"prim","name":"Bytes"}}],"returns":{"kind":"representation_ref", … }}` |
| `()` | `{"kind":"unit"}` |

`List` and `Map` are not declarations, so they stay `named` and their arguments are substituted where they stand. A reference, a union, a tuple, and a function type are not substitutions at all: they are §7's nodes with the substitution applied where a declared type is named inside them. Nothing else in the tree changes.

### Worked example, and the distinction the issue asks for

Module `header`:

```warp
type Header {
    magic: U32
}

error BadMagic {
    got: U32
}

pub fn parse_header(bytes: &Bytes) -> Header | BadMagic {
    if bytes.len < 4 {
        return error BadMagic { got: bytes.len }
    }
    Header { magic: 0 }
}
```

The signature preimage is 548 bytes and hashes to `sha256:b3110a4c0c3ca140a4255cc76833a5110218a2cfb69ee2541d61980f87239d75`:

```json
{"kind":"fn","public":true,"name":"parse_header","type_params":[],"params":[{"name":"bytes","ty":{"kind":"ref","lifetime":null,"ty":{"kind":"prim","name":"Bytes"}}}],"returns":{"kind":"union","arms":[{"kind":"representation_ref","path":["header","Header"],"digest":"sha256:b5c28b4283a38c372293783ecc5a505c81c8a6cf4029e65789c10f8870673c98","args":[]},{"kind":"representation_ref","path":["header","BadMagic"],"digest":"sha256:08465992524da7390563383c629980f29b46fb13e7042e87356577c46d7f6f6d","args":[]}]},"effects":[],"requires":null,"ensures":null}
```

The body is not in it, and neither are the two doc lines: changing either moves no caller.

**The two instantiations the issue names.** Module `token` declares `type Pair<A> { first: A, second: A }`, whose representation digest is `sha256:9d580b85d952c56485ad67a713e72700ae5d7a446946619d247f2d19a714ffb2`. Two functions that differ in nothing but one argument:

```warp
fn f(a: Pair<U32>) -> U32 { 0 }
fn f(a: Pair<String>) -> U32 { 0 }
```

Their signature preimages differ in one token, and in nothing else. `fn f(a: Pair<U32>) -> U32` is 343 bytes and hashes to `sha256:ae21452a6a4f9fcade33f0b00f2bd8b69d22d65663d69fbf9f9dbcd654f87390`:

```json
{"kind":"fn","public":false,"name":"f","type_params":[],"params":[{"name":"a","ty":{"kind":"representation_ref","path":["token","Pair"],"digest":"sha256:9d580b85d952c56485ad67a713e72700ae5d7a446946619d247f2d19a714ffb2","args":[{"kind":"prim","name":"U32"}]}}],"returns":{"kind":"prim","name":"U32"},"effects":[],"requires":null,"ensures":null}
```

`fn f(a: Pair<String>) -> U32` is 346 bytes and hashes to `sha256:8a177f9757345e49d9b32758265bd0ad489ece8cb01bd6a23b208862074c961e`:

```json
{"kind":"fn","public":false,"name":"f","type_params":[],"params":[{"name":"a","ty":{"kind":"representation_ref","path":["token","Pair"],"digest":"sha256:9d580b85d952c56485ad67a713e72700ae5d7a446946619d247f2d19a714ffb2","args":[{"kind":"prim","name":"String"}]}}],"returns":{"kind":"prim","name":"U32"},"effects":[],"requires":null,"ensures":null}
```

The `digest` and the `path` are identical in both, and `args` is what carries the instantiation. That is the property the issue asks for, and it holds while both functions are named `f`, so nothing but the argument distinguishes them.

## Why

- **Only replacing the head is what keeps the two instantiations apart, and there is no way to keep them any other way.** The literal reading is one string shorter and erases the only place the instantiation can be written. An interface digest with `Pair<U32>` and `Pair<String>` standing as one value is a cache that answers `E0101 type-mismatch` with a green, which is worse than no cache: it is a wrong answer that looks like a decision.
- **The path is what keeps two types with one shape apart.** [types.md](../types.md) §4: "Types are nominal. Two types with identical fields are different types." `type Meters { value: F64 }` and `type Feet { value: F64 }` have one shape and one representation digest, so a form that wrote the digest alone would give `fn run(d: Meters)` and `fn run(d: Feet)` the same bytes, and a callee that changed one to the other would keep its interface digest while every caller's argument became an `E0101` nobody rechecks. The path is what the language says a type's identity is (§4: "the module path plus the name"), so the digest carries what the language names.
- **The path is also what makes two spellings one form, which a bare name cannot do.** `IoError` and `std::IoError` are one declaration ([types.md](../types.md) §10), and resolving first is the only way to write one form for it; a form carrying the written name would give one type two digests, depending on which file you stood in when you wrote the signature.
- **Keeping `args` as written is the only rule with no second algorithm in it.** β-reducing the arguments into the declaration's fields would mean substituting types for parameters, and `type T<A> { next: List<T<A>> }` — legal, §4's indirection — has no finite normal form, so the normalizer would need a cycle rule of its own, a bound on it, and a fixed point for nested generics that costs exponential bytes. Writing the arguments where the source wrote them is total, cheap, and the same in both implementations.
- **The digest and the arguments do different jobs and both are needed.** The digest says what the declaration is — its own fields, and everything reachable from them ([decision 0024](0024-a-representation-digest-covers-the-declarations-it-reaches.md)) — with its parameters unexpanded. The arguments say which instantiation the signature means. Dropping either one loses something a caller's check depends on, and there is no third place in the form to put it.
- **`name` is in the interface preimage for the same reason the path is in the substituted form.** A dependent's check key holds the *callee's* interface digest (§7's key, [toolchain-api.md](../toolchain-api.md) §5), so a renamed callee must move its dependents' keys: after the rename the callee's text names something else and nothing else has changed, so if the name were absent from the interface digest the dependent would keep a cached answer for a call that no longer resolves. [decision 0007](0007-a-patch-carries-canonical-subtrees.md)'s `signature` list carries `name` for every kind, and this record uses that list as it stands.
- **The form is written once, so the two candidate digests in the issue become one.** `sha256:96305c6b…` against `sha256:8b95ab59…` is the difference between writing the printable digest and writing the 64 hex digits. `digest`'s value is the whole string — `sha256:` and hex — so there is exactly one spelling of it, and it is the spelling §5 of identity.md already uses for an item's digest.
- **One rule, applied wherever a type stands.** The mechanism is "replace the head of a `named` that resolves to a declaration, keep the arguments, recurse into them"; the table above is that one rule drawn out at every position a type can occupy, not six rules. `List`, `Map`, a type parameter, and an unresolved name are named nodes that resolve to no declaration, so the rule leaves them alone, and a `List<Header>` is a `List` node whose one argument was substituted.

## The alternatives that lost

- **Replace the whole `named` node with the digest string** — the literal reading of §7's sentence, and the shortest possible preimage. `Pair<U32>` and `Pair<String>` then hash alike, and the issue's failure follows: a callee's signature changes and no caller is rechecked. It also makes `List<Header>` unwritable, because the `List` node's `args` would hold a bare string where §7's `named` row says a type goes.
- **The head as a digest with the arguments, and no path** — `{"digest": …, "args": […]}`. This is one key shorter and it is the alternative [decision 0024](0024-a-representation-digest-covers-the-declarations-it-reaches.md) already priced from the other end: `Meters` and `Feet` collapse, and a callee that substitutes one for the other keeps its interface digest. It also leaves the two-spellings question open, because nothing in the form says which declaration was meant.
- **The head as a path with the arguments, and no digest.** This writes the smallest form and leaves the cache unsound in the way 0024 was written to remove: a field change in `Header` would not move `parse_header`'s interface digest, and every caller keeps its green.
- **β-reduce the arguments into the declaration and digest the result.** No finite form for a recursive generic (above), exponential bytes for nested generics (`Pair<Pair<Pair<…>>>`), and two normalizers that disagree on how to name a bound parameter produce two digests for one program.
- **Write the declared type's item digest instead of its representation digest.** An item digest covers the whole node ([identity.md](../identity.md) §5, [decision 0011](0011-the-digest-covers-the-whole-node.md)) — body, examples, and doc text included — so a body edit in `Header` would invalidate every caller of `parse_header`, which is exactly the invalidation the interface digest exists to prevent.
- **Write the type's written `name` beside the digest.** `IoError` and `std::IoError` then hash differently, and a signature's bytes depend on the file it was written in rather than on what it names. The issuer's own question — "how `std::IoError` and `IoError` become one form" — is answered only by resolving first.
- **Write the representation object itself where a type is named**, with no digest. Every occurrence of a widely used type would carry its whole reachable set, so a signature's preimage grows with the product of its depths, and the digest 0024 defines would have no reader.

## What would reverse this

- **A nominal token that survives a rename and exists everywhere.** The head is a path because a path is the only nominal identity the language has that is also written in the tree. If a type carried an identifier that survived a rename and a move ([identity.md](../identity.md) §2) and every package had one — including the pinned `std`, which ships no `ids/` today — the head could be `{id, digest, args}` and a rename would cost no caller a check. Nothing supplies that today, and a digest built on it would be a function of registry state rather than of the tree and the pin.
- **A check key that closed over reachability.** If §7's second component were the interface digests of every item and type an item *reaches* rather than the ones it names **directly**, the substituted form could drop `digest` and keep `{path, args}`; a field change would then move the reachable type's own entry instead of every signature above it. That is a larger change than this record and it moves every key that will ever exist; [decision 0024](0024-a-representation-digest-covers-the-declarations-it-reaches.md) prices it as its own alternative.
- **A language that let one module see another's type without writing its path.** Every argument above for the path starts from [types.md](../types.md) §10 — no `use`, no re-export, a name written by its full path. If an import existed, a type could be named by something stable across a move, and the identity in the form would be that.

## What this does not decide

- **The representation digest's bytes.** [decision 0024](0024-a-representation-digest-covers-the-declarations-it-reaches.md) fixes what `digest` holds; this record uses it.
- **Which digest a *type* contributes to the second component of a check key.** [#246](https://github.com/warp-lang/warp/issues/246) asks it, and its answer is independent of these bytes — a type's `signature` is `public`, `name`, `type_params` ([0007](0007-a-patch-carries-canonical-subtrees.md)), which carries no shape, so an answer built from the interface digest alone would leave a type's own entry keyed by nothing that moves when a field moves.
- **Whether a `rename` should be refused while references to the old path stand.** A `delete` is, with `WARP-E0507 item-still-referenced`; a `rename` is not ([decision 0010](0010-a-rename-and-a-deletion-are-edits-of-their-own.md)), which is [#261](https://github.com/warp-lang/warp/issues/261). The consequence this record states — that a rename invalidates the items that write the type's name — holds either way: under a refusal, those items are edited in the same patch and their item digests move instead.
- **Whether the interface digest should include `name`.** It follows 0007's `signature` list, which includes it. The consequence is stated in "Why" above rather than left to be discovered; reopening the list is a different question and no part of this one needs it.
- **The contract version and the language version**, and whether a client may cache an interface digest across a checker upgrade — the key's third component is the checker version, and nothing here changes that.

## What this binds

- **[identity.md](../identity.md) §7**: the interface-digest bullet gains the substituted form, and a subsection gives its bytes, the rule at every position, and the worked example.
- **[decision 0024](0024-a-representation-digest-covers-the-declarations-it-reaches.md)**: the value this form carries. The two land in order, this one second.
- **`warpboot` [#93](https://github.com/warp-lang/warpboot/issues/93) and [#94](https://github.com/warp-lang/warpboot/issues/94)**: `src/identity/substitute.rs` over the same canonical writer, with the three tests the issue asks for — a body-only change moves neither digest; adding a field to `Header` moves `Header`'s representation digest and the interface digest of a caller that names it; renaming `Header` moves every entry whose text writes its path and no entry that does not.
- **No corpus case.** A digest is not observable in a case ([corpus.md](../corpus.md) §3).

## Consequences

- **`Pair<U32>` and `Pair<String>` have different interface digests**, as do `Pair<U32>` and `Duo<U32>`. A callee that changes either keeps no cached green for its callers.
- **Two spellings of one type are one form.** A signature written in `std`'s own module and the same signature written elsewhere substitute the same bytes.
- **A signature moves when any declaration reachable from a type it names changes**, because the digest it carries is closed over that set ([decision 0024](0024-a-representation-digest-covers-the-declarations-it-reaches.md)). This is the widest invalidation in the design and the reason the cache is sound; it is not a per-name check.
- **The substituted form is not a tree node.** No patch carries it, the printer has no rule for it, and a client that meets one and tries to read it as a node finds a `kind` no table lists — which is the intended loud failure.
- **`warpboot` gains one walk and no second writer.** Substitution is a transform over the node it already writes, and the only new object is the three-key form above.
