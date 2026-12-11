# The standard library

**Status:** draft for review. The enumeration [decision 0003](decisions/0003-the-standard-library-is-a-runtime.md) produces: every function in `std`, why each one cannot be Warp, and what is deliberately not there.

`std` is not a convenience layer. It is the part of the system a Warp program cannot reach — the machine, the process, a value's representation, and deliberate abort. Everything else is Warp code, in libraries, governed by the same rules as any other Warp code: patched as a patch, checked by the checker, summarised in review.

## 1. How the surface is declared

The module is Warp source, and its items have no bodies:

```warp
module std

pub primitive fn read_file(path: &String) -> Bytes | IoError effect {io}
```

- `primitive fn` is a function declaration without a body: parameters, return type, effect clause, and nothing else. It is the only item form that has no body, and a reviewer reading one knows immediately that the behaviour is not in the repository.
- The declarations are parsed, resolved, and checked like any others, so both implementations see the same signatures and a mismatch in either is a parity difference rather than a silent divergence.
- Calling one is an ordinary call: `std::read_file(&path)`.
- `std` is always nameable. It is not imported (there is no `use`) and its name cannot be redefined.

## 2. The surface

Twelve functions, in four groups. Each is admitted by the test in decision 0003, and the test is the last column.

### Abort

| Declaration | Cannot be Warp because |
| --- | --- |
| `primitive fn panic(message: &String) -> Unit` | A program cannot end deliberately; there is no `unsafe`, so no other construct aborts on purpose. |
| `primitive fn assert(condition: Bool) -> Unit` | Same, with the message a program chose not to write. |

### The machine — `effect {io}`

| Declaration | Cannot be Warp because |
| --- | --- |
| `primitive fn read_file(path: &String) -> Bytes \| IoError` | A program has no handle on the file system. |
| `primitive fn write_file(path: &String, contents: &Bytes) -> Unit \| IoError` | Same. Writes a whole file; there is no append, because nothing in the toolchain's design needs one and one can rewrite a file it owns. |
| `primitive fn stdout_write(bytes: &Bytes) -> Unit \| IoError` | A program has no handle on its own standard output. It takes `Bytes` rather than `String` so that a caller writes exactly what it meant, and so that non-text output needs no conversion. |
| `primitive fn stderr_write(bytes: &Bytes) -> Unit \| IoError` | Same. |

- No function here declares `net` or `rand`: nothing in v1 performs them, so a program cannot exercise those tags. They remain in the tag set so that adding the functions that carry them is not a language change.

### The process

Not a function: the entry point. `fn main(args: &List<String>) -> Int` receives the argument list and returns the exit status ([corpus.md](corpus.md) §1). There is no `std::argv`, no `std::exit`, and no environment access, because `main`'s two parameters are the whole process surface a compiler needs.

### Representation

| Declaration | Cannot be Warp because |
| --- | --- |
| `primitive fn bytes_of(text: &String) -> Bytes` | A `String`'s bytes cannot be observed from Warp; the two types are distinct and neither exposes representation. |
| `primitive fn string_from_bytes(bytes: &Bytes) -> String \| NotUtf8` | Construction of a `String` requires that its contents are valid UTF-8, which only the runtime can establish in one pass. |
| `primitive fn slice_bytes(bytes: &Bytes, from: U32, to: U32) -> Bytes` | There is no slice type (model.md §3), so a substring is a copy, and a copy needs the source's representation. |
| `primitive fn slice_string(text: &String, from: U32, to: U32) -> String \| NotUtf8` | Same, and the boundaries must fall on character boundaries. |
| `primitive fn push_bytes(buffer: &mut Bytes, more: &Bytes) -> Unit` | Growing a buffer is a representation change. |
| `primitive fn push_string(buffer: &mut String, more: &String) -> Unit` | Same, with UTF-8 validity preserved by construction: both arguments are valid text. |

- `from` and `to` are byte offsets. `from > to`, or a `to` past the end, is `WARP-E0205 slice-range` at check time where the offsets are literals, and aborts at run time where they are not.
- Reading a byte is a **language operation**, not a function: `bytes[i]` and `text[i]` yield a `U32` in `0..=255`, and an index past the end aborts. Indexing is on the list of operations the checker reasons about, and a checker that understands `list[i]` gains nothing by not understanding `bytes[i]` ([types.md](types.md) §6).
- Comparison of `String` and `Bytes` values is `==`, which is a language operation ([types.md](types.md) §7).

## 3. Error types

```warp
pub error IoError {
    path: String
    message: String
}

pub error NotUtf8 {
    offset: U32
}
```

They are ordinary error cases ([decision 0002](decisions/0002-error-cases-in-the-return-type.md)) and are matched like any other. `IoError` carries the path, so a caller that concatenated two reads can tell which failed without re-deriving it.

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
