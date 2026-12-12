# The standard library

**Status:** draft for review. The enumeration [decision 0003](decisions/0003-the-standard-library-is-a-runtime.md) produces: where its declarations are written, why each one cannot be Warp, and what is deliberately not there.

`std` is not a convenience layer. It is the part of the system a Warp program cannot reach — the machine, the process, a value's representation, and deliberate abort. Everything else is Warp code, in libraries, governed by the same rules as any other Warp code: patched as a patch, checked by the checker, summarised in review.

## 1. How the surface is declared

The surface is one Warp source file, [`std/std.warp`](../std/std.warp), in the `warp` repository. Its first item is `module std`, and its remaining items are the declarations §2 names and the two error cases of §3.

- **The pin is the source.** A compiler records the `warp` commit it implements in `SPEC.lock` and reads `std/std.warp` from that commit at that path ([repositories.md](repositories.md) §3, [decision 0016](decisions/0016-std-is-one-file-in-the-pin.md)). It holds no second copy: a `std` a compiler supplies from anywhere but that file is a bug in the compiler, not a different surface.
- **The file is its own package root, so nothing here is an exception to the module rule.** A file checked without a manifest above it is its own root, and its module path is its stem ([files.md](files.md) §3): `std/std.warp` derives `std`, which is exactly what its `module` item says. The directory is named for the module so that the derivation is visible from the path, the way a corpus case's is ([corpus.md](corpus.md) §1).
- **No package declares it.** A file in a package is a module of that package, and `std` is never one of them: a name whose first segment is `std` resolves against the pinned file whether the unit under check is a package directory, a lone file, or a corpus case, and a package file whose path from its root is `std` is `WARP-E0014 duplicate-module`, because the pinned file derives that path already ([files.md](files.md) §2).
- **`primitive fn` is a declaration without a body** ([grammar.md](grammar.md) §2): parameters, return type, effect clause, and nothing else. It is the only item form that has no body, and a reviewer reading one knows immediately that the behaviour is not in the repository.
- **The doc text carries the admission test.** Each item's one-line doc text says why the function cannot be written in Warp, so [decision 0003](decisions/0003-the-standard-library-is-a-runtime.md)'s test travels with the signature it admitted. A proposed item whose line cannot be written is an item the test rejects.
- **The declarations are parsed, resolved, and checked like any others**, so both implementations read the same signatures from the same bytes at the same commit; a disagreement between what they read is a bug in one of them, not drift between two copies. Calling one is an ordinary call: `std::read_file(&path)`.
- **`std` is always nameable.** It is not imported (there is no `use`) and its name cannot be redefined ([types.md](types.md) §10).

## 2. The surface

The file is the surface. This section states the rules its items keep; it does not restate their signatures, because a second copy of a signature is a copy that can go stale. Twelve functions, in three groups:

- **Abort** — `panic` and `assert`, with no effect clause. Each ends the program deliberately, which nothing else in the language can do.
- **The machine** — `read_file`, `write_file`, `stdout_write`, and `stderr_write`, each declaring `effect {io}`. No function here declares `net` or `rand`: nothing in v1 performs them, so a program cannot exercise those tags. They remain in the tag set so that adding the functions that carry them is not a language change.
- **Representation** — `bytes_of`, `string_from_bytes`, `slice_bytes`, `slice_string`, `push_bytes`, and `push_string`, with no effect clause. Each needs a value's representation, and a Warp program cannot observe one.

Each function is admitted by the test in decision 0003, and the test's answer is the item's doc text in the file.

- `from` and `to` are byte offsets. `from > to`, or a `to` past the end, is `WARP-E0205 slice-range` at check time where the offsets are literals, and aborts at run time where they are not.
- Reading a byte is a **language operation**, not a function: `bytes[i]` and `text[i]` yield a `U32` in `0..=255`, and an index past the end aborts. Indexing is on the list of operations the checker reasons about, and a checker that understands `list[i]` gains nothing by not understanding `bytes[i]` ([types.md](types.md) §6).
- Comparison of `String` and `Bytes` values is `==`, which is a language operation ([types.md](types.md) §7).

**The process is not a function.** The entry point is `fn main(args: &List<String>) -> Int`, which receives the argument list and returns the exit status ([corpus.md](corpus.md) §1). There is no `std::argv`, no `std::exit`, and no environment access, because `main`'s two parameters are the whole process surface a compiler needs.

## 3. Error types

`IoError` and `NotUtf8` are `pub error` items in the same file, and the signatures in §2 name them. They are ordinary error cases ([decision 0002](decisions/0002-error-cases-in-the-return-type.md)) and are matched like any other. `IoError` carries the path, so a caller that concatenated two reads can tell which failed without re-deriving it.

## 4. What is not here

Each of these is a library a Warp program will contain, and each was considered and rejected by the admission test:

| Not in `std` | Where it goes |
| --- | --- |
| `sort`, `map`, `filter`, `fold`, `find` | A Warp library. They take a comparator or a visitor closure, and closures that do not escape (model.md §7) are enough for all of them. |
| Hashing — SHA-256, and any dispersion function | A Warp library. `Map`'s own hashing is in the runtime because the checker reasons about hashability (types.md §6), but a content digest is ordinary arithmetic once the language has bit operations. |
| base32, hex, base64 | A Warp library, on top of a bit-operation-bearing language. |
| JSON, and any other serialization | A Warp library. `warpc` needs it for the contract's transport, which makes it the first library warpc writes. |
| `join`, `split`, `trim`, `starts_with`, `to_lowercase` | A Warp library, on `slice_*` and byte comparison. |
| Formatting, including printing an integer | The language: interpolation (R13). A format-function dialect is a second grammar for no gain. |
| Time, randomness, environment variables, subprocesses | Nothing yet. Each needs a function and an effect tag, and nothing in the bootstrap or in `warpc` needs one. They are issues when a caller exists, not before. |
| Sorting, diffing, and anything about diagnostics | `warpc`'s own modules. |

## 5. The libraries `warpc` will write first

Not part of this specification, but the reason the surface above stops where it does — in the order they are needed:

1. `text`: byte comparison, `starts_with`, splitting, and the small amount of UTF-8 handling the lexer needs.
2. `base32`: the ID form in [identity.md](identity.md).
3. `sha256`: the digest form in identity.md, which is the first Warp code in the project that needs arithmetic to be exact.
4. `json`: the contract's objects, written and read as text.
5. `sort`: a stable sort over a `List<T>` with a comparator.

Each is a candidate for a package once there is more than one consumer. None of them belongs in `std`, because every one of them can be written in Warp, and that is the whole test.
