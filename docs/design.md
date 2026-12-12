# Warp design

**Status:** draft for review. Decides the shape of the toolchain; does not yet fix a grammar.

This is the document [warpc](https://github.com/warp-lang/warpc) is written against, together with [the toolchain API contract](toolchain-api.md). It says which of the [README](README.md) goals a first version keeps, the mechanism behind each, and what we are deliberately leaving out. Open questions are numbered at the end, and none of them should be settled by a compiler patch.

## 1. The claim, stated so it can fail

Warp's case is mechanical, not stylistic:

> A fleet of agents working on one codebase produces fewer merge conflicts, fewer failed edits, fewer wasted check cycles, and less reviewer time per useful change in Warp than in an existing language, because Warp's source representation makes those failures structurally impossible rather than merely discouraged.

Every phrase in that sentence is measurable against a baseline (§7). "You can do this in Rust too" is a fair objection right up to the point where the numbers move. If they don't move, it is the correct objection and the project has no reason to exist.

## 2. Why a language, and not a better toolchain

There is exactly one thing a language owns that a linter, formatter, LSP, or review bot cannot take away: **the source representation.**

In Python, Rust, Go, and TypeScript the source is text. That single fact, not the syntax, produces the failure modes in the README:

| What goes wrong for an agent | Because the source is text | What Warp changes |
| --- | --- | --- |
| Two agents editing different functions in one file conflict | A merge is line-based, and both edits land on nearby lines | A change is a patch against the tree; disjoint items never overlap |
| An edit applies three lines off and quietly does the wrong thing | A patch matches on surrounding text | An edit addresses an item by stable ID and fails loudly when that item has moved |
| A reviewer reads 400 lines to find one changed condition | Diffs are textual, so formatting and movement are noise | There is one printed form, so the diff is the semantic change |
| Every agent waits on a full build | The compilation unit is a file or a crate | The unit is an item, and results are shared across agents |
| An agent reads a vague error and guesses again | Diagnostics are prose written for a person at a terminal | Diagnostics are a versioned, typed interface with expected and found types and a fix |

None of the right-hand column is achievable by a tool bolted onto a text-based language, because the tool does not own the source. That is the whole argument for a new language, and it survives the observation that any general-purpose language can express the same programs.

**Text stays the storage form.** Git stores printed text; the toolchain derives the tree on every read, and the tree is never a committed blob. The verification is `parse(print(t)) == t` over the corpus, which makes the two forms equivalent by construction. This costs one real thing: merging between agents is the toolchain's job — `warpc` applies disjoint patches structurally and rejects same-item ones — so a merge performed outside it, by `git merge` or a hosting provider's merge button, degrades to a textual merge (Q1a). It buys back every editor, every reviewer, and every tool that is not Warp, and those are not negotiable: a language nobody can read is not a language for people reviewing it.

The corollary is the part that is genuinely new, and it is what "built in from the beginning" has to mean. Every language in use predates agents, so its agent support is a convention bolted onto a grammar that knows nothing about it: `AGENTS.md` beside the code, skills in a directory no compiler reads, tool manifests described in prose, examples in a test framework the language cannot see. None of that can be fixed by changing the syntax after the fact, because the syntax is already load-bearing for millions of files. Warp can put that surface inside the language — the instruction, the skill, the example, the effect, the precondition — so each is checked, addressed by ID, diffed against the code it governs, and visible in review.

## 3. What the model already knows, and what it doesn't

Warp's syntax is C- and Java-style on purpose. Models have seen braces, `if`, `for`, and `->` millions of times, and novelty in spelling is a cost paid on every token. But nobody should expect a model to be *better* at Warp than at Python because the keywords look familiar: exposure wins on fluency, and Warp's exposure is near zero.

The bet is sharper than "syntax shaped for agents":

> A model that has never seen Warp can be more effective in it after one diagnostic than it is in Python after years of exposure, because the toolchain says what is wrong, where, with what type, and the edit that fixes it — instead of a sentence and a line number.

That is testable, and §7 puts it in the benchmark. If it turns out false, the syntax is a decoration and the toolchain is the product, and the design should follow the toolchain wherever it leads. The rules that follow from this are in [syntax.md](syntax.md).

## 4. The guarantees

These eight are the product. Each is a property of the source representation, and each makes one class of agent failure impossible rather than inadvisable.

### G1. A change is a patch against the tree, not a region of text

**Mechanism.** The canonical tree is the unit of editing, diffing, and merging. An edit names an item and replaces a named part of it. Merging is structural, over item IDs: two patches to different items always compose, and two patches to the same item are reported as a conflict instead of interleaving silently.
**Removes.** Merge conflicts between disjoint work, and the "patch applied in the wrong context" class of silent breakage.
**Costs.** A tree serialization and a structural merge in the toolchain. Text editors stop being sufficient: only the toolchain may edit source.

### G2. Identity is a language feature

**Mechanism.** Every item — function, type, module member, constant — has an ID that survives renames, movement, and body changes, and is never reused. Edits, diagnostics, review comments, and tests all attach to it.
**Removes.** Edits that miss their target, review comments on moved code, and the reviewer's need to find what actually changed.
**Costs.** Deciding where IDs live (Q2), and making sure nothing in the toolchain depends on names.

### G3. There is exactly one printed form

**Mechanism.** One formatter, owned by the compiler, idempotent and total: every tree prints, so there is no "unformatted" state, and `parse(print(t)) == t` holds for every tree in the corpus.
**Removes.** Whitespace and line-wrap noise in review, and debates about formatting in changes written by agents that cannot be told apart from human style choices.
**Costs.** A printer that is genuinely total, which is more work than a pretty-printer.

### G4. Effects and contracts are checked

**Mechanism.** A signature declares its effects, its preconditions, and its error cases. The checker verifies that a body performs only declared effects, that callers satisfy callees' preconditions, and that every error case is handled or declared.
**Removes.** The runtime failure on a path the agent could not exercise, and the reviewer's need to reconstruct what a function may do by reading all of it.
**Costs.** Restricting effects to a declared tag set (Q4) and refusing the escape hatches that make checking optional (Q6).

### G5. Examples are tests

**Mechanism.** Examples attach to an item as part of the language. Changing the item re-runs them, and a broken example is a check failure, not a CI surprise.
**Removes.** The "tests are a separate, optional artifact" gap that lets an agent change behavior with no evidence attached.
**Costs.** The corpus becomes the acceptance test for the language, so its quality is now load-bearing.

### G6. Checking is per item and shared

**Mechanism.** A check is keyed by an item's own digest plus the digests of the interfaces it depends on. Results go into a content-addressed store that agents share, so N agents on one codebase cost about one build.
**Removes.** The per-agent full build, and the wall-clock cost of a fleet.
**Costs.** Interfaces must be exactly specified so a dependency digest is meaningful (Q3).

### G7. Diagnostics are a versioned interface

**Mechanism.** A diagnostic is a structured object: a stable code, a severity, a span by item ID, expected and found types, a canonical message template with parameters rather than free prose, and zero or more machine-applicable fix patches. The [contract](toolchain-api.md) specifies it.
**Removes.** Guess-and-compile. The same mistake always produces the same message, and the message carries the edit.
**Costs.** Discipline: no ad-hoc error strings anywhere in the implementation, ever.

### G8. The instruction surface is a language item

**Mechanism.** A module declares the instructions and skills that govern it — the scope, the items they apply to, the text — as declarations next to the code rather than as a file beside it. They carry IDs like any other item, so they are patched, checked, summarised, and reviewed together with the items they govern. A reference from an instruction to a function is resolved by the checker, and a skill that names a toolchain command the toolchain no longer has is a diagnostic rather than a stale paragraph.
**Removes.** Instruction drift — an `AGENTS.md` describing a function that was renamed, a skill calling a flag that was removed — and, more importantly, the instruction change that arrives buried in a large diff nobody read. An instruction change is a semantic change in the summary, so it cannot hide. Since instructions are input to agents, that visibility is also the security property: a change to an agent's instructions is reviewed like a change to its code.
**Costs.** Grammar surface, a scope model that must not turn a codebase into prompt soup, and a discipline the ecosystem does not have yet: everyone who writes instructions for agents starts writing them where the compiler can see. A repository-level `AGENTS.md` remains, for humans and for tools that do not speak Warp.

## 5. What the first version keeps

The README has eight goals. The first version keeps the ones that make the claim in §1 true, and names the cost of postponing the rest.

| README goal | First version | Why |
| --- | --- | --- |
| 1. Parallel authorship | yes — G1, G2, G6 | The reason to exist |
| 2. Structural editing | yes — G1, G3 | Removes the largest share of review noise |
| 3. Errors that name the fix | yes — G7 | Removes the largest share of wasted agent cycles |
| 4. Contracts in signatures | yes, reduced: declared effects, preconditions, error cases — no dependent types, no refinement types | The checking that pays for itself immediately |
| 5. Semantic review | yes — a change summary generated from the tree diff | The artifact a reviewer reads instead of the diff |
| 6. Traceability | yes, as change metadata rather than a language feature | Cheap if the change record exists (§8 of the contract) |
| 7. Fast, incremental checking | yes — G6 | Multiplies with the size of the fleet |
| 8. Native performance | **later** | See §6 |
| — (not in the README list) Instruction surface | yes, module-scoped — G8 | It is the difference between supporting agents and being built for them |

Postponing goal 8 does not gut the language: an interpreted Warp still removes textual merges and vague errors. But native codegen determines the backend, which is the single largest engineering cost in the project, and it is the goal that pays back agent productivity last.

## 6. The backend fork

The options, and what each costs:

- **Tree-walking evaluator first, native backend later behind the same IR.** The checker becomes end-to-end testable in weeks, and the contract becomes real before any machine code exists. The risk is that the IR turns out to be shaped by the evaluator rather than a backend.
- **Cranelift immediately.** Native from the start, fast compile times, but every check experiment waits on a backend that is 10× the work of the checker.
- **LLVM.** Best peak codegen, slowest builds, heaviest integration. For a language whose selling point is iteration latency, the wrong first choice.

Recommendation: the evaluator first, over a backend-neutral IR, with Cranelift as the first native target and LLVM only if benchmark results demand it. The order matters more than the target, because the contract is the product.

This section is about `warpc`'s eventual backend. The bootstrap compiler is a separate artifact with its own, smaller requirement — enough Warp to run `warpc` — and which backend it needs is the subject of [decision 0001](decisions/0001-bootstrap-compiler-in-rust.md).

## 7. How we will know it works

Five hypotheses, each with a metric that can be measured on existing languages today:

| | Hypothesis | Metric | Baseline |
| --- | --- | --- | --- |
| H1 | Disjoint work stops conflicting | Median merge conflicts per 100 agent changes touching one shared module | Go, Rust, Python, TypeScript |
| H2 | Edits land where they were aimed | Share of agent edits that apply *and* preserve intent, judged by a hidden test per task | same |
| H3 | Fewer guesses | Median check cycles to first green | same |
| H4 | Iteration is faster | p50 and p95 time from edit to diagnostic | same |
| H5 | Review is cheaper | Median reviewer minutes per accepted change; share of changes where the reviewer's only reading was the semantic summary | same |

The benchmark runs before the grammar is frozen, because it is the only thing that can tell us which guarantee to make stronger — and because a language for agents that has never been measured against agents is a hypothesis wearing a specification.

## 8. Recommended order

1. The benchmark harness, and baseline measurements on two existing languages.
2. This design and the toolchain contract.
3. The grammar specification: the smallest surface that satisfies the contract.
4. The tree and patch prototype: round-trip, IDs, structural merge, printer idempotence.
5. The checker, with effects and contracts.
6. The backend.

Steps 1 and 2 can run at the same time, and step 4 should start early enough to keep step 3 honest: a grammar that cannot be printed and re-parsed as a tree is not a grammar we can promise anything about.

## 9. Open questions

**Q1 — Settled: text is the storage form.** Git stores printed text; the tree is derived on every read and is never a committed blob, verified by `parse(print(t)) == t` over the corpus. What this costs is that structure is enforced by the toolchain rather than by the file format: agent-to-agent merging runs through `warpc` (contract §3), and a merge done outside it degrades to a textual one.

**Q1a — Settled: CI verifies the merge.** Three options: `warpc` ships a git merge driver, which keeps today's flow but is bypassed whenever a hosting provider merges textually; branches merge only through the toolchain and the hosting side refuses anything else; or CI verifies the merge instead of performing it, re-deriving both sides' patches structurally and failing when the textual result differs from the structural one. The third is the only one that works behind a GitHub merge button, and it weakens G1 from "overlapping edits cannot merge" to "an overlapping merge is caught before it lands". The third option is chosen: the toolchain derives both sides of a merge structurally, applies them to the merge base, and fails the merge when the printed result differs from the text the merge produced. G1 therefore reads "an overlapping merge fails before it lands" rather than "an overlapping merge cannot happen". The mechanism, its costs, and what would reverse it are in [decision 0004](decisions/0004-merges-are-verified-not-performed.md).

**Q2 — Settled: derived IDs, with a record file per item.** An ID is derived from the identity an item was born with, and its record — one small file in `ids/`, committed with the repository — carries the four facts that derivation reads, its kind and the module, name, and ordinal it was born with, beside the name and module it has now, so a rename or a move rewrites one file and no other agent's edit touches it, and neither can change the ID it holds. Derivation, the record format, and what a clone reproduces are in [identity.md](identity.md). The cost is stated there too: a rename made by editing text outside the toolchain leaves its record naming the old place, and is refused rather than read as a deletion and a birth ([decision 0012](decisions/0012-a-record-is-the-identity.md)).

**Q3 — Settled: the item.** The interface digest it costs is defined in [identity.md](identity.md) §7: a signature digest with every declared type it names replaced by that type's representation digest, so a field added to a type invalidates its users and a body change invalidates only its own item.

**Q4 — Settled: a declared tag set, `{io, net, rand}`.** Effects are declared and never inferred, over-declaration is allowed, and `panic` is not a tag: every function may abort, so a tag on every signature would carry no information. The exhaustive list of abort reasons, and the argument that it is exhaustive, are in [the execution model](model.md). Effect rows and handlers are not in a first version.

**Q5 — Settled: yes, on one scheme.** The language and the contract are independently versioned semantic versions: a contract version declares the language version it was cut against and applies to that version and every later one, so a client pins the contract and never tracks syntax. The same rule lets the specification describe a feature before it exists, marked with the version it is planned for, which is what makes a roadmap meaningful. See [versions.md](versions.md).

**Q6 — Settled: there is no `unsafe`.** The standard library's behaviour is not written in Warp: its declarations are Warp source ([stdlib.md](stdlib.md) §1) and the primitives behind them live in the runtime, exposing only checked operations, so a Warp program has no way to opt out of checking. Porting a library into Warp later needs an `unsafe` item proved by its contract, which is a language change rather than a file move. Reasoning in [the execution model](model.md).
