# The type system

**Status:** draft for review. Fixes the types the checker targets, the rules that decide them, and the one string rendering two implementations must agree on.

The [execution model](model.md) says when a value is copied, moved, or borrowed and [decision 0002](decisions/0002-error-cases-in-the-return-type.md) says where failures go. Neither says what a type *is*, so `Bytes`, `Header`, `read_u32`, and `type` in [syntax.md](syntax.md) have no definitions behind them and a checker has nothing to check against. This document supplies them, and it names what is deliberately absent: without that list, every absence is rediscovered as a bug report.

## 1. What a type is for

A type is an interface: it is what an agent reads before editing an item and what a reviewer reads instead of the body (R6). Every rule here follows from that. It is why there are no type aliases, no implicit conversions, and no inference that lets a signature depend on a body.

## 2. Primitives

| Type | Meaning | Copyable |
| --- | --- | --- |
| `Bool` | `true`, `false` | yes |
| `Int` | signed, 64-bit, two's complement | yes |
| `U32` | unsigned, 32-bit | yes |
| `F64` | IEEE 754 binary64 | yes |
| `String` | UTF-8 text, owned | moves |
| `Bytes` | byte sequence, owned | moves |

- The unit type is written `()`: the empty tuple of §3, and the type of a block with no trailing expression ([grammar.md](grammar.md) §4). It is not a primitive name. `Unit` is not a name the language declares: unless a package declares a type called `Unit`, `-> Unit` is a type path that resolves to no item, which is `WARP-E0102 unresolved-name` (§10), not the unit type.
- **`List` and `Map` are reserved names.** They name the built-in collections (§6) in every module, and no `type` or `error` may take either. A declaration whose name is one of them is `WARP-E0505 name-in-use` at its name — the collection holds that name, of a type's kind, in every module, so the declaration's kind and name are already taken — and there is no fix: the declaration is what must go. In a type, the two names mean the built-in collection and nothing else, so a path that writes one where no collection is named is `WARP-E0102 unresolved-name` (§10): `header::List<T>` names no item, because no module may hold a type by that name. `Unit` is the opposite case, above: a package may declare it, and a path to it resolves to that declaration.
- `.len` is a built-in field on `String`, `Bytes`, `List<T>`, and `Map<K, V>`, and it is a `U32` on every type that has it: the number of bytes for `String` and `Bytes` and the number of elements otherwise. It is a field, not a call, because there is no method syntax (§12), and it is a `U32` on a reference to one of those types as well (§3).
- There is no `Char`. Text is `String`, and a character is a convention over its bytes.
- Integer arithmetic is defined only between values of the same type (§7). There is no implicit widening, narrowing, or sign change.

## 3. Compound types

- **References**: `&T` and `&mut T`, with the rules in [model.md](model.md) §3. A reference is copyable — it is a pointer that owns nothing — so a copy is another handle to the same borrow, and the referent is not copied ([model.md](model.md) §2).
- **An access through a reference reads the referent.** `r.field` (a field name or a tuple index), `r[i]`, and `r.len` on a `&T` or a `&mut T` are one access through `r`: each is legal exactly when the same access on the referent is, and each yields what it yields there. `r.field` has the field's type or the tuple member's; `r[i]` is a `&E` for a `List<E>` or a `Map<K, E>` and a `U32` for a `String` or `Bytes`, exactly as §6 gives them on a bare value; and `r.len` is a `U32` (§2). Which place the access borrows, and how long that borrow lives, is [model.md](model.md) §3's R7.
- **A dereference denotes the referent as a place.** `*r` on a `&T` or a `&mut T` is a place of type `T`: the referent itself, not a copy of it. Reading it copies when `T` is copyable and moves when it is not (§2 says which types copy), and a move out of a live borrow is [model.md](model.md) §3's R2. `*r` on a `&mut T` is assignable; `*r` on a `&T` is not. It creates no borrow of its own — it uses the borrow `r` already holds — so R7 and [decision 0017](decisions/0017-a-copyable-read-ends-its-borrow-at-the-read.md) are unchanged. `*` on an operand that is not a reference is `WARP-E0101 type-mismatch` ([diagnostics.md](diagnostics.md) §3).
- **Tuples**: `(A, B)`, `(A,)` for one element, `()`. Tuples are copyable when every member is.
- **Function types**: `fn(A, B) -> R`, describing both functions and closures. A fallible function's type includes its union: `fn(&Bytes) -> Header | BadMagic`.
- **Calls**: a function type's components are its parameters in order, and a call supplies one argument per parameter, each at that parameter's type. An argument count that is not the type's is `WARP-E0103 argument-count-mismatch`, and an argument of another type is `WARP-E0101 type-mismatch`.
- **Unions**: `T | E | F`, as decision 0002 defines. No two members may be the same type, so a union is always decidable. A union is copyable when every member is, by the rule the tuple above gets ([model.md](model.md) §2).

## 4. Declared types

`type` declares a struct or an enum, and which one it is depends on the shape of the body:

```warp
type Header {
    magic: U32
    len: U32
}

type Token {
    Word { span: Span }
    Number { value: Int }
    End
}
```

- A body of `name: Type` entries is a **struct**. An empty body is an empty struct.
- A body of `Name { … }` or bare `Name` entries is an **enum**. Each is a variant; a variant's fields are as in a struct. An empty enum is not legal, because no value of it could ever exist.
- Field names are unique within their type, and variants are unique within their enum.
- A type may not contain itself without indirection: `type Node { next: Node }` is `WARP-E0301 recursive-type`. A `List<T>` or a `Map<K, V>` is indirection, because it owns heap storage.
- Types are nominal. Two types with identical fields are different types. Nominal identity is the module path plus the name.

## 5. Generics

- `type Pair<A> { first: A, second: A }` and `fn first<T>(l: &List<T>) -> &T` declare parameters.
- There are **no bounds**. A generic body may use its parameters only through the operations every type has: moving, borrowing, storing, matching, and the built-in `.len` where the parameter is a container.
- A type parameter is not hashable, so it cannot key a `Map`: hashing is not one of those operations, and a `Map<K, V>` whose key is a parameter is `WARP-E0302 unhashable-key` at the declaration that writes it ([decision 0021](decisions/0021-a-map-key-is-not-a-type-parameter.md)).
- Instantiation is uniform: `first::<U32>(l)` may be written to disambiguate, and is otherwise inferred (§8). There is no specialization, so a generic item means the same thing at every instantiation. This is what makes one digest per item meaningful under G6; a specialized item would be a different item.
- Recursion through a generic parameter is legal; checking terminates because instantiation is not monomorphized during checking.

## 6. Built-in collections

`List<T>` and `Map<K, V>` are the only collections, and they are part of the language rather than the library, because their operations are what a checker reasons about and because there is no trait system to express a collection abstraction with. Their names are reserved: a package may not declare a `List` or a `Map` (§2).

- A `List<T>` is an owned, ordered sequence. `l[i]` reads an element as `&T`; `l[i] = v` writes through an exclusive borrow. An index past the end aborts ([model.md](model.md) §8).
- A `Map<K, V>` is an owned hash map. `m[k]` reads as `&V` and aborts on a missing key. `insert`, `remove`, `has`, and iteration are the language's operations, because they are the ones that touch the map's representation; a convenience that returns something other than `&V` is library code written on top of them ([stdlib.md](stdlib.md)).
- `Bytes` and `String` index by byte: `b[i]` and `s[i]` yield a `U32` in `0..=255`, and an index past the end aborts. Slicing and growth are `std`'s, because there is no slice type and a copy needs the representation.
- **A key type must be hashable**, and hashability is structural rather than trait-based: every primitive is hashable, a declared type is hashable when all of its fields are, and a type parameter is not hashable ([decision 0021](decisions/0021-a-map-key-is-not-a-type-parameter.md)). A `Map` whose key type is not hashable is `WARP-E0302 unhashable-key`; a `Map<K, V>` whose key is a type parameter raises it at the declaration that writes the parameter. The hash of a declared type is the hash of its fields in declaration order, which is why adding a field changes the hash of every `Map` that uses it — a change the summary reports as a signature change on the type.

## 7. Literals, arithmetic, and casts

- An integer literal is untyped until its context fixes it: `let n: U32 = 1` is a `U32`, `let n = 1` is an `Int`, and a literal outside its type's range is `WARP-E0203 literal-out-of-range`. A float literal is always `F64`.
- A string literal whose text is in the source is a `&String`: a shared borrow of a `String` the program's data holds. That referent outlives every scope, so R5 never refuses it ([model.md](model.md) §3) and no lifetime is written: `let line = "hello"` binds a `&String`, `std::bytes_of(line)` reads it, and `&line` is a `&&String`. A literal with interpolation is a `String` instead: its text depends on values that exist only at run time, so it is built from its parts ([grammar.md](grammar.md) §1, R13) — construction, not a borrow.
- A `String` value comes from construction or concatenation — `std::string_from_bytes`, `std::slice_string`, `std::push_string`, or interpolation — never from a literal: `let text: String = "hello"` is `WARP-E0101 type-mismatch`.
- Arithmetic is between values of the same type, so `Int + U32` is `WARP-E0101 type-mismatch` with a fix that inserts a cast. Overflow, and division or remainder by zero, abort.
- `as` is the only conversion, and it is explicit: `Int` ↔ `U32` (a value out of range aborts), `Int` ↔ `F64` (round toward zero, and a value not representable is the nearest representable or an infinity as IEEE 754 defines), `U32` → `F64`. There is no `as` between types that are not numeric.
- Bitwise `&`, `|`, `^`, `<<`, and `>>` are defined on `Int` and `U32` between two values of the same type, and `!` is the complement on those two and logical not on `Bool` ([grammar.md](grammar.md) §5). Nothing else accepts a bitwise operator.
- Comparison `==`, `!=`, `<`, `<=`, `>`, `>=` is between values of the same type. `==` on a `String` or a `Bytes` compares contents; on a declared type it compares fields structurally; on a tuple it compares members. It never coerces (R9).
- **A binary operator whose operands must agree is typed from its left operand.** For `+`, `-`, `*`, `/`, and `%`, for `&`, `|`, and `^`, and for `==`, `!=`, `<`, `<=`, `>`, and `>=`, the left operand is typed first and its type is the one the right operand's position requires: `types.expected` is the left operand's type, `types.found` is the right operand's, and the fix casts the right operand, so `a + b` with `a: Int` and `b: U32` is `Int` against `U32` with the cast on `b`. `<<` and `>>` are not among them, because their operands need not agree — the count is a `U32` ([grammar.md](grammar.md) §5) — so a shift has no two types to choose between ([decision 0024](decisions/0024-the-left-operand-is-the-expected-type.md)).
- **An operand that is an untyped integer literal takes the type the other operand has.** The rule above decides which of two known types a row is reported by, and a literal gives it none to decide: `1 + n` with `n: U32` has no left type for the right operand's position to require, so `n`'s type is the literal's and the row is two `U32`s. The two rules answer different questions — which of two types a mismatch reports, and how an operand with no type of its own gets one — so no row has two answers, and a row whose operands have different known types still reports its right operand against its left one. When both operands are literals neither has a type to give and both are `Int` (§8), so `1 + 2 + n` with `n: U32` is `E0101` with `types.expected` `Int` and `types.found` `U32`, because `1 + 2` is decided before `n` is reached. A literal the other operand's type cannot hold is `WARP-E0203 literal-out-of-range` at the literal, and is not also `E0101`, because one mistake is one code. A `<<` or `>>` count is a `U32` whatever the value's type is, so a literal there takes `U32` and not its neighbour's type ([grammar.md](grammar.md) §5), and every other position that writes a type types a literal as the first bullet says ([decision 0025](decisions/0025-an-untyped-literal-operand-takes-the-other-operands-type.md)).
- `String` has no `+`. Text is built with interpolation (R13).

## 8. Inference

- Every parameter type and every return type is written (R6). A body never influences a signature, which is what lets an item's interface be digested without its body (G6).
- A local's type is inferred from its initializer: `let x = 1` is `Int`. A local is monomorphic; there is no local polymorphism, so `let id = first` is `WARP-E0204 ambiguous-generic` unless instantiated.
- A call's generic arguments are inferred from the argument types and, failing that, from the expected type. If both are silent, the call is `WARP-E0204` with a fix that writes `::<…>`.

## 9. Rendering

A type has one string form. Diagnostics carry it in `types.expected` and `types.found`, and the parity rule compares those strings exactly, so the form is part of the contract rather than a prettiness choice.

| Type | Rendered |
| --- | --- |
| a primitive or declared type | `Int`, `Header` |
| a type whose name is not unique from the reporting item | `header::Header` |
| a reference | `&Bytes`, `&mut List<Token>` |
| a tuple | `(U32, Span)`, `(U32,)`, `()` |
| a function value | `fn(&Bytes) -> Header` |
| a union | `Header \| BadMagic` |
| a generic instantiation | `List<Token>`, `Map<String, U32>` |

- Lifetimes and effects are not part of the rendering: they are erased at run time and declared in the signature respectively. A type printed from a diagnostic therefore never contains `'a` or `!io`.
- **The spaces are the spelling's own**, and each operator's spelling carries them: none after `&`, one after `&mut `, one on each side of `->` and of `|`, and one after every `,`, in a tuple and in a generic argument list alike. That is the convention [grammar.md](grammar.md) §8's printer rules fix, and the table above is this rule drawn out; where this prose and the table could be read apart, the table is the rule.
- **Parentheses are part of the rendering.** They appear in exactly these places: around a tuple, `(U32, Span)`, `(U32,)`, `()`; around a function type's parameter list, `fn(&Bytes) -> Header` and `fn() -> ()`; and around a `fn` type or a union in each of these four positions:
  - a tuple member: `((fn(Int) -> Bool), U32)`, `((Header | BadMagic), U32)`;
  - a generic argument: `List<(Header | BadMagic)>`, `List<(fn(Int) -> Bool)>`;
  - a reference's referent: `&(Header | BadMagic)`, `&(fn(Int) -> Bool)`;
  - a union's arm: `(fn(Int) -> Bool) | BadMagic`.
- **A `fn` type's return type takes no parentheses of its own.** The return runs to the end of the type, so `fn(A) -> T | E` is a function returning a union, and `(fn(A) -> B) | C` is a union of a function and a case ([grammar.md](grammar.md) §3). Nothing outside the places above is parenthesized — a parameter is already bounded by the parameter list's own parentheses — so the rendering of a union parameter is `fn(A | B) -> C` and never `fn((A | B)) -> C`. An implementation that follows this section produces the same bytes as any other.

## 10. Modules and visibility

- A module is a file. Its path is the file's path from the package root without the extension, with `/` as `::`: `lexer/scan.warp` is `lexer::scan` ([files.md](files.md) §2).
- Every file's first item is `module <path>`, and it must equal the derived path, or `WARP-E0303 module-path-mismatch`.
- Items are private to their module unless written `pub`. A private item used from another module is `WARP-E0304 private-item`.
- There is no `use`, no re-export, and no type alias: a name is written by its full `module::name` path. The cost is verbosity in `warpc`'s own source. The reason is R1 — an import is a second way to spell a name, and its scope is invisible from the item that uses it.
- A name that resolves to no item in scope is `WARP-E0102 unresolved-name`, whether it stands in a type, an expression, or a pattern ([grammar.md](grammar.md) §6).
- `std` is the one module no package declares: it is the module [`std/std.warp`](../std/std.warp) declares in `warp`, read from the commit a compiler's `SPEC.lock` names ([stdlib.md](stdlib.md) §1, [decision 0016](decisions/0016-std-is-one-file-in-the-pin.md)). It is always resolvable, it needs no declaration in the package that names it, and its name cannot be redefined ([files.md](files.md) §2). It holds only the operations a Warp program cannot express ([decision 0003](decisions/0003-the-standard-library-is-a-runtime.md)).

## 11. Deliberately absent

| Absent | Cost |
| --- | --- |
| Traits and impls | No shared interface across types, so the library supplies algorithms taking a comparator closure (`sort(l, cmp)`) instead of a `Comparable` bound. |
| Operator overloading | R9 already forbids it; arithmetic is arithmetic. |
| Subtyping and variance | None anywhere, so the checker has no variance rule to get wrong. |
| Type aliases | R1: one spelling per type. |
| Specialization | One meaning per generic item, which keeps the item digest meaningful. |
| Dependent and refinement types | Contracts carry the guarantees instead ([model.md](model.md) §10). |
| Implicit conversions | R9. |
| Method syntax | No `impl`, so there is nowhere for a method to live; `.len` is the only built-in field and the library is free functions. |

Each row can be added later without invalidating a program that compiles today: adding traits or methods accepts more programs and takes nothing away.
