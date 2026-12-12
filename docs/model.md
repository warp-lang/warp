# The execution model

**Status:** draft for review. Settles [design](design.md) Q4 and Q6, and states the value model no earlier document states.

[syntax.md](syntax.md) fixes the spellings and the [design](design.md) fixes the guarantees; neither says what a value is, when it is copied, when it is freed, or what can abort. An implementation has to answer all of that before it can check a program, and an answer invented inside a compiler is a language nobody reviewed. This document gives the answers by taking Rust's ownership discipline and cutting it to the smallest set of rules that keeps the guarantees checkable by a bootstrap compiler. Every cut is named with its cost, because a cut that is not written down gets made silently by an implementation.

## 1. Why ownership, and not a collector

Three properties a fleet needs, each of which a garbage collector gives up:

- **A check has a predictable cost.** An agent measuring "time from edit to diagnostic" (design H4) is measuring a process that ends. A collector's work lands in the tail, so the same edit costs a different amount depending on what ran before it. Ownership moves every cost into the compiler, where the agent can see it in the diagnostic and pay it once.
- **A resource is released where the code says so.** A toolchain holds files, sockets, and subprocess pipes. With deterministic drops, "closed" is a property of the program text rather than of a runtime that might never run.
- **There is no shared mutable state to reason about later.** Warp's first version has no threads. Ownership and exclusive borrows are what make adding them a library question instead of a language change.

The cost is a checker, and a checker is one of the two or three things every language pays for anyway.

## 2. Values: two kinds

A value is **copyable** or it **moves**, and nothing opts in.

| Copyable | Moves |
| --- | --- |
| `Bool`, `Int`, `U32`, `F64`, references, tuples of copyable values, and unions whose every case is copyable | everything else: `String`, `Bytes`, `List<T>`, `Map<K, V>`, declared types, function values |

- Passing a copyable value to a parameter or assigning it copies it. It may be used again.
- Passing or assigning anything else **moves** it. Using the source after the move is `WARP-E0201 use-after-move`, with a fix that inserts `.clone()`.
- **A reference is a value that copies.** `&T` and `&mut T` name a place and own nothing — the one pointer this language has, and not a raw one (§11) — so a copy is another handle to the same referent and the same borrow, not a second borrow: what a handle may do is §3's rules, which constrain the place rather than the handle. Nothing is copied out of the referent — a `String` behind a `&String` is still one `String` with one lifetime — and §5's rule that a reference is not dropped is unchanged.
- **A union copies when every case does.** A union holds one of its cases, so a copy of it copies the case it holds: a `U32 | Span` copies, and an error case carrying a `String` moves the union it is a member of, exactly as a movable member makes a tuple move. It is [types.md](types.md) §3's tuple rule applied to arms.
- `clone(x)` deep-copies any movable value. It is a builtin function, not a convention, so `warpboot` generates it for every declared type and neither compiler can disagree about what a clone is. Cloning is defined exactly because there is no interior mutability and no owning pointer beside the place's owner (§6, §11): a clone is a copy of everything reachable. `clone(x)` takes a movable value, not a reference: it cannot copy a value out of a live borrow, because passing `*v` moves out of the place the borrow protects and passing `v` clones the reference ([decision 0019](decisions/0019-nothing-copies-a-value-out-of-a-borrow.md)).
- There are **no partial moves**. Moving a field out of a struct is `WARP-E0202 partial-move`; clone the field instead. This is the first cut, and its cost is a clone where Rust would move one field.

## 3. Borrows

`&T` is a shared borrow and `&mut T` is an exclusive borrow. A borrow is created by `&place` or `&mut place`.

The rules are Rust's, with one simplification that makes them checkable per block instead of per program:

- **R1.** A borrow bound by `let` lives until the end of the enclosing block. A borrow that is a temporary — an argument, a method receiver, an index, a field access — lives until the end of the statement, except one taken to produce a value that holds no reference: that borrow ends when the value is produced, before the rest of the statement runs. So `values[values.len] = value` is accepted with `values: &mut List<T>`, because the `.len` produces a `U32`, which holds no reference, so its shared borrow is over before the assignment borrows `values` exclusively; `let x = &values[0]` followed by `push(values, v)` is still refused, because there `x` holds a reference. This is Rust's behavior before non-lexical lifetimes, with one departure: that rule keeps every temporary borrow to the end of its statement, and this one ends a copying read at the read. Every program rejected by it that Rust accepts is a program with a `let` that holds a borrow past its last use ([decision 0017](decisions/0017-a-copyable-read-ends-its-borrow-at-the-read.md)).
- **R2.** While a shared borrow is live, the place is not assigned, moved, or mutably borrowed.
- **R3.** While an exclusive borrow is live, no other borrow of the place is live and the place is not read, assigned, or moved directly.
- **R4.** A place is borrowed from the place, not from the value: `&s.field` borrows `s.field` and leaves the rest of `s` usable.
- **R5.** A reference may not outlive the value it refers to, and a function may only return a reference derived from its parameters or from program data (§4). A reference used after its referent has been dropped is `WARP-E0208 reference-outlives-referent`, and a reference a function returns that neither a parameter nor program data gives a lifetime to is `WARP-E0209 returned-reference-not-derived`.
- **R6.** Passing a `&mut` variable where `&mut T` is expected copies the reference — §2's copy, which is another handle to the same borrow and not a second borrow — which is why two consecutive calls taking `&mut x` are accepted. The callee and the caller hold one exclusive borrow between them, so R3 governs a use of the place through either handle.
- **R7.** An access through a reference — `r.field` (a field name or a tuple index), `r[i]`, `r.len` — borrows the place it denotes, which is in the referent and not in the binding that holds `r`. The borrow is shared when `r` is a `&T`, and shared when `r` is a `&mut T` too unless the access is itself the place being assigned, which borrows exclusively. It is a temporary, so R1 ends it — at the read when what the access yields holds no reference, and at the end of its statement otherwise — and what the access yields is [types.md](types.md) §3's rule.
- **R8.** `*r` on a `&T` or a `&mut T` is a place of the referent's type — the referent itself, not a copy of it — and it creates no borrow of its own: it uses the borrow `r` already holds, so R1–R3, R7, and [decision 0017](decisions/0017-a-copyable-read-ends-its-borrow-at-the-read.md) are unchanged. Reading it copies when the referent's type is copyable and moves when it is not (§2's table says which), and a move out of a live borrow is R2's refusal. `*r` on a `&mut T` is assignable (§6); `*r` on a `&T` is not. `*` on an operand that is not a reference is `WARP-E0101 type-mismatch`.

**A use of a place that its live borrow does not permit is `WARP-E0206 use-while-borrowed`**, and the diagnostic carries the place and the kind of the borrow that is live. R2's write, move, or second mutable borrow under a shared borrow and R3's read, move, or borrow under an exclusive one are one condition — a place used while it is still lent — so they are one code.

**What R1 costs:** a program that updates a value through a borrow and then reads it in the same block must end the borrow first, by scoping it, whenever the read yields a reference — `let x = &values[0]` before a later `push(values, v)` is refused for that reason. A read that copies is not one of those, which is what keeps the append idiom `values[values.len] = value` legal. The language accepts a superset later — non-lexical lifetimes — without changing any program that compiles today, which is the only direction a restriction may move.

**A reference always denotes a whole value.** There is no slice type, so there is no `&str` beside `&String` and no `&[T]` beside `&List<T>`. A compiler that wants a substring records a span and re-derives it, or copies. This is the second cut; it is the one most likely to be revisited, and giving it up is what keeps the type system to one reference form per type.

## 4. Lifetimes

- A reference's lifetime is a parameter: `fn first<'a, T>(l: &'a List<T>) -> &'a T`.
- Elision follows Rust's three rules: each elided parameter lifetime becomes its own parameter; if there is exactly one input lifetime it is the output's; if the receiver is `&self` or `&mut self`, its lifetime is the output's. Anything else must be written, except a reference into program data ([types.md](types.md) §7), whose lifetime is the program's and is never written.
- A declared type may hold references and then declares its lifetime parameters: `type Header<'src> { text: &'src String }`.
- **Program data has the lifetime of the program.** The `String` a string literal names ([types.md](types.md) §7) is owned by no scope and dropped by nothing, so a reference to it outlives every scope: R5 never refuses one, no lifetime parameter names it, and a function returns one as `&T` without writing a lifetime.
- Lifetimes are erased at run time. They are a checking device, not a runtime one.

## 5. Drops

- A value is dropped at the end of the scope that owns it, in reverse declaration order; fields are dropped in declaration order after their owner's body has finished with them.
- A reference is not dropped. Dropping everything that is not a reference is the whole rule.
- **There are no user-defined destructors in v1.** A file or process handle is a runtime-owned value whose drop closes it, and the toolchain provides no way to run code at drop. The cost: no RAII abstractions beyond the runtime's handles, which a compiler does not need.
- A value that is never dropped because the process exits is not an error. Exiting is not unwinding.

## 6. Mutation

- `let name = expr` binds immutably; `let mut name = expr` binds mutably.
- `place = expr` assigns; there is no compound assignment (`x = x + 1` is the one spelling, per R1). An assignment whose target is neither rooted in a `mut` binding nor reached through a `&mut` is `WARP-E0207 assignment-to-immutable`.
- Mutation happens through a mutable local or through an exclusive borrow. There is no interior mutability: no `Cell`, no `RefCell`, no shared counter that any two places in a program can write.

## 7. Function values

- A function value has a type, written `fn(A, B) -> R`, and a function or a closure produces one.
- **A closure does not escape the scope that creates it.** It may be passed to a call, for that call's duration. It captures by shared borrow, so a closure cannot mutate a captured local; a call that needs to mutate takes `&mut T` as a parameter instead.
- The cost: no stored callbacks, no event handlers, no iterator that owns a lambda. A compiler's use of functions is "apply this comparator" and "apply this visitor", both of which are calls. Adding escaped closures is a library and checker change, not a semantic one.

## 8. What aborts

A program aborts — the `panic` outcome — for exactly these reasons, and the list is exhaustive because there is no `unsafe`:

1. Integer overflow, integer division or remainder by zero, and a shift by the width of the type or more.
2. Index out of bounds, and a missing key in a `Map`.
3. A violated `requires` or `ensures` (§10), or a failed `assert` in an `example`.
4. Stack exhaustion from recursion.
5. A `std` call that fails in a way it does not report as a value.

**There is no `panic` effect tag.** Q4's proposed set contained one; it is removed because panic is reachable from every function (any `+` can overflow) and a tag that is on every signature carries no information. Aborting is instead a defined outcome of every function, and because §11 removes `unsafe` the list above really is the whole list. The declared effect set is `{io, net, rand}`.

## 9. Effects

- The tags are `io`, `net`, and `rand`. The set is closed; adding a tag is a language change, not a library one.
- Effects are **declared and not inferred**. Omitting one the body performs is `WARP-E0132 effect-not-declared`, with a fix that adds it.
- **Over-declaring is allowed.** A function may declare `io` before its body uses it; callers never change. This is deliberate: an effect a function might need is part of its interface, and forcing an interface edit plus every dependent edit for one call is exactly the churn the summary exists to avoid.
- A function's body may call only functions whose declared effects are a subset of its own.
- **The entry point is checked like any other function.** `main` ([files.md](files.md) §4) is a function like the one above, with no exemption: a `main` that performs `io` and declares none is `WARP-E0132 effect-not-declared`, with the same fix — add the effect to its signature — as any other function. What is unconstrained about it is the *set* it declares — files.md §4's "any effects" is any subset of the three tags — so over-declaring on `main` is the bullet above this one, not an exemption from it. The runtime provides the process's arguments and exit status; nothing else is ambient.

## 10. Contracts are checked at run time

- `requires` is evaluated on entry, with the parameters in scope. `ensures` is evaluated on every `return`, with the parameters and `result` in scope.
- A contract expression may call only functions that declare no effects and are not themselves contract-checked recursively; the checker rejects anything else. A contract may not have an effect, or checking it would be a program: a contract expression that calls a function declaring one is `WARP-E0401 effect-in-contract`, and one that calls a function which is itself contract-checked — it declares a `requires` or an `ensures`, or a function it calls is — is `WARP-E0402 contract-calls-checked-function`. That is the whole of what "recursively" covers above: the clause is refused wherever checking a contract is reachable from the call.
- **A contract expression has type `Bool`**, and one that does not is `WARP-E0101 type-mismatch`: a clause is evaluated to decide whether to abort, so nothing else can be its value.
- A violation aborts (§8). It is not an error value, because a precondition violation is a bug in a caller that the caller promised not to have.
- **No contract is proved.** The checker does not attempt to discharge a `requires` statically in v1; that is the largest postponed item in the design's §5 and its absence is stated here rather than discovered by a reviewer reading a green build.

## 11. There is no `unsafe` (settles Q6)

Q6 asked whether v1 needs an escape hatch so the standard library can be written. It does not, because there is almost no standard library: `std` holds only the operations a Warp program cannot express — the machine, the process, representation, and abort — and each exposes a checked signature ([decision 0003](decisions/0003-the-standard-library-is-a-runtime.md)). Everything else, from hashing to JSON to sorting, is Warp code under the rules in this document. `Map` hashes in the runtime because the checker reasons about hashability; `List` grows in the runtime; a file's contents arrive through `std`.

- No `unsafe` block, no raw pointer, no transmute, no unchecked indexing.
- A Warp program's safety properties are therefore total: the checker establishes them and nothing can opt out.
- The cost: nothing can be implemented in Warp that requires unchecked access to memory, so the few operations that need it stay outside the language, and moving one in later is a language change (an `unsafe` item, proved by its contract) rather than a file move.

## 12. Deliberately absent, and what each absence costs

| Absent | Cost |
| --- | --- |
| Non-lexical lifetimes | Some borrows must be scoped explicitly. Loosening later accepts more programs. |
| Slice and `&str` types | Substrings are spans or copies. |
| Partial moves | A clone where Rust would move a field. |
| Destructors | No RAII beyond runtime handles. |
| Interior mutability | Mutable state is threaded through `&mut` parameters. |
| Escaping closures | No stored callbacks. |
| Threads | None in v1; sound to add later because there is no shared mutable state. |
| Tail calls | Deep recursion can exhaust the stack, which aborts. |
| Static contract proof | Violations are found by running, not by checking. |
| `unsafe` | Some programs cannot be written at all. |

Each row is a decision with a way back: every one of them is a superset that accepts more programs or adds a form, so introducing one later never invalidates a program that compiles today.
