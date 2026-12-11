# The test cases

Each directory here is a case whose program the language rejects, and whose
`expected.json` lists every diagnostic the compiler produces for it, exactly
([corpus.md](../docs/corpus.md) §3). Accepted programs live in
[`examples/`](../examples/) instead.

## Which codes have a case

The `0xxx` class is the codes a compiler can produce before or while it builds a
tree: file conditions, lexical ones, and the shape of the items and expressions.
Sixteen of them are reachable today and each has a case here; the rest need a
package root.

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

## Where a parse diagnostic points

A diagnostic about an item points into the item's printed form, and a diagnostic
about a file points into the file's bytes ([contract §6](../docs/toolchain-api.md)).
Parse diagnostics point into the file for now, because the tree holds no spans
([grammar.md](../docs/grammar.md) §7) and the printer that recomputes an item's
span arrives with milestone 4. Every expected file here says `span.file`; none
says `span.item`. That changes once there is a printer, and it changes in the
pull requests that add it, not silently.

## Changing an expected file

There is no `--update` flag, on purpose: an expected file changes in the pull
request that changes the behavior, so the change is reviewed as a change to what
the specification requires ([corpus.md](../docs/corpus.md) §4). A case is wrong
in exactly one way, so its expected file should hold exactly one diagnostic —
except where two codes are decided by the same bytes, which is why the file
lists every diagnostic and not only the one the case is named after.
