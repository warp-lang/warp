# 0023. `List` and `Map` are reserved names

**Status:** proposed for review. Closes [#228](https://github.com/warp-lang/warp/issues/228). What it settles is whether a package may declare a type named `List` or `Map`, which [types.md](../types.md) §6 and §10 leave open: the two names are "part of the language rather than the library", there is no `use` and no re-export, and [grammar.md](../grammar.md) §3's `atom_ty` accepts any `TYPE_IDENT`, so `type List<T> { … }` parses and a written `List<Token>` in that module could mean either. It decides that the two names are reserved: a `type` or an `error` that declares one is `WARP-E0505 name-in-use` at its name, and a path that writes one and names no built-in collection is `WARP-E0102 unresolved-name`. **Moves the contract from `3.2.0` to `4.0.0`**: `E0505`'s firing condition gains a case, and [diagnostics.md](../diagnostics.md) §1 says changing when a code fires is breaking while [versions.md](../versions.md) §7 prices a code's meaning changed as the contract's `MAJOR`. The move is explained in [versions.md](../versions.md) §3 by this change and by [PR #213](https://github.com/warp-lang/warp/pull/213)'s narrowing of `E0209`, which shipped without one, and it touches the places [versions.md](../versions.md) §3 lists — the header of [toolchain-api.md](../toolchain-api.md), the `contract` field of every example object in it, [corpus.md](../corpus.md) §3's example, [roadmap.md](../roadmap.md) §2's sentence, and the sixteen `tests/*/expected.json` files — in this same pull request, on §6's rule. Moves no language version: `VERSION` reads `0.1.0`, the whole specification as it stands and implemented nowhere, and no grammar form is added, removed, or retyped, because the declaration parses and the checker refuses it — the argument [decision 0021](0021-a-map-key-is-not-a-type-parameter.md) made for the narrower key rule. Moves no digest: no node's keys or values change, so no item's ID moves. Adds no code and retires none: both codes exist, and a second code for the same condition is refused by [diagnostics.md](../diagnostics.md) §4.1. Changes no corpus case here: no case declares either name or writes a qualified path to one, and the cases are [#231](https://github.com/warp-lang/warp/issues/231), which land with the name-resolution unit that first raises the code.

## The question

[types.md](../types.md) §6 says `List<T>` and `Map<K, V>` "are the only collections, and they are part of the language rather than the library". §10 says a module declares its names, there is no `use`, no re-export, and no type alias, and that a name resolving to no item is `WARP-E0102 unresolved-name`. [grammar.md](../grammar.md) §3's `atom_ty` accepts `TYPE_IDENT` with type arguments, so

```warp
type List<T> {
    items: Bytes
}
```

parses, and in that module the written form `List<Token>` could mean the declared type or the built-in collection. [Decision 0021](0021-a-map-key-is-not-a-type-parameter.md) writes `Map<String, V>` and `Cache` in the same breath, which is the same ambiguity one level down.

An implementation has both readings representable: `warpboot`'s type model holds a built-in `Type::List` and `Type::Map` beside `Type::Named`, so a package-declared `List` is two types with one spelling, and name resolution (`warpboot`#70) is the unit that has to pick one. Nothing says which.

[#228](https://github.com/warp-lang/warp/issues/228) framed the fork: either the names are reserved and the specification says so with the code a redeclaration raises, or a declared `List` or `Map` shadows the built-in and §10 states the rule and its cost.

## Decision

**`List` and `Map` are reserved names. A declared type may not take either, and in a type they always mean the built-in collection.**

- **A declared type that takes one is `WARP-E0505 name-in-use` at its name.** The built-in collection holds that name, of a type's kind, in every module, so the declaration's kind and name are already taken — the condition `E0505` names, with a holder the specification now says exists — and no fix is offered, because the declaration is what must go. A `type` and an `error` are the two declarations of a nominal type ([types.md](../types.md) §4, [decision 0002](0002-error-cases-in-the-return-type.md) rule 1), so both are refused.
- **A function or another item may still be named `List` or `Map`.** `E0505` keys on an item's kind and name ([identity.md](../identity.md) §3, [decision 0014](0014-a-record-disagreement-spans-the-record.md)), and a type position resolves a type, so `fn List(…)` takes no name a type holds and collides with nothing. The reservation is the type name's, which is the ambiguity [#228](https://github.com/warp-lang/warp/issues/228) reports.
- **A path that writes one means the built-in collection or nothing.** `List<Token>` and `Map<String, U32>` resolve to §6's collections. A path that names no collection — a qualified `header::List<T>`, which asks for a declaration no module may hold — is `WARP-E0102 unresolved-name`, the code §10 gives every path that names no item in scope.
- **`Unit` is not reserved in this way.** [types.md](../types.md) §2 says `Unit` "is not a name the language declares: unless a package declares a type called `Unit`, `-> Unit` is a type path that resolves to no item". `List` and `Map` are the opposite: a package may not declare them, and a path to one is never a path to a declaration.
- **The reservation is stated where the primitives are.** §2 gains the bullet, because it is a rule about names the language already holds; §6 gains one sentence pointing at it, because that is the section that says the collections are part of the language.

## Why

- **Shadowing spends R1 for a spelling.** §10 says "there is no `use`, no re-export, and no type alias: a name is written by its full `module::name` path. The cost is verbosity … The reason is R1 — an import is a second way to spell a name". A declared `List` that shadows the built-in is the same mistake from the other end: one bare spelling means two types, and which one it means depends on the module the reader is standing in. The reservation keeps "one spelling per type" true for the two types every program uses, and [syntax.md](../syntax.md) R5 already refuses "shadowing an outer name" for the same reason — a reader should not have to ask which declaration a bare name reaches.
- **A collection is not a library type that could be renamed per module.** `List` and `Map` are in the language because "their operations are what a checker reasons about and because there is no trait system to express a collection abstraction with" (§6). A module that could shadow them would be a module whose collections the checker reasons about differently, and a use site could not be checked without first consulting the module's declarations.
- **The code already exists, and one condition is one code.** `E0505`'s condition is that an item's kind and name are already taken in its module; a reserved built-in name is a name taken in every module. A second code for "the name is reserved" would give one mistake two names, which [diagnostics.md](../diagnostics.md) §4.1 refuses, and minting one is a contract addition where the existing code's condition already says the right thing once its holder is named.
- **`E0102` is the code for the other half, and it already exists.** A qualified path to a reserved name asks for a declaration that cannot exist, which is exactly "a path … names no item in scope" (§10). Nothing new fires and nothing new is spelled.
- **The rule is checkable per item.** Whether a declaration's name is reserved depends on the name alone, so the check is local to the item and needs no whole-program knowledge, which is what §5's uniform instantiation and G6's per-item check want.

## The alternatives that lost

- **A declared `List` or `Map` shadows the built-in.** It costs §10's one-spelling rule, makes the built-in unreachable in every module that redeclares it, or forces the built-in to be spelled by a second form, and leaves name resolution choosing between two items for one name with no rule to choose by.
- **A new code for a reserved name.** It is the contract's `MINOR` rather than a `MAJOR`, and it costs a code whose condition is a narrower case of `E0505`'s: a name already in use. §4.1's rule is one condition, one code, and the condition here is the same one.
- **Make `List` and `Map` keywords.** It is a grammar production change and a language `MAJOR`, and it refuses the names at the parser where the specification has a checker-level rule. R4's keyword list is a closed list, and a reserved *name* is what this is: the declaration parses, and the checker refuses it.
- **Refuse the use rather than the declaration.** Then `type List<T> { … }` is accepted and every `List<T>` in the module is ambiguous, which is the state [#228](https://github.com/warp-lang/warp/issues/228) reports. The declaration is where the promise is made, so it is where the refusal belongs.

## What would reverse this

- **The collections becoming library types with their own spelling.** If `List` and `Map` moved out of the language into `std` — which §6's reason for keeping them (the checker reasons about their operations, and there is no trait system) rules out today — the names would be ordinary module names and the reservation would go with the reason for it.
- **A package that must name a type `List` for an external interface.** If a package had to reproduce a name a foreign format fixes, the reservation would have to give way to a spelling for the built-in, which is a language change and not a documentation one. Nothing in the design asks for one.

## What this binds

- **[types.md](../types.md) §2**: the reserved-name bullet, beside the primitives.
- **[types.md](../types.md) §6**: one sentence that the collections' names are reserved, and where the rule is stated.
- **[diagnostics.md](../diagnostics.md) §3**: `E0505`'s firing condition names the built-in collection as a holder of the name, and its governed-by cell adds [types.md](../types.md) §2. The rest of the row — template, parameters, fix column — does not change.
- **[diagnostics.json](../diagnostics.json)**: regenerated from §3 by `tools/diagnostics_catalog.py`; no code, template, parameter, or fix moves, and the entry's `governed_by` gains the types.md citation.
- **[toolchain-api.md](../toolchain-api.md), [corpus.md](../corpus.md), [roadmap.md](../roadmap.md), [versions.md](../versions.md), `tests/*/expected.json`**: the contract number moves to `4.0.0`.
- **`warpboot` and `warpc`**: each refuses a `type` or `error` named `List` or `Map` with `E0505` at the name, resolves a bare `List`/`Map` to the built-in collection, and raises `E0102` for a qualified path to one. `warpboot`#70 is the unit that must pick this reading, and its type model's `Type::List`/`Type::Map` and `Type::Named` can no longer both answer to one spelling.
- **[#231](https://github.com/warp-lang/warp/issues/231)**: the corpus cases — a refused declaration and a refused qualified path, with their accepted counterparts — land with the unit that raises the codes.

## Consequences

- **A package cannot declare a type named `List` or `Map`.** A program that does is refused at the declaration, with no fix, because the repair is a rename of the type.
- **One spelling per collection.** `List<Token>` means §6's `List` in every module, and no module can change that by declaring a name.
- **`E0505` is reachable from `check` for the first time.** It has been the edit API's code for a `new` naming a live item and a `rename` asking for a taken name; a source declaration that takes a reserved name is now a third way the same condition is met, and every client that maps the code sees it from a `check` as well as from a patch. That is the breaking change the contract's `MAJOR` pays for.
- **No expected diagnostic moves except the contract field.** No case declares either name, so the sixteen `expected.json` files change only in their `contract` value.
