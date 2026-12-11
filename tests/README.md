# The test cases

Each directory here is a case whose program the language rejects, and whose
`expected.json` lists every diagnostic the compiler produces for it, exactly
([corpus.md](../docs/corpus.md) §3). Accepted programs live in
[`examples/`](../examples/) instead.

## Which codes have a case

The `0xxx` class is the codes a compiler can produce before it has a tree: file
conditions and lexical ones. Nine of them are reachable today and each has a
case here; the rest need a parse or a package root.

| Code | Template | Case |
| --- | --- | --- |
| `WARP-E0001` | `bad-escape` | [`0001-bad-escape`](0001-bad-escape/) |
| `WARP-E0002` | `unexpected-semicolon` | [`0002-unexpected-semicolon`](0002-unexpected-semicolon/) |
| `WARP-E0009` | `not-utf8` | [`0009-not-utf8`](0009-not-utf8/) |
| `WARP-E0010` | `byte-order-mark` | [`0010-byte-order-mark`](0010-byte-order-mark/) |
| `WARP-E0011` | `missing-final-newline` | [`0011-missing-final-newline`](0011-missing-final-newline/) |
| `WARP-E0012` | `invalid-character` | [`0012-stray-carriage-return`](0012-stray-carriage-return/) |
| `WARP-E0016` | `missing-module-declaration` | [`0016-empty-file`](0016-empty-file/) |
| `WARP-E0017` | `unknown-character` | [`0017-unknown-character`](0017-unknown-character/) |
| `WARP-E0018` | `unterminated-string` | [`0018-unterminated-string`](0018-unterminated-string/) |

## Which codes do not, and why

A code with no case is a code nothing can produce yet. The reason is written
here rather than left to be rediscovered, because a missing case and a case that
was never wanted look the same from a directory listing.

| Code | Template | Why there is no case yet |
| --- | --- | --- |
| `WARP-E0003` | `misplaced-comment` | Needs items: it is decided by where a `//` sits relative to an item ([grammar.md](../docs/grammar.md) §2.1). Lexing knows nothing of items. |
| `WARP-E0004` | `empty-effect-set` | Needs an item's clause list — a parse. |
| `WARP-E0005` | `mixed-type-body` | Needs a `type` body — a parse. |
| `WARP-E0006` | `orphan-example` | Needs the item an `example` binds to — a parse. |
| `WARP-E0007` | `chained-comparison` | Needs an expression tree — a parse. |
| `WARP-E0008` | `missing-body` | Needs an item — a parse. |
| `WARP-E0013` | `bad-file-name` | Decided by a file's path inside a **package**, which needs a package root and a manifest ([files.md](../docs/files.md) §2). Nothing names a package yet: `check` takes a list of files. |
| `WARP-E0014` | `duplicate-module` | Same: two files derive one module path only relative to a package root. |
| `WARP-E0015` | `unknown-manifest-key` | Needs to read a `warp.toml`, which nothing does yet. |
| `WARP-E0019` | `unexpected-token` | Needs a parse. |
| `WARP-E0020` | `unclosed-delimiter` | Needs a parse. |

Each of these gets its case in the pull request that makes the code reachable —
a case and the behavior it demands land together ([corpus.md](../docs/corpus.md)
§7).

## Changing an expected file

There is no `--update` flag, on purpose: an expected file changes in the pull
request that changes the behavior, so the change is reviewed as a change to what
the specification requires ([corpus.md](../docs/corpus.md) §4). A case is wrong
in exactly one way, so its expected file should hold exactly one diagnostic —
except where two codes are decided by the same bytes, which is why the file
lists every diagnostic and not only the one the case is named after.
