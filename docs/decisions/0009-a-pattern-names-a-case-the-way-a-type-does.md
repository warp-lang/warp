# 0009. A pattern names a case the way a type does

**Status:** proposed for review. Closes the gap filed as [#99](https://github.com/warp-lang/warp/issues/99), and settles it in favour of the grammar rather than the module system: §6's `pattern` gains the `path :: TYPE_IDENT` alternative §3's `atom_ty` already had. The tree follows, so §7's pattern `variant` carries a `path` in place of a `name`, and the contract that costs moves to `3.0.0` in this same change ([versions.md](../versions.md) §3).

## Decision

`std` declares its error cases inside the module — `pub error IoError` in the file whose first item is `module std` ([stdlib.md](../stdlib.md) §3) — and a caller in another module writes that name by its full path, because there is no `use` and no re-export ([types.md](../types.md) §10). §3's `atom_ty` accepts that form in a type. §6's `pattern` did not accept it anywhere, so a caller could name an error case in its own signature and in nothing that handles it:

```warp
fn main(args: &List<String>) -> Int effect {io} {
    let line = "hello, world\n"
    let bytes = std::bytes_of(&line)
    match std::stdout_write(&bytes) {
        IoError => 1 // a name §10 says is not visible here
        _ => 0
    }
}
```

`warp-lang/hello-world` writes exactly that, and nothing catches it because there is no checker yet; the first one makes every hello world either a name error or an exception the specification never stated.

§6's `pattern` now reads:

```
pattern     = "_"
            | literal
            | IDENT
            | TYPE_IDENT , ( "{" , field_pat* , "}" )?
            | path , "::" , TYPE_IDENT , ( "{" , field_pat* , "}" )?
            | "(" , pattern , "," , pattern_list? , ")"
```

- **An uppercase name may be qualified by the module path that declares it**, exactly as §3's `atom_ty` allows one in a type. `std::IoError` is the case `std` declares; `IoError` alone names an `IoError` this module declares, and a bare name that resolves to nothing is the same check failure in a pattern as in a type. Neither form is a shorthand of the other: §10 decides what a name means, in an arm as everywhere else.
- **One rule in two positions, not two rules.** A case a caller may name in a signature it may also name in an arm, so the only construct that takes a case apart cannot disagree with the signature that declared it. `atom_ty` and `pattern` are the two places the language names a case, and both accept the same two forms.
- **The tree follows the type's.** §7's pattern `variant` carries `path` (a module path) where it carried `name` (a string): `IoError` is `{"kind": "variant", "path": ["IoError"], "fields": null}`, and `std::IoError` is the same node with `["std", "IoError"]`. A type's `named` node already carries its path that way, §7's values rule already says a module path is an array of its segments, and §8 rule 11 already prints one — so a pattern has one shape for either form, and no reader has to know a path's length to know what it read.

## Why

- **The gap is drift between two productions that should be one rule.** Nothing about a pattern makes a case's name different from its name in a signature; the type production was written with the module system in mind and the pattern production was written before it. A caller that can declare `() | std::IoError` and cannot match it has an interface it cannot implement, and every implementation inherits the same hole.
- **It costs one production, and one path per arm that names a foreign case.** The alternative changes what a name means in every module of every program; this changes what a pattern may contain, and only where the case is declared somewhere else.
- **It is the smallest change that keeps the language's one claim about names.** A name legible from the item that writes it is what makes an edit checkable by reading it, and `std::IoError` in an arm says where it came from in the arm. A resolution rule that consulted other modules would make the arm correct or not depending on a file the reader is not looking at.
- **The failure it removes is one the first checker would find everywhere.** `hello-world` is the program every new user reads; the corpus can now state the construct rather than leave the one case that uses it outside the specification.

## Consequences

- **grammar.md** §6 gains the alternative and two bullets, §7's pattern `variant` row carries `path`, and §7's values rule names a pattern's path beside a type's and an expression's. §8 is unchanged: rule 11 already prints a path as its segments.
- **The corpus gains one case**, [`examples/qualified_pattern/qualified_pattern.warp`](../../examples/qualified_pattern/qualified_pattern.warp): one function whose arm naming a case names it by `std`'s path. It is the smallest program that would not parse without the production — one file, one item, no declaration of its own, because `std` is always resolvable and needs none ([types.md](../types.md) §10) — and it is a library, so it needs no `fn main` ([corpus.md](../corpus.md) §1).
- **The tree moved, so the contract moved with it.** The pattern `variant` loses `name` and gains `path`, which [versions.md](../versions.md) §7 calls a field removed and retyped: the contract is at `3.0.0`, moved in this same change, and [versions.md](../versions.md) §3 records what moved with the number — [toolchain-api.md](../toolchain-api.md) and [roadmap.md](../roadmap.md) and [corpus.md](../corpus.md)'s example object, and the sixteen `tests/*/expected.json` files. A client that read `variant.name` is broken by this and by nothing else, and that client is what the major is for.
- **Every digest of an item that matches a variant changes**, because [identity.md](../identity.md) hashes §7's bytes. `warpboot`'s milestone-5 digests and any `expect` digest for a function with a variant pattern are re-derived by the change that implements this, not by this one.
- **`warpboot` does not accept the form yet**, and its CI runs the corpus at the commit `SPEC.lock` names (`19b090b8`), not at `warp`'s head. The case added here therefore cannot break `warpboot`'s CI. Implementing the production and moving `SPEC.lock` to a commit that holds the case is one `warpboot` change, and it is that repository's to make.
- **`hello-world` needs one identifier changed**, not by this pull request and not before a compiler accepts the form: `IoError` becomes `std::IoError` in `main.warp`, filed as [hello-world#2](https://github.com/warp-lang/hello-world/issues/2). This decision makes the qualified form writable; it does not make a bare foreign name resolve, and it does not touch that program.
- **A caller can match a foreign error case and still not construct one.** A struct or error literal names its type with a bare `TYPE_IDENT` (§5), so `error std::IoError { … }` does not parse; that second position is filed as [#113](https://github.com/warp-lang/warp/issues/113). It is the same rule in a third place, and it is a separate production with its own tree consequence.

## Alternatives considered

- **Make `std`'s items visible unqualified in every module.** Rejected: it costs the no-`use`, no-re-export, full-path rule ([types.md](../types.md) §10), which is what makes name resolution predictable for an agent. Every name in an item is then resolved by reading that item, and a model editing a line never has to know what else was imported. It also throws away half of R1's price: `IoError` and `std::IoError` would both name one case, and which of them a reader may write would depend on the module. A standing exception to a rule that has none, for the benefit of one module's names, is the larger change.
- **Resolve a bare uppercase name in another module when this module does not declare one.** Rejected: a name's meaning would then depend on every other name in the module, so adding a declaration to `main` would silently change what an existing arm matches. That is a failure invisible in the line being edited, and it costs the reader more than the path does.
- **Add `use` for patterns only.** Rejected: R1 forbids a second spelling of a name, and a pattern is the position with the least context to read an import from — an arm is one line, and an import above it is a second place to look for what that line means.
- **Never name the case: handle the failure with `try`, or with a predicate in `std`.** Rejected: `try` propagates a failure, and a program's entry point has to report it as its own result; a predicate returns a `Bool` and erases which case it was, and R11 requires the match to be exhaustive over the declared case anyway, which is the arm that has to name it.

## What would reverse it

If the project ever gained `use` or a re-export — §10's rule reversed for a reason that outweighed R1 — a foreign case would then be in scope under its bare name, the qualified form would be a second spelling of it, and this alternative would be deleted rather than extended. Nothing on the current roadmap does that: the argument for full paths is that an item's names are readable from the item, and no addition to the grammar changes it.
