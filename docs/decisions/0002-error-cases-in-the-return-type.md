# 0002. Error cases are declared in the return type

**Status:** proposed for review. Settles where R11's "every error case is declared" is written down, and supplies the production R7 has no clause for.

## Decision

An error case is a nominal type with its own item. A function that can fail writes its failure modes into its return type, after the success type:

```warp
error BadMagic {
    got: U32
}

error ShortBuffer

fn parse_header(bytes: &Bytes) -> Header | BadMagic | ShortBuffer requires bytes.len >= 4 {
    let magic = read_u32(bytes, 0)
    if magic != magic_number {
        return error BadMagic { got: magic }
    }
    Header { magic: magic, len: read_len(bytes, 4) }
}
```

The rules:

1. **`error <name> { fields }` declares an error case.** It is an ordinary nominal value with one difference: it may only be *produced* by an `error` expression, so an implementation can see where failures originate.
2. **The return type is a union**, written `T | E | F`. Every member is a type; no two members may be the same type. A function with one member is infallible.
3. **`return v`** returns a `T`. **`return error case { fields }`** returns a failure.
4. **`try e`** evaluates a fallible expression. If it succeeded, `try e` has the success value; if it failed, `try e` returns that error from the enclosing function, whose return type must already declare it. Propagation is allowed into a *wider* set and is not a conversion: the value is unchanged, so a function may call any function whose error set is a subset of its own.
5. **A union is consumed by `match`, and `match` is exhaustive over the members.** An arm names the member it handles: a nominal member by its fields (`BadMagic { got }`) and a primitive member by a binding with its type (`n: U32`). R11's exhaustive `match` is therefore the mechanism that forces handling, and an unhandled member is a check failure with a fix that adds the arm.
6. **Error values are ordinary values otherwise** — they may be stored in a field, collected in a `List`, and re-wrapped. Only the function's declared union is checked.
7. **No operator propagates.** R4 rules out glyph operators, so there is no `?`; `try` is the one spelling.
8. **`main`** may declare a union. The runtime prints the error case and exits non-zero, so a program that fails does so with a message rather than a truncated run.

R7's fixed clause order is unchanged, because nothing is added to the signature: `-> Ret` becomes `-> Ret | …` and the effect and contract clauses follow it as before. §7 of the [contract](https://github.com/warp-lang/warp/blob/main/docs/toolchain-api.md) already counts `contracts.errors`, and that count is now the number of members of the return union beyond the first.

## Why

- **It puts the check where the promise already is.** R11 says every error case is declared. A union in the return type is that declaration, so "declared" is a property of the signature the reviewer already reads, not of a second clause that can drift from it.
- **The summary gets it for free.** Adding a failure mode changes a signature, which the semantic summary reports as a signature change on the item. Adding an `errors` clause to the signature would need its own slot, its own summary field, and its own exhaustiveness machinery.
- **Exhaustiveness is one mechanism.** Warp already has `match` on nominal types, and R11 already requires it. A union matched exhaustively uses that mechanism instead of a parallel one.
- **Propagation stays explicit and cheap.** `try` is one keyword in one grammar position, and the subset rule means a callee's errors never force a caller's signature to change unless the caller wants to handle them.
- **Storing and re-wrapping work.** An error can be collected into a diagnostic list or wrapped into a case with a `causes` field, which is what a compiler does with every failure it cannot recover from.

## Alternatives considered

- **`Result<T, E>` as a library type, exactly as Rust has it.** Rejected: the error set is then a property of a library generic rather than of the signature, so R11 degenerates into "remember to match", the summary cannot count error cases per item without understanding a library type, and a new failure mode can be introduced by changing the `E` argument's type elsewhere.
- **A clause in R7: `errors { BadMagic, ShortBuffer }`.** Rejected: it duplicates what the type system already expresses, it cannot be nested inside `List`, so errors could not be stored, and it needs a proof that the body's `return error` sites are a subset — which the union gives for free.
- **Failures as an effect, `effect {error}`.** Rejected: an effect is not a value, so an error could not be stored, matched, or turned into a diagnostic, and every caller would have to declare the same broad tag.
- **No failure at all: abort instead.** Rejected in [the execution model](../model.md) §8, which restricts abort to bugs the caller promised not to have. I/O failure and a malformed input are not bugs.

## What would reverse this

If the bootstrap compiler's checker, or `warpc`, ends up carrying a special case for union patterns — a `match` arm that needs a type test the rest of the pattern grammar does not have — then error cases are shaped differently from ordinary sums and the union should be replaced by a declared sum type. That one observation, from either implementation, is enough to reopen this.
