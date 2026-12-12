# 0020. The entry point is checked like any other function

**Status:** proposed for review. Closes [#166](https://github.com/warp-lang/warp/issues/166). What it settles is whether [model.md](../model.md) §9's subset rule reaches `main`: it decides that it does, with no exemption, that [files.md](../files.md) §4's "It may declare any effects" is true and constrains only the *set* the entry point declares, and that §9's "`main` may declare any subset" is the sentence that was wrong, because it reads as an exemption. Moves no contract version: `WARP-E0132 effect-not-declared` already carries this condition in [diagnostics.md](../diagnostics.md) §3, and neither its template, its parameters, nor its fix changes — no object gains, loses, or retypes a field, and a row that names the entry point names a condition its wording already covered. Moves no language version: `VERSION` reads `0.1.0`, the whole specification as it stands, implemented nowhere ([roadmap.md](../roadmap.md) §2), and no grammar form is added or removed — the entry point is §2's `fn` ([grammar.md](../grammar.md) §2) and its effect clause is every other function's. Moves no digest: no node's keys or values change. Adds no code and retires none: the refusal is `E0132`. Changes no corpus case: nothing produces `E0132` yet, and the entry-point case lands with the behavior that first raises it ([diagnostics.md](../diagnostics.md) §5).

## The question

`model.md` §9 stated the rule twice, and the two readings differ:

> - A function's body may call only functions whose declared effects are a subset of its own.
> - `main` may declare any subset. The runtime provides the process's arguments and exit status; nothing else is ambient.

[files.md](../files.md) §4 says of the entry point "It may declare any effects, and may return a union". Read together, a `main` that calls `std::read_file` and declares no `effect {io}` is legal under the second and third sentences and illegal under the first. [diagnostics.md](../diagnostics.md) §3 gives `WARP-E0132` the condition "a body calls a function whose effects are not a subset of its own" and did not say whether the entry point is exempt — and that condition is what a compiler implements, so a checker had to choose, and the choice would then have been what a client depended on.

The choice was also blocking: `warpboot`'s unit for `E0132` could not write the entry-point case the code needs, because under one reading the program it would hold is accepted.

A search of `docs/` for the claim finds it in exactly two documents, §9 and `files.md` §4, and nothing else states or implies an exemption: [corpus.md](../corpus.md) §1 names `fn main(args: &List<String>) -> Int` without an effect clause and says nothing about one; [stdlib.md](../stdlib.md) §2 says the process is not a function (`main`'s two parameters are the whole process surface) and gives `read_file`, `write_file`, `stdout_write`, and `stderr_write` the `io` tag; [roadmap.md](../roadmap.md) §3.3's milestone 6 says effects are "declared, never inferred, over-declared freely ([model.md](../model.md) §9)" with no exception; [decision 0002](0002-error-cases-in-the-return-type.md) is about the union `main` may return, not about its effects. Of the two sentences that could be read as an exemption, only §9's was one: `files.md` §4 never speaks about calls.

## Decision

**The entry point is checked like any other function.** `main`'s body may call only functions whose declared effects are a subset of `main`'s own; a `main` that performs `io` and declares none is `WARP-E0132 effect-not-declared`, with the fix that adds the effect to its signature, exactly as for any other function.

- **`files.md` §4's "It may declare any effects" is true.** The set `main` declares is unconstrained — any subset of `io`, `net`, and `rand` — and over-declaring on the entry point is §9's over-declaring bullet like anywhere else. The sentence is about the signature, beside "may return a union", and says nothing about which calls the body may make.
- **§9's "`main` may declare any subset" is deleted.** As an exemption it contradicts the bullet above it; as a restatement of what the set may hold it is §4's, and it stands beside the rule it was overriding.
- **`diagnostics.md` §3's `E0132` row names the entry point**, so the condition a compiler implements cannot be read either way.

`model.md` §9 now reads:

> - **The entry point is checked like any other function.** `main` ([files.md](../files.md) §4) is a function like the one above, with no exemption: a `main` that performs `io` and declares none is `WARP-E0132 effect-not-declared`, with the same fix — add the effect to its signature — as any other function. What is unconstrained about it is the *set* it declares — §4's "any effects" is any subset of the three tags — so over-declaring on `main` is the bullet above this one, not an exemption from it. The runtime provides the process's arguments and exit status; nothing else is ambient.

## Why

- **A signature that does not say what the program does is the one a reader trusts most.** The entry point is the single item every runnable program has. Exempting it would make the program's own effect set invisible in the source: a reviewer reading `main` would learn what it computes and not what it reaches, and every later tool that reads a signature to decide what a program may do — a summary, a sandbox, a cache key over effects — would need a second rule for the one function it can rely on least.
- **The sentence's own justification argues for being checked.** "The runtime provides the process's arguments and exit status; nothing else is ambient" says what the entry point does *not* have to declare: arguments and an exit status are not effects. It is the reason `main` declares nothing when it only computes, and it says nothing about the `io` its body performs. Read that way the sentence never was an exemption, which is why deleting the reading costs no fact.
- **The fix already exists and is the honest one.** `E0132`'s fix adds the effect to the signature and promises the diagnostic stops firing, which it does on `main` as on any other function. An exemption would also need a second sentence in two documents and a code that fires conditionally on a module path, which is a rule about `main` living in a checker.
- **`main` is not special in the grammar or the tree.** It is §2's `fn` with a block, and its effect clause is the one [`grammar.md`](../grammar.md) §2 gives every function; a checker that special-cased module `main` would be reading a path as a rule.

## The alternatives that lost

- **The entry point is exempt, and both documents say so with the reason.** It is the reading [#166](https://github.com/warp-lang/warp/issues/166) put beside this one, and its cost is the first bullet of *Why*: the effects a program performs would stop being derivable from any signature it holds, and the one item a reader can always find would be the one whose interface says least. It is also the larger change — two documents gain a sentence and `E0132` gains a condition that depends on where an item stands.
- **Delete §9's sentence and leave `files.md` §4 alone, saying nothing anywhere.** The issue came from `§4`'s sentence being readable as an exemption; leaving both silent leaves the next reader to make the same choice.
- **Let `diagnostics.md`'s `E0132` row decide.** A catalog row is where a condition is written down for a compiler, not where a language rule lives; the rule belongs in the model, and the row follows it.
- **Make the exemption a warning instead of a refusal.** Under-declaring on `main` is the same mistake as under-declaring anywhere else, and a warning would let a program run on a signature that does not say what it does.

## What would reverse this

- **A runtime that supplies the effect.** If the runtime performed `io` on `main`'s behalf — printing the value it returned, or reading its arguments from a file — then `main` would genuinely not need to declare it, and the exemption would be a fact about the runtime rather than a hole in checking. [stdlib.md](../stdlib.md) §2 does not: the `io` functions are `primitive fn`s `main` calls like any other.
- **An entry point that is not a `fn`.** Then §2's function rule would not reach it textually, and §4 would need an effect rule of its own.

## What this does not decide

- **What `main`'s signature may otherwise hold.** The union return type is `files.md` §4's and [decision 0002](0002-error-cases-in-the-return-type.md)'s, untouched.
- **Whether an effect set is summarised anywhere a client reads.** The contract's summary counts effects added to a signature ([toolchain-api.md](../toolchain-api.md) §7); whether a program's effect set is reported as a whole is not this record's.
- **Which corpus cases `E0132` gets, and when.** The entry-point case belongs in `tests/` and lands with the checker that produces it ([diagnostics.md](../diagnostics.md) §5, [corpus.md](../corpus.md) §7); nothing in this repository produces `E0132` today.

## What it binds

[model.md](../model.md) §9, [files.md](../files.md) §4 as a sentence about the set alone, and `diagnostics.md` §3's `E0132` row. It binds `warpboot` and `warpc`: each checks `main`'s body against `main`'s declared effects like any other function, and reports `WARP-E0132 effect-not-declared` carrying the effect and the callee. It binds no digest, no revision, no contract version, and no corpus case.

## Consequences

- **`model.md` §9** states the rule once: its last bullet is the entry point's, and the sentence that read as an exemption is gone.
- **`files.md` §4** is unchanged. Its sentence is about the set the entry point declares, which this record does not restrict, and it never spoke about calls.
- **`diagnostics.md` §3**'s `E0132` row says the entry point is not exempt.
- **No rule is added.** §9's subset rule is applied to an item it always named — a function's body — and no other refusal changes.
- **No corpus case and no page.** Nothing produces `E0132` yet; both land with the behavior that does.
