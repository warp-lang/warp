# Versions

**Status:** draft for review. Settles [design](design.md) Q5 and replaces the contract's integer version with a scheme that can describe a feature before it exists.

The project has two things to version and, until now, one and a half schemes. The contract carries an integer that moves only on a breaking change ([toolchain-api.md](toolchain-api.md) §10). The grammar was to be "versioned later and separately", which is a promise rather than a scheme. And nothing in either says how a client learns which language a contract speaks, or how the specification can name a feature it has decided but not built.

## 1. Two versions

- **The language version** covers everything a program is written against: the grammar, the type system, the execution model, the standard surface, and the conditions a program can be refused for — the conditions, not the codes that name them.
- **The contract version** covers everything an agent exchanges: the objects in [toolchain-api.md](toolchain-api.md), their fields, their codes and templates, and the transports that carry them.

They are independent, and the independence is the point: a summary can gain a field without any program changing, and a syntax addition that changes no object can land without a client noticing. A code sits on the contract's side: it is the name of a report, not a rule, so adding one changes no rule about which programs are valid — a warning refuses nothing, and an error reports a condition some rule already refuses — and it moves the contract's version alone (§2, §7).

## 2. One scheme, for both

Both are semantic versions, `MAJOR.MINOR.PATCH`, and the meaning of each part is the same idea on each side: what was valid before.

| Part | Language | Contract |
| --- | --- | --- |
| `MAJOR` | A program that was valid is no longer valid. | A client that worked no longer works. |
| `MINOR` | An addition: more programs are valid, and every program that was valid still is. | An addition: a field, a code, a method, a transport. Nothing is removed or retyped, and clients ignore what they do not know. |
| `PATCH` | Nothing about validity changes: a clarification, a corrected example, a row added to a table that already implied it. | No object changes at all. |

- **A change that is both is a `MAJOR`.** Removing a syntax form while adding another is breaking, whatever the net count.
- **A `PATCH` may not be observed by any program or client.** If an implementation could behave differently under two patches of one version, they were two `MINOR`s.

## 3. Before 1.0.0

The language is at **0.1.0**: everything in this repository is specified and nothing is implemented. While the major is `0`:

- **`MINOR` may break.** The design stage does not spend a major version on each change to a language nobody runs; it says so here rather than pretending increments are compatible.
- **`1.0.0` is the first version that promises compatibility in the ordinary sense** — the first at which a program valid at `1.0.0` is valid at every `1.x.y`, and at which the contract's `1.x` is what a client can pin.

The contract does not get that latitude: it is at `4.0.0` because it is a published interface even though no implementation ships yet, and [decision 0005](decisions/0005-a-span-names-an-item-or-a-file.md) is the first change to pay for it — a shape change with no implementations and no clients still moved the major, rather than being excused as a pre-release edit.

[Decision 0009](decisions/0009-a-pattern-names-a-case-the-way-a-type-does.md) is the second. §6's `pattern` gained the qualified form, and §7's pattern `variant` node carries a `path` where it carried a `name` ([grammar.md](grammar.md) §7) — a field removed and retyped, so the contract moved from `2.3.0` to `3.0.0` in that decision's own pull request. What moved with the number: the header of [toolchain-api.md](toolchain-api.md), the `contract` field of every example object in it, [corpus.md](corpus.md) §3's example, [roadmap.md](roadmap.md) §2's sentence, and the sixteen `tests/*/expected.json` files. A client that read `variant.name` is the client this major is for.

Nine codes catalogued after that cut ([#193](https://github.com/warp-lang/warp/issues/193)) are the third: one move took the contract from `3.0.0` to `3.1.0`, and the language did not move with it, because §7 prices a code as the contract's. It moved the same places 0009's did — the header of [toolchain-api.md](toolchain-api.md) and the `contract` field of every example object in it, [corpus.md](corpus.md) §3's example, [roadmap.md](roadmap.md) §2's sentence, and the sixteen `tests/*/expected.json` files.

One code catalogued since ([#135](https://github.com/warp-lang/warp/issues/135)) is the fourth: `WARP-E0402 contract-calls-checked-function` took the contract from `3.1.0` to `3.2.0`. It moved the same places the moves above did, and this document's three statements of the current version, which every move rewrites. The language did not move with it either: §1's rule is that a code names a condition a rule already refuses, and [model.md](model.md) §10 already refused the call `E0402` reports.

`4.0.0` is the fifth, and it pays for two changes to when a code fires: `toolchain-api.md` §6 calls that breaking, and §7 prices a code's meaning changed as the major. The first is `WARP-E0209 returned-reference-not-derived`: [PR #213](https://github.com/warp-lang/warp/pull/213) made program data a source of a returned reference's lifetime, so the code no longer fires for a function that returns a reference into it ([model.md](model.md) §4). That narrowing shipped without a move, which is the miss this paragraph repairs. The second is `WARP-E0505 name-in-use`: [decision 0023](decisions/0023-list-and-map-are-reserved-names.md) makes a `type` or an `error` named `List` or `Map` take a name the built-in collection holds in every module, so the code now fires at a source declaration as well as at a `new` or a `rename`. The two together take the contract from `3.2.0` to `4.0.0`, and it moved the same places the moves above did, and this document's three statements of the current version. The language did not move with it: the second change refuses a program that used to be valid, and `VERSION` still describes the whole specification as it stands, implemented nowhere, which is [#225](https://github.com/warp-lang/warp/issues/225)'s reading of [decision 0021](decisions/0021-a-map-key-is-not-a-type-parameter.md)'s narrower key rule; no grammar form is added, removed, or retyped, because the declaration parses and the checker refuses it.

## 4. Compatibility between the two

Every contract version declares the language version it was cut against, and applies to that version and every later one:

```
contract 4.0.0  requires language 0.1.0
```

- A contract version applies to `requires` and **every language version after it**, until a later contract version says otherwise. A client pins the contract and never has to track the language.
- A toolchain implements one language version, named by its `SPEC.lock` ([repositories.md](repositories.md) §3), and says which contract versions it speaks.
- A client that asks for a major the toolchain does not speak is refused loudly rather than answered with an approximation ([toolchain-api.md](toolchain-api.md) §10).
- A language change that changes an object must move both versions, the contract first: the object exists before the syntax that produces it can be relied on.

## 5. Planned features

The reason the versions are independent is this: the specification may describe a feature before it is implemented, so the design is reviewable as a design rather than discovered as a patch.

- A feature that is decided but not released is written in the document where it belongs, with a status line naming the version it is planned for:

  ```
  **Status:** planned for 0.2.0.
  ```

- **A planned feature is not part of any released version.** An implementation must not accept it, and a corpus case for it lands with the release it belongs to, because the corpus is the acceptance test for what exists ([corpus.md](corpus.md) §7).
- A planned feature that is dropped is deleted, not marked abandoned: a specification that keeps a history of its own intentions stops being a description of the language.
- Everything planned appears in the [roadmap](roadmap.md), and everything in the roadmap appears here, marked. The two are checked against each other when a version is released.

## 6. Where the versions live

| Version | Where |
| --- | --- |
| Language | `VERSION` at the root of `warp`, one line: `0.1.0`. A compiler's language version is the commit its `SPEC.lock` names, so the file states the language that commit speaks — the code catalog the commit also holds is the contract's (§1). |
| Contract | The header of [toolchain-api.md](toolchain-api.md): `**Contract:** 4.0.0`, and the `contract` field of every request and response. |

- A change that moves a version moves it in the same PR that changes the behavior, and updates the roadmap row in the same PR.
- `VERSION` is read by CI to check that a corpus case's `expected.json` names a contract version that exists ([corpus.md](corpus.md) §3).

## 7. What moves what

| Change | Language | Contract |
| --- | --- | --- |
| A new syntax form that changes no object | `MINOR` | — |
| A new diagnostic code | — | `MINOR` |
| A field added to a summary, a diagnostic, or a response | — | `MINOR` |
| A code retired | `MINOR` | `MINOR` |
| A field removed or retyped, or a code's meaning changed | `MINOR` | `MAJOR` |
| A standard function added to `std`, or a primitive `fn` gained or changed | `MINOR` | — |
| A standard function removed | `MAJOR` | — |
| An effect tag added | `MINOR` | — |
| A corrected example or a clarification | `PATCH` | — |
| A new document about an existing behavior | `PATCH` | — |
| A planned feature, not yet released | — | — |
