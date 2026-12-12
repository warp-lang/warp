# Files and packages

**Status:** draft for review. Fixes what a `.warp` file is at the byte level, how a file becomes a module, and what a package is — its modules, its manifest, and the records that give each item its identity. [grammar.md](grammar.md) defines what is *in* a file; nothing defined what a file is.

The grammar's first production is `file = module_decl , item*`, and every implementation has to answer questions it does not: what the extension is, what encoding, whether a byte order mark is legal, whether a line ends in `\n` or `\r\n`, whether the last one is required, which directory a module path is relative to, and what a manifest contains. Those answers decide whether two machines agree on a digest ([identity.md](identity.md) §5), so they belong in the specification and not in whichever editor the first implementer used.

## 1. A file is a sequence of lines of UTF-8

- The extension is **`.warp`**. Nothing else is a Warp source file, and a compiler reads no other file as source.
- A file is **UTF-8**, without a byte order mark. A file that is not valid UTF-8 is `WARP-E0009 not-utf8` at the first invalid byte; a byte order mark is `WARP-E0010 byte-order-mark`, because accepting one silently would make two files that print identically hash differently.
- Lines end with `\n`. A `\r` immediately before a `\n` is part of the line ending and is **accepted and normalized away**; a `\r` anywhere else is `WARP-E0012 invalid-character`. Accepting `\r\n` is deliberate: a Windows checkout converts line endings unless `.gitattributes` says not to, and a language that rejected every file from such a checkout would be broken for its first contributor rather than for its reason.
- **The last line ends with `\n`.** A file without one is `WARP-E0011 missing-final-newline`, with a fix that adds the newline, because the printer's output always ends with one and a tree must round-trip.
- `.gitattributes` in every package that holds Warp source declares `*.warp text eol=lf`, so that the printed form stored in the repository is the printed form. The same file declares `ids/*.id -text` (§3), for the same reason: a record is one line written with `\n`, and a checkout that rewrote its ending would store something the toolchain never wrote.

The consequence is the one that matters: **one tree has exactly one byte representation.** Print a tree and you get the same bytes on every machine, which is what makes a digest of printed text meaningful and what would break under mixed line endings, a byte order mark, or a different encoding.

## 2. A file is a module

- A file's **module path** is its path from the package root without the `.warp` extension, with `/` between segments: `lexer/scan.warp` is `lexer::scan`. There is no `src` directory convention and no other root.
- Every file's first item is `module <path>`, and it must equal the derived path. A mismatch is `WARP-E0303 module-path-mismatch`, with a fix that rewrites the declaration.
- A segment of the path is a lower-case identifier ([types.md](types.md) §10), so a file named `Lexer.warp` or `my-file.warp` is `WARP-E0013 bad-file-name`, with a fix that renames the file. A **file's** rename is the one repair the toolchain cannot apply as a patch — a patch addresses items, and a file's name is not an item's ([contract](toolchain-api.md) §4) — so it is reported rather than performed; an item's rename is a patch.
- **A package never holds `std`.** `std` is the module declared by [`std/std.warp`](../std/std.warp) in `warp`, read from the commit a compiler's `SPEC.lock` names ([repositories.md](repositories.md) §3, [decision 0016](decisions/0016-std-is-one-file-in-the-pin.md)), and it is its own package root (§3) rather than one derived from the package under check. A name whose first segment is `std` therefore always resolves against that file, whatever holds the source being checked. A package file whose path from its root is `std` — a `std.warp` at the package root — is `WARP-E0014 duplicate-module`, because the pinned file derives that path already and one run cannot hold two modules with one path. The corpus's cases are packages like any other here: `examples/evidence` and `examples/header` resolve `std::assert` from the pin, and no case directory holds a `std` of its own.
- Two files that would derive the same module path — `a/b.warp` and `a::b` spelled any other way — are `WARP-E0014 duplicate-module`.

## 3. A package is a directory with a manifest

```
warpc/
    warp.toml
    main.warp
    ids/
        kb4m2nq7v3x0t8z5r1y6p9cwsd.id
    lexer/
        scan.warp
    check/
        item.warp
```

- A **package** is the directory holding `warp.toml`. Its `warp.toml` is the module root, and every `.warp` file under it is part of the package: there is no include list, no exclude list, and no hidden source file.
- **`ids/` holds the records, and it is part of the package.** One file per item, `ids/<id>.id`, canonical JSON on one line ([identity.md](identity.md) §3), written when the item is registered and committed beside the tree it describes: a clone reproduces every ID from the checkout, a rename appears in a diff as one rewritten line, and CI can check that a merge kept an item's identity. An item that no record names is unregistered and gets a derived birth ID; a live record that names no item of its own is `WARP-E0508 record-disagrees-with-tree` ([identity.md](identity.md) §4). It is the only directory in a package that holds no modules.

  A record is one canonical JSON line of seven keys, in this order, each a fact about the item it names:

  | Key | Holds | Kind of fact |
  | --- | --- | --- |
  | `kind` | `function`, `type`, `error`, `constant`, `instruction`, or `skill` | birth |
  | `birth_module` | the module path the item was born in | birth |
  | `birth_name` | the name the item was born with | birth |
  | `ordinal` | the smallest ordinal free for that kind, birth module, and birth name when the item was registered | birth |
  | `module` | the module path the item is in now | location |
  | `name` | the name the item has now | location |
  | `retired` | `true` once a patch deleted the item, `false` while it lives | state |

  The four birth facts are the values the item's ID is derived from, and nothing rewrites one ([identity.md](identity.md) §2, §3); `module` and `name` are where the item is now, and they are the only two a move or a rename rewrites. Every key is present and no other key is, so a record is one line a diff can show and a merge can keep, and a checkout never converts its line ending (§1).
- `warp.toml` holds TOML and exactly two keys in v1:

  ```toml
  name = "warpc"
  ```

  `name` is the package name used in a revision ([identity.md](identity.md) §6); it defaults to the directory name when the key is absent. **An unknown key is `WARP-E0015 unknown-manifest-key`**, because a manifest whose typo is ignored is a manifest that lies.
- Dependencies are not in the manifest in v1. A package that needs another package is a change to this document and to the compiler that reads it.
- A file checked without a manifest above it is its own package root, so `warpboot check header.warp` works on one file. Its module path is its stem, and the name of its package is that stem.

## 4. A runnable package has an entry point

- The entry point is `fn main(args: &List<String>) -> Int`, in module `main`, and module `main` is `main.warp` at the package root.
- It may declare any effects, and may return a union, in which case the runtime prints the error case to standard error and exits non-zero ([corpus.md](corpus.md) §1).
- A package without one is a library: it checks, its examples run, and it cannot be run as a program. There is no second entry form and no `#[main]`.

## 5. What a compiler must refuse

Each of these is a byte-level or file-level diagnostic. None of them carries a machine-applicable fix, because a fix addresses an item's text and none of these conditions has an item yet ([decision 0005](decisions/0005-a-span-names-an-item-or-a-file.md)); each says in its message what to do:

| Condition | Code | Fix |
| --- | --- | --- |
| Invalid UTF-8 | `WARP-E0009` | none; the bytes are not text |
| Byte order mark | `WARP-E0010` | none: a file-level diagnostic carries no fix ([contract §6](toolchain-api.md)) |
| No final newline | `WARP-E0011` | none, for the same reason |
| `\r` not before `\n`, or any other control character outside a string and a comment | `WARP-E0012` | none |
| File name not a lower-case identifier path | `WARP-E0013` | rename the file |
| Two files deriving one module path | `WARP-E0014` | none |
| Unknown manifest key | `WARP-E0015` | remove the key |
| Empty file, or one with no `module` declaration | `WARP-E0016` | none, for the same reason |

## 6. Deliberately not defined

- **Source maps, includes, and conditional compilation.** A file is read whole and is never assembled from pieces (R10).
- **A package lock file, a dependency graph, and a registry.** Nothing consumes a package yet; when something does, that is a document of its own.
- **Directory layout inside a package.** Modules are files, and the tree is the layout: a compiler's own organization is a design choice, not a language rule. `ids/` (§3) is the one directory with a meaning, and it holds records rather than modules.
