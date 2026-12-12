# 0022. A reference is copyable, and a union copies with its cases

**Status:** proposed for review. Closes [#227](https://github.com/warp-lang/warp/issues/227). What it settles is the two values [model.md](../model.md) §2's table classified in neither column: a reference, and a union. It decides that a reference is a value that copies — it is a pointer that owns nothing, and §3's borrow rules constrain it rather than ownership — and that a union is copyable exactly when every one of its cases is, which is [types.md](../types.md) §3's tuple rule applied to arms. Moves no contract version: no object [toolchain-api.md](../toolchain-api.md) describes changes shape, and the rendering [types.md](../types.md) §9 fixes is untouched. Moves no language version: `VERSION` reads `0.1.0`, the whole specification as it stands and implemented nowhere ([roadmap.md](../roadmap.md) §2), and no grammar form is added, removed, or retyped. Moves no digest: copyability is in no node, so no node's keys or values change. Adds no code and retires none: a reference that copies never raises `WARP-E0201 use-after-move`, a union whose every arm copies never does either, and the codes that name a move out of a live borrow (`WARP-E0206 use-while-borrowed`) and a mismatched operand (`WARP-E0101 type-mismatch`) are unchanged. Changes no corpus case here: no accepted case passes a reference twice or holds a union of copyable cases, and the cases that demonstrate the rule are [#230](https://github.com/warp-lang/warp/issues/230), which land with the checker that first implements it ([diagnostics.md](../diagnostics.md) §5's order).

## The question

[model.md](../model.md) §2 says a value is copyable or it moves, and its table names the copyable values — `Bool`, `Int`, `U32`, `F64`, and tuples of copyable values — and the movable ones — "everything else: `String`, `Bytes`, `List<T>`, `Map<K, V>`, declared types, function values". A reference is a value (§2–§5 drop none, and §5's rule is "a reference is not dropped"), and so is a union ([decision 0002](0002-error-cases-in-the-return-type.md) rule 6: "error values are ordinary values otherwise — they may be stored in a field, collected in a `List`, and re-wrapped"). Neither appears in either column, so "everything else" is the only sentence that classifies them, and it classifies them as moving.

Two documents notice the gap and do not fill it:

- [Decision 0019](0019-nothing-copies-a-value-out-of-a-borrow.md) says "whether a reference is itself a copyable value is not retyped here".
- R6 gave a reborrow to `&mut` alone: "Passing a `&mut` variable where `&mut T` is expected reborrows it for the length of the call". If a shared reference moves, `let r = &x` is consumed by the first call that takes `r` by value, and the program may pass `r` again only by writing `&*r` or by deriving a second borrow with `&x` it already had.

The gap is already costing an implementation: `warpboot`'s type model reads "everything else" as moving for both (`warpboot`#78, `Type::is_copyable`), and the use-after-move check (`warpboot`#84), the borrow rules (`warpboot`#85), and every corpus case that passes a bound reference twice inherit that reading. An implementation that reads the table the other way disagrees with it on the first such program, and nothing in the specification says which is wrong.

## Decision

**A reference is copyable. A union is copyable exactly when every one of its cases is.**

- **A reference copies.** `&T` and `&mut T` are values, and a value of either copies rather than moves. A reference is a pointer that names a place and owns nothing — it is not a raw pointer (§11) and not an owner — so a copy is another handle to the same referent and the same borrow, not a second borrow, and what a handle may do is §3's rules, which constrain the place and not the binding that holds the handle. §5 drops no reference and §4 gives it a lifetime; there is no ownership question left for §2 to answer, so §2 answers only that it copies.
- **Nothing copies the referent.** A copy of a reference does not copy the value it points at. A `String` behind a `&String` is still one `String` with one lifetime, and R2 and R3 refuse a use the borrow does not permit whichever handle performs it.
- **R6 follows from the copy instead of standing beside it.** Passing a `&mut` reference where `&mut T` is expected copies the reference, which is why two consecutive calls taking `&mut x` are accepted. The copy is the same borrow, so the callee and the caller hold one exclusive borrow between them and R3 governs a use of the place through either handle. R6's observable rule is unchanged; only its mechanism is.
- **A union copies when every case does.** The rule is [types.md](../types.md) §3's tuple rule applied to arms: "Tuples are copyable when every member is." A union of copyable values is copyable, and a copy of it copies the case it holds. A union with any movable case — an error value carrying a `String`, say — moves, exactly as a tuple with a movable member moves.
- **The table states both.** §2's copyable column gains "references" and "unions whose every case is copyable"; the moves column keeps `String`, `Bytes`, `List<T>`, `Map<K, V>`, declared types, and function values, and nothing else.

## Why

- **A reference is the one value whose copy duplicates nothing an owner must drop.** Every movable value in §2 moves for one reason: a copy would duplicate storage that something must free ([model.md](../model.md) §5's "dropping everything that is not a reference is the whole rule"). A reference holds no storage and is never dropped, so a copy frees nothing and leaks nothing. Classifying it as movable charges the program a rebuilt borrow (`&*r`) for a cost that cannot exist.
- **R6 already assumed the copy and wrote down a different mechanism.** The reborrow sentence exists to make a `&mut` usable after it has been passed. If a `&mut` moved, the natural spelling would be that passing it consumes it and the caller writes `&mut *r`; the language instead makes the passed reference usable again, which is what a copied handle does. Copyability makes that one rule everywhere instead of a special case for calls.
- **A union is a tuple with names, and §3 already decided the tuple.** A union of `A` and `B` holds an `A` or a `B`, exactly as a tuple holds an `A` and a `B`; whether a copy duplicates storage is the same question about the members either way. "Tuples are copyable when every member is" is the rule, and a second sentence for unions that said anything else would be one rule per form.
- **It accepts strictly more programs.** No program this rule refuses was accepted before it: a reference that copied may now be used again, and a union of copyable cases copies. The direction a restriction may move is the one that accepts more ([model.md](../model.md) §3's cost paragraph says the same about non-lexical lifetimes).
- **It is the sentence two implementations can check.** The alternative leaves "everything else" to be read, and it has already been read both ways. A table row is a rule a checker applies without judgement.

## The alternatives that lost

- **Both stay in the moves column, named.** It is the smaller edit — one clause — and it costs the language a spelling for the ordinary program `let r = &x; f(r); g(r)`, where the caller must reborrow with `&*r` or derive a second borrow. It also leaves R6 as a second mechanism that exists only for calls.
- **A reference moves, and R6 gains a shared-reference reborrow.** The issue offers it. It keeps "everything else" true for references and adds a rule only a pass by value needs, and it makes `let s = r` move, which is the case a reader hits first.
- **`&T` copies and `&mut T` moves.** It is Rust's classification, and it costs R6: the reborrow sentence stays as the mechanism for `&mut`, so the language keeps two answers to "what happens when I pass this reference", split by mutability. A generic `fn f<R>(r: R)` has no way to know which it received, and §5 has no bounds to ask.
- **A union is copyable when any case is.** A copy of a union copies the case it holds, so a union with one movable case would have to copy a movable value. No rule does that, and the tuple already refuses the same reading.

## What would reverse this

- **A copy of a `&mut` handle that R2 or R3 can observe against another.** The rule rests on "one borrow, many handles". If a future threading model or a dereference rule lets two handles of one exclusive borrow make a program observable in a way Rust's non-`Copy` `&mut` refuses, then `&mut T` moves and R6's reborrow returns as the mechanism. Nothing in the language as it stands can observe it: there are no threads, no interior mutability, and no place where a copy of a handle is distinguishable from the handle.
- **A union whose copyability could not be decided per item.** If a union's copyability depended on the instantiation rather than the declaration — the shape [decision 0021](0021-a-map-key-is-not-a-type-parameter.md) refuses for a `Map` key — a per-item check could not apply the rule. §5's uniform instantiation is what keeps it applicable.

## What this does not decide

- **Whether a declared type with only copyable fields copies.** §2's table puts every declared type in the moves column, and [decision 0018](0018-a-dereference-denotes-the-referent.md) relies on it. A field-wise copyability for declared types is a separate rule about ownership; this record does not add it, and the union rule is §3's tuple rule for arms, not a claim that a declared type copies when its fields do.
- **Which types are hashable.** [#217](https://github.com/warp-lang/warp/issues/217) owns the tuple, collection, reference, and function-type gap in §6's hashability rule. This record does not touch hashing; a copyable reference is not thereby hashable.
- **A `&String`'s owned copy.** [#209](https://github.com/warp-lang/warp/issues/209) owns it. A reference that copies gives no way to reach the `String` behind it, which is [decision 0019](0019-nothing-copies-a-value-out-of-a-borrow.md)'s subject and stays refused.

## What it binds

- **[model.md](../model.md) §2**: the table's two columns gain references and copyable unions, with bullets stating the copy of a handle, the copy of a union, and the referent that is not copied.
- **[model.md](../model.md) §3 R6**: passing a `&mut` copies, the copy is the same borrow, and the two-consecutive-calls consequence is unchanged.
- **[types.md](../types.md) §3**: the References bullet says a reference is copyable, and the Unions bullet gains "A union is copyable when every member is", the sentence the Tuples bullet already has.
- **`warpboot` and `warpc`**: each classifies `&T`, `&mut T`, and a union of copyable members as copyable, and a union with a movable member as movable. `warpboot`#78's `Type::is_copyable` is the implementation this record contradicts, and the use-after-move check that lands with it is the one that must change.
- **[#230](https://github.com/warp-lang/warp/issues/230)**: the corpus cases this rule implies — a reference passed twice, and the same bound passed twice in one call — land with the checker that implements the rule.

## Consequences

- **`let r = &x; f(r); g(r)` is accepted.** A shared reference may be passed any number of times, and a `&mut` may be passed twice in one call: the two arguments are one borrow.
- **A copy of a `&mut` handle is not a second borrow.** `f(r, r)` is accepted, and R3 refuses neither argument, because R3 refuses a second borrow and there is one borrow here. The cost is that a program may hold two handles to one exclusive borrow; nothing in this language can observe the difference, and the reversal condition above is what would matter if something could.
- **`WARP-E0201 use-after-move` no longer fires for a reference used after it was passed**, which is what `warpboot`#78's reading currently does and what the check that lands must stop doing.
- **No expected diagnostic moves in the corpus.** No accepted case passes a reference twice or holds a union of copyable cases, so no `expected.json` changes; the cases that do are [#230](https://github.com/warp-lang/warp/issues/230).
