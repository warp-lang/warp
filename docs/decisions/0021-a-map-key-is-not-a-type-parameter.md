# 0021. A `Map` key may not be a type parameter

**Status:** proposed for review. Closes [#168](https://github.com/warp-lang/warp/issues/168). Settles the one case `types.md` §6's key rule did not classify: a `Map<K, V>` whose key is a type parameter. §5's list of the operations a generic body may use — moving, borrowing, storing, matching, and `.len` where the parameter is a container — does not include hashing, so nothing tells the checker that an instantiation can be hashed. A declaration keyed by a parameter therefore accepts an instantiation whose type cannot be hashed, which is unsound. The answer is `WARP-E0302 unhashable-key` at the declaration. Moves no contract version: `E0302`'s condition, template, parameters, and fix column do not change, and the rule was already "a key type must be hashable"; what becomes real is that the condition is reachable from a declaration. Moves no language version: `VERSION` reads `0.1.0`, the whole specification as it stands and implemented nowhere ([roadmap.md](../roadmap.md) §2), and no grammar form is added, removed, or retyped. Moves no digest: the two edited items are in `examples/forms`, an unregistered package ([corpus.md](../corpus.md) §3), so no ID and no `expected.json` names them. Adds no code and retires none.

## The question

`types.md` §6: "A key type must be hashable, and hashability is structural rather than trait-based: every primitive is hashable, and a declared type is hashable when all of its fields are." §5: "There are **no bounds**. A generic body may use its parameters only through the operations every type has: moving, borrowing, storing, matching, and the built-in `.len` where the parameter is a container."

Hashing is not on §5's list, and a parameter has neither fields nor a bound for the checker to inspect. So `type Cache<K, V> { entries: Map<K, V> }` — `examples/forms:5`, an accepted case — has no classification: either `WARP-E0302` fires on the declaration or §6's rule has not been applied.

[#168](https://github.com/warp-lang/warp/issues/168) framed the fork: either a parameter key is not hashable, and `examples/forms` is corrected to a concrete key with `Cache` losing `K`; or hashability joins the operations a parameter has — a bound by another name — and §5 must say it, with its cost.

## Decision

**A type parameter is not hashable, and a `Map` whose key is one is refused at the declaration.**

- Hashability is structural (§6): a primitive has it, a declared type has it when every field does, and a parameter has neither the fields nor a bound that would let the checker decide. §5's list is the whole of what a generic body may assume, and hashing is not on it.
- The refusal is `WARP-E0302 unhashable-key` at the declaration that writes the parameter in key position — the `type` item, or the `fn` item whose signature writes `Map<K, …>`. That item is where the requirement is promised; a call site is not.
- A concrete key is unaffected: every primitive, and every declared type whose fields are all hashable, still keys a `Map`.
- A parameter used as a `Map`'s **value** is unaffected: `Map<String, V>` uses `V` only as a stored value, which §5 allows.
- Instantiation is uniform (§5): a generic item means the same thing at every instantiation, so a declaration cannot be accepted on the strength of the instantiations a program happens to use.

## Why

- **A parameter key needs an operation the parameter does not have.** It is the same shape [decision 0019](0019-nothing-copies-a-value-out-of-a-borrow.md) refuses for copying a generic value out of a borrow: the body wants something §5's operation set does not give it, and the answer is a bound the language does not have. Here the corpus has a one-line repair, so the language stays smaller.
- **The declaration is where the unsoundness starts.** If `Cache<K, V>` is accepted, `Cache<Holder, V>` with `type Holder { cb: fn(Int) -> Int }` is an instantiation the checker promised is sound while the hash it needs does not exist — and `Map<Holder, V>` itself is `WARP-E0302`. One of the two must be refused, and the declaration is the one that can be refused without knowing the program.
- **The check is per item.** §5's uniform instantiation and G6's per-item check mean a validity that depends on which instantiations exist has no place to live; refusing at the declaration is the only point at which the promise is made.
- **The corpus repair keeps what the example teaches.** `Cache` still declares a type parameter and a `Map` field, and `collect` still takes the cache by shared borrow and the list by exclusive borrow. Only the key becomes concrete.

## The alternatives that lost

- **Hashability joins the operations a parameter has.** It is a bound by another name: `fn f<K>(m: Map<K, V>)` would assert that every instantiation can be hashed, and a non-hashable instantiation would fail at the instantiation rather than at the declaration. §5 refuses bounds by design, and this record does not reopen it.
- **A written bound, `type Cache<K: Hashable, V>`.** The same operation set, spelled. It is the bounds system this record names as what would reverse it, and it is its own decision.
- **Refuse at the use and accept the declaration.** The declaration *is* the use: a `type` item's key is as much a promise as a `fn` item's. A checker that accepted `Cache<K, V>` and refused every instantiation would have accepted an item no program can use.
- **Check hashability per instantiation across the program.** It makes validity depend on every instantiation that exists, which §5's uniform meaning and the per-item check cannot express: the same program would check differently after adding a call.
- **Leave the rule silent and call `examples/forms` wrong.** Then §6's rule is not applied to the one case that tests it, and `WARP-E0302` has a condition nothing reaches from a declaration — the state #168 reports.

## What would reverse this

- **A bounds system.** `type Cache<K: Hashable, V>` would declare the requirement where the type is written; the declaration would then be sound and `Map<K, V>` legal for a parameter bounded that way. This is the reversal [decision 0019](0019-nothing-copies-a-value-out-of-a-borrow.md) names for copying a generic value out of a borrow, and it is not this record.
- **A hash every type has.** If hashing were defined for every type — including function values and collections — a parameter key would be sound without a bound. Nothing defines one, and defining one is a language change that buys a hash for types that have none.

## What this does not decide

- **`Map`'s operations' spelling.** [#167](https://github.com/warp-lang/warp/issues/167) owns it.
- **Whether a tuple, a collection, a reference, or a function type is hashable.** §6's sentence names primitives and declared types only; that gap is filed as [#217](https://github.com/warp-lang/warp/issues/217).
- **Which span `E0302` carries at a declaration.** The contract's span rule ([decision 0005](0005-a-span-names-an-item-or-a-file.md)) decides that for every code.

## What it binds

- **[types.md](../types.md) §5** gains the bullet that a parameter is not hashable, and §6's key bullet says the same and names the code.
- **`examples/forms`**: `type Cache<V> { entries: Map<String, V> }`, and `collect<'a>(cache: &'a Cache<Int>, into: &'a mut List<Int>) -> ()`.
- **[diagnostics.md](../diagnostics.md) §3's `E0302` row is unchanged**: its condition, template, parameters, and fix column are the rule this record applies. What changes is that the condition is now reachable from a declaration.
- **`warpboot` and `warpc`**: each refuses a `Map` keyed by a type parameter at the `type` or `fn` item that writes it, and accepts every concrete key §6 classifies.

## Consequences

- **A generic function cannot take a `Map` keyed by one of its parameters.** To write one, the key is instantiated in the signature.
- **`examples/forms` keeps its teaching** with `K` gone: `Cache` is still a generic declared type with a `Map` field, `apply` is still a generic function, and `collect` still appends what iteration yields through an exclusive borrow. The key is a `String`, which §6 classifies. `collect` loses its own `K` as well, and its element type is `Int` because the value it appends is a copy ([decision 0018](0018-a-dereference-denotes-the-referent.md), [decision 0019](0019-nothing-copies-a-value-out-of-a-borrow.md)); with the key concrete there is no parameter left for it to be generic over.
- **No expected diagnostic moves.** `examples/forms` is unregistered, so the edit moves no ID and no `expected.json`.
