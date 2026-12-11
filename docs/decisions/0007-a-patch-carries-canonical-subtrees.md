# 0007. A patch carries subtrees in the canonical form

**Status:** proposed for review. Closes the gap filed as [#89](https://github.com/warp-lang/warp/issues/89). Resolves the first open question of [toolchain-api.md](../toolchain-api.md) §11. Moves no contract version: §10 says an addition does not break a client, and every object here gains content it already had a place for.

## Decision

A patch names a part of an item and replaces it with a **node** ([grammar.md](../grammar.md) §7), and the wire form of that node is exactly the canonical serialization — the same object, keys in §7's order, read as JSON. One shape serves both directions: what a client sends and what [identity.md](../identity.md) §5 hashes are the same bytes, so a client can compute the digest its edit must `expect` without a second encoding.

The five parts §4 of the contract names have these shapes:

| `replace` | The node |
| --- | --- |
| `item` | the item's own object, `kind` first |
| `signature` | the item's interface keys for its kind: `fn` → `public`, `name`, `type_params`, `params`, `returns`, `effects`, `requires`, `ensures`; `primitive` → `public`, `name`, `type_params`, `params`, `returns`, `effects`; `const` → `public`, `name`, `ty`; `type` → `public`, `name`, `type_params`; `error` → `public`, `name`; `instruction` and `skill` → `name`, `for` |
| `body` | the node that holds the item's body: `fn` → a block; `const` → an expression; `type` → `{"fields": […], "variants": […]}`; `error` → `{"fields": […]}`; `instruction` and `skill` → `{"text": "…"}` |
| `docs` | an array of strings, one per line of doc text |
| `examples` | an array of example objects |

- **A `primitive` has no contract clauses to declare**, so its signature stops at `effects`: [grammar.md](../grammar.md) §2 says a primitive "carries no contract clauses: there is no body for a precondition to guard", and §7 gives it no `requires` or `ensures`. Listing them here would have made the one shape this table defines for a primitive a `WARP-E0504 malformed-subtree` under its own rule that an unknown key is refused.
- **`signature` is the interface identity.md §7 already defines** — parameters, return type, effects, contract clauses, type parameters, and visibility — so a signature edit is exactly an interface change, and the check cache keyed by the interface digest invalidates on it and on nothing else.
- **`append` adds to the end of an array part.** It is legal for `examples` and for nothing else: appending a field to a struct is not a replaceable part, because a field is not on the list.
- **`new` carries a whole `item` node**, the same object as `replace: "item"`.
- **A part an item does not have is not replaceable.** `body` on a `primitive` (its implementation belongs to the toolchain), `examples` on an `instruction` or a `skill` (they are not items with examples), and `signature` on nothing — every kind has one.
- **An unknown key is refused, not ignored.** §10 requires a client to ignore fields it does not know in a *response*, where the toolchain is the one that may be newer. A subtree is a request: a client that sends a key the compiler does not know has made a mistake, and applying the rest of the node would apply a patch that is not the one the client wrote.

## Rejections are diagnostics of their own class

`5xxx` was unallocated. It becomes the class for a request the toolchain refused, in the same code space and under the same stability rule as every other diagnostic ([diagnostics.md](../diagnostics.md) §2), because a client already has to handle `WARP-` codes and a second vocabulary is one more thing to get wrong.

| Code | Template | Fires when |
| --- | --- | --- |
| `WARP-E0501` | `unknown-item` | the edit names an ID no item in the package has |
| `WARP-E0502` | `expectation-mismatch` | the item's digest is not the `expect` the edit carried |
| `WARP-E0503` | `not-replaceable` | the part cannot be replaced on that kind, or `append` was used on one |
| `WARP-E0504` | `malformed-subtree` | the node is not the shape its part has: an unknown key, a missing one, or the wrong kind of value |
| `WARP-E0505` | `name-in-use` | a `new` item's kind and name are already taken in that module by an item that is not retired |
| `WARP-E0506` | `module-has-no-tree` | the edit's target module could not be read into a tree at all, so nothing can be applied to it |

A rejection names the edit it came from, carries `current` — the item as it is now, in the canonical form — so a client can retry without re-reading, and carries no `fix`: a fix is a repair to code, and none of these is about code.

## Why

- **One encoding, not two.** §11's second bullet already chose JSON for the wire "with a canonical byte encoding defined before anything hashes a tree the clients did not produce". That encoding now exists ([grammar.md](../grammar.md) §7). Defining a second shape for requests would be a second thing to keep in agreement, and the first place a client's digest would disagree with the toolchain's.
- **`signature` is not a new concept.** [identity.md](../identity.md) §7 needs an interface digest for the check cache, and the signature is that interface. Naming the same set of keys in the patch's replacement language is what makes "an interface equals a signature" true in both documents rather than in one.
- **The `5xxx` class is where a refusal belongs**, and it is the only class left. Putting these in the `0xxx`–`4xxx` classes would file a bad request next to a bad program, and a client would have no way to tell "your code is wrong" from "your patch was wrong" without reading the template.

## Consequences

- **toolchain-api.md §4** lists the five parts, says a subtree is a canonical node, and gives the response a shape: the new revision, each edit's digest, and any rejection.
- **toolchain-api.md §11** loses its first bullet; tree serialization on the wire stops being open for the reason that it is now defined.
- **diagnostics.md §3** allocates `5xxx` and its table names the six codes.
- **`warpboot`** gains a decoder that is the exact inverse of its canonical writer, and a property over the corpus asserts it: decoding an item's canonical bytes reproduces the item. `patch` then rejects with these six codes, and refuses a node it cannot decode rather than dropping what it does not understand.
