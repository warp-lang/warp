# 0003. The standard library is a runtime, not a library

**Status:** proposed for review. Settles what "enough Warp to express a compiler" excludes, and what the `std` module is for.

## Decision

`std` contains only operations that **cannot be written in Warp**. Everything else is Warp code in libraries: hashing, base32, JSON, sorting, text handling, diagnostics formatting, and the corpus runner are Warp programs that ship with `warpc` and, later, with a package.

The admission test, applied by the issue that proposes an addition:

> A function belongs in `std` only if a program written in Warp, with the language as specified, could not do the same thing. Convenience is not a reason. Being commonly used is not a reason. Being awkward to write is not a reason.

The cases that pass are narrow and each is a kind:

- **The machine**: files, standard output, standard error.
- **The process**: the argument list and the exit status.
- **Representation**: reading and writing the bytes of a `String` or `Bytes`, and growing a buffer. No Warp program can touch a value's representation, because there is no `unsafe`.
- **Abort**: `panic` and `assert`, the two ways a program ends deliberately.

Everything else fails the test. `std` is enumerated in [stdlib.md](../stdlib.md); this record decides the principle, and the enumeration is what the principle produced.

Two smaller decisions follow, because without them the surface could not exist as written:

- **Primitives are declared in Warp source**, not hardcoded in the compiler. `std` is a module whose items are written `primitive fn` (§1 of [stdlib.md](../stdlib.md)), so both implementations parse the same declarations, resolve the same names, and report the same signature. A hardcoded prelude would be a second surface that two compilers have to keep identical by hand, which is exactly what the parity rule exists to avoid.
- **There is no formatting function.** Interpolation (R13) is the one way to turn a value into text, so `std` needs no `printf`, no `join`, and no format-string dialect.

## Why

- **The runtime is the part of the system the language's guarantees do not reach.** Code in `std` cannot be read as Warp, checked by the checker, patched by a patch, or summarised in review (G1, G8). Code above it can. Every function moved out of the runtime is a function an agent can read, a reviewer can see in a summary, and the checker can hold to its type. The runtime should be as small as the machine permits, and the machine permits very little.
- **It keeps the bootstrap small.** [Decision 0001](0001-bootstrap-compiler-in-rust.md) says the bootstrap is the smallest artifact that can exist, and its scope is "enough Warp to express a compiler". A C-sized runtime shrinks the bootstrap's surface rather than growing it, and the language work it forces — byte access, bit operations, buffer growth — is language work the compiler needs anyway.
- **It makes `warpc` a library as well as a program.** Its JSON encoder, its SHA-256, its base32, and its diff are Warp code under the language's own guarantees. That is the largest and most honest test of the language available, and it is the argument for writing the compiler in Warp, applied to everything the compiler reads.
- **It has a long precedent.** C's shape — a small runtime, a body of libraries above it — is one that survived forty years of libraries being replaced without the runtime being renegotiated.
- **A rich library is a compatibility commitment that pays nothing here.** Every function in `std` must be specified, implemented identically twice, and kept forever. None of it is specific to what Warp is for.

## Consequences

- **`warpc` implements its own hashing, encoding, JSON, and sorting**, and its bugs there are its own. That is the intended cost: it is Warp code, in the repository where a reviewer can see it and an agent can patch it.
- **The language gains what those libraries need**, which currently means bit operations on integers and byte access into `String` and `Bytes`. Both are language changes with their own issues; this record is what made them necessary rather than anticipated.
- **No slices means the libraries copy more than C's would.** A JSON parser that copies every token is correct and slower. If that cost becomes the reason a library cannot be written, a slice type is added to the language — the runtime does not grow to compensate.
- **`std` grows only through the admission test**, so an implementation that cannot express something in Warp files an issue against the language, not a pull request against the runtime.

## Alternatives considered

- **A rich standard library, as Go, Python, and Rust have.** Rejected: it is the largest specification surface for the smallest return, every function is a place two implementations must agree, and none of it is what Warp is for. It also invites the runtime to become the place where "we could not do it in Warp" is recorded.
- **No `std` at all.** Rejected: file I/O, abort, and process arguments have to be provided by something, and a language with no way to write a file cannot compile a compiler.
- **`std` written in Warp with a small `unsafe`.** Rejected for v1: it reintroduces exactly the unchecked region Q6 removed ([model.md](../model.md) §11), and it makes the trusted core a Warp file whose safety a reviewer has to establish by reading it. Revisit only with an `unsafe` item that carries a contract the checker proves.

## What would reverse this

If `warpc`'s libraries end up reimplementing the same primitive in three places, or if a library has to be written in a shape that makes it wrong — a parser that must copy per token and therefore cannot be made linear — then the fix is a language change: a slice type for the copying, or an `unsafe` item for the representation. The runtime stays small either way, which is the point of writing this down.
