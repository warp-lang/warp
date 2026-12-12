# The test cases

Each directory here is a case whose program the language rejects, and whose
`expected.json` lists every diagnostic the compiler produces for it, exactly
([corpus.md](../docs/corpus.md) §3). Accepted programs live in
[`examples/`](../examples/) instead.

## Which codes have a case

The `0xxx` class is the codes a compiler can produce before or while it builds a
tree: file conditions, lexical ones, and the shape of the items and expressions.
Eighteen of them are reachable today and each has a case here; the rest need a
package root. `E0101` holds six of the eighteen, one per position
[types.md](../docs/types.md) §3 and §7 name, because the fix property proves one
fix at a time: a case holding two `E0101`s would still see the code firing after
either fix. `E0203` is the first case from outside the class: `0028` pins a
literal operand of a binary operator that the other operand's type cannot hold,
which is [types.md](../docs/types.md) §7's literal-operand rule and not a
position that writes a type ([#245](https://github.com/warp-lang/warp/issues/245)).

| Code | Template | Case |
| --- | --- | --- |
| `WARP-E0001` | `bad-escape` | [`0001-bad-escape`](0001-bad-escape/) |
| `WARP-E0002` | `unexpected-semicolon` | [`0002-unexpected-semicolon`](0002-unexpected-semicolon/) |
| `WARP-E0003` | `misplaced-comment` | [`0003-misplaced-comment`](0003-misplaced-comment/) |
| `WARP-E0004` | `empty-effect-set` | [`0004-empty-effect-set`](0004-empty-effect-set/) |
| `WARP-E0005` | `mixed-type-body` | [`0005-mixed-type-body`](0005-mixed-type-body/) |
| `WARP-E0006` | `orphan-example` | [`0006-orphan-example`](0006-orphan-example/) |
| `WARP-E0008` | `missing-body` | [`0008-missing-body`](0008-missing-body/) |
| `WARP-E0009` | `not-utf8` | [`0009-not-utf8`](0009-not-utf8/) |
| `WARP-E0010` | `byte-order-mark` | [`0010-byte-order-mark`](0010-byte-order-mark/) |
| `WARP-E0011` | `missing-final-newline` | [`0011-missing-final-newline`](0011-missing-final-newline/) |
| `WARP-E0012` | `invalid-character` | [`0012-stray-carriage-return`](0012-stray-carriage-return/) |
| `WARP-E0016` | `missing-module-declaration` | [`0016-empty-file`](0016-empty-file/) |
| `WARP-E0017` | `unknown-character` | [`0017-unknown-character`](0017-unknown-character/) |
| `WARP-E0018` | `unterminated-string` | [`0018-unterminated-string`](0018-unterminated-string/) |
| `WARP-E0019` | `unexpected-token` | [`0019-unexpected-token`](0019-unexpected-token/) |
| `WARP-E0020` | `unclosed-delimiter` | [`0020-unclosed-delimiter`](0020-unclosed-delimiter/) |
| `WARP-E0101` | `type-mismatch` | [`0022-type-mismatch-argument`](0022-type-mismatch-argument/), [`0023-type-mismatch-return`](0023-type-mismatch-return/), [`0024-type-mismatch-let`](0024-type-mismatch-let/), [`0025-type-mismatch-condition`](0025-type-mismatch-condition/), [`0026-type-mismatch-arithmetic`](0026-type-mismatch-arithmetic/), [`0027-type-mismatch-no-cast`](0027-type-mismatch-no-cast/) |
| `WARP-E0103` | `argument-count-mismatch` | [`0021-argument-count-mismatch`](0021-argument-count-mismatch/) |
| `WARP-E0203` | `literal-out-of-range` | [`0028-literal-operand-out-of-range`](0028-literal-operand-out-of-range/) |

## Which codes do not, and why

A code with no case is a code nothing can produce yet. The reason is written
here rather than left to be rediscovered, because a missing case and a case that
was never wanted look the same from a directory listing.

| Code | Template | Why there is no case yet |
| --- | --- | --- |
| `WARP-E0007` | `chained-comparison` | Needs a comparison whose operand is a comparison, which is a rule about a parsed expression rather than about the shape of one. |
| `WARP-E0013` | `bad-file-name` | Decided by a file's path inside a **package**, which needs a package root and a manifest ([files.md](../docs/files.md) §2). Nothing names a package yet: `check` takes a list of files. |
| `WARP-E0014` | `duplicate-module` | Same: two files derive one module path only relative to a package root. |
| `WARP-E0015` | `unknown-manifest-key` | Needs to read a `warp.toml`, which nothing does yet. |

Each of these gets its case in the pull request that makes the code reachable —
a case and the behavior it demands land together ([corpus.md](../docs/corpus.md)
§7).

## Where a diagnostic points

A diagnostic about an item points into the item's printed form, and a diagnostic
about a file points into the file's bytes ([contract §6](../docs/toolchain-api.md)).
Which shape a case's expected file says is decided by what raises the diagnostic:

- `0001` to `0020` say `span.file`. They are raised while the file is read,
  before a tree exists, so there is no item to point into ([grammar.md](../docs/grammar.md) §7).
- `0021` to `0028` say `span.item`. The checker raises them against an item, and
  an item's span is an offset into that item's printed form, which is why each
  also carries an `item` ID ([contract §6](../docs/toolchain-api.md)).

A case that moves from one shape to the other changes in the pull request that
moves it, not silently.

## Changing an expected file

There is no `--update` flag, on purpose: an expected file changes in the pull
request that changes the behavior, so the change is reviewed as a change to what
the specification requires ([corpus.md](../docs/corpus.md) §4). A case is wrong
in exactly one way, so its expected file should hold exactly one diagnostic —
except where two codes are decided by the same bytes, which is why the file
lists every diagnostic and not only the one the case is named after.
