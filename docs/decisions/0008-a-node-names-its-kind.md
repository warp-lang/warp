# 0008. A node names its kind, and a path is its segments

**Status:** proposed for review. Closes the gap filed as [#94](https://github.com/warp-lang/warp/issues/94), and settles the three disagreements filed as [#91](https://github.com/warp-lang/warp/issues/91) in favour of the writer, which [grammar.md](../grammar.md) §7's table now follows. Moves no contract version: the objects a client receives keep their keys, and a subtree — which [0007](0007-a-patch-carries-canonical-subtrees.md) makes the canonical node — is finally given the shape it was already being sent with.

## Decision

§7 named nodes and, for eleven of them, fields. It now defines what a node is and what every key holds:

- **A node is an object, and a node that can be one of several names itself with `kind`, first.** Its value is the node's name in §7's table — `fn`, `int`, `ref_mut`. Every item, statement, expression, pattern, type, and pattern literal carries one. A node with a single production carries none: its position in the tree already says what it is, and a tag that repeats the position is a key every writer must spell and no reader needs. The two alternations that are an object with one key are the exception and are written that way: a type parameter is `{"lifetime": "'a"}` or `{"type": "T"}`, and a string part is `{"text": …}` or `{"expr": …}`.
- **A module path is an array of its segments.** `module a::b` is `["a", "b"]`, and a type's or a name's path is written the same way.
- **Every key is always present.** A part the source does not have is `null`; a list with nothing in it is `[]`. No key is ever omitted, so "keys in the order the table lists them" can be checked without knowing which parts a tree happens to carry.
- **A string is its text, not its source.** Doc lines lose their `//`, a remark and a `text` lose their `//` or their quotes, an example's name loses its quotes; escapes are resolved. A lifetime keeps its `'`. An integer is a JSON number. A list is in source order, top to bottom for doc text.
- **One production, one name.** The statement kinds are §4's productions with `_statement` dropped — `let`, `assign`, `expr`, `return`, `break`, `continue` — so §7's `expr_stmt` becomes `expr`.
- **The table follows the writer where it had drifted.** `type` has `fields` and `variants`, never a `struct` key: a struct is the type whose `variants` is empty, and with a boolean its fields would have no key at all. `examples` is on every item that can own an example, which is every item except `instruction` and `skill`. `cast`, which §5 and §8 rule 10 already had, is a node.
- **`name` and `path` are one production split by its length.** §5's `path` matches a bare identifier, and the tree writes that as `name`; two or more segments are a `path`. It is the one production with two nodes, and its alternative is priced below.

## Why

Each shape in §7 was judged by three tests: a second implementation can produce byte-identical output from the text alone; the shape is minimal, with no key that is derivable and no node that only saves its writer a branch; and it survives the corpus and the contract — a client computing an `expect` digest and a client sending a subtree.

- **Two implementations have to agree byte for byte.** [`repositories.md`](../repositories.md) §4 makes their contract objects compared exactly, and the tree is not an object they can differ on politely: the digest of a tree is a hash of these bytes, so a key that one writer omits and another writes as `null` is a digest that differs with nothing to decide which is right.
- **The digest is the wire.** [0007](0007-a-patch-carries-canonical-subtrees.md) makes a patch's subtree the canonical node, so one definition serves the client's `expect`, the client's edit, and both compilers. A shape that §7 does not state is a wire format that does not exist, and the first client to write a subtree invents it.
- **The writer was already hashing shapes the table could not describe.** Of the 43 items in the corpus, all 43 carry a `kind` §7 did not mention; 10 — every `type`, `error`, `const` and `primitive` — carry an `examples` list its rows did not have; 5 carry an `expr` statement its row called `expr_stmt`; and one carries a `cast` that had no row. A second implementation written from §7 alone would disagree with `warpboot` on every item in the corpus.
- **Silence is what lets a shape drift.** The table was written a day before the writer, and the writer filled the gaps it found. Three of those fillings were guesses the table could not check, and one of them — `struct` — would have been wrong if it had been followed. Writing the shape down is what makes the next gap visible as a gap.

## Consequences

- **`grammar.md` §7** gains the discriminator rule, the always-present rule, the value and path rules, and a table row for every node, with each key and what it holds. The canonical serialization paragraph is unchanged.
- **[0006](0006-a-remark-belongs-to-the-node-it-ends.md)'s "serializes with the field absent"** is read by this record as "with the value `null`", because a key that is sometimes missing makes the key set a function of the program and makes 0007's refusal of an unknown key undecidable against a missing one. To that extent the sentence is superseded, and 0006 is not edited.
- **`warpboot`'s writer is unchanged** and now checkable: it already emits these shapes, and the check is that the keys of every node in the corpus are exactly the keys §7 lists, in that order.
- **0007's decoder** is written against this table, and its property — decoding an item's canonical bytes reproduces the item — is the test that the table and the writer are one shape rather than two.
- **`identity.md`** needs no edit: §5 hashes "exactly these bytes" and §7 is what defines them.
- **The corpus is unaffected.** No case changes meaning, and no test in `warp` or `warpboot` encodes a literal digest, so no expected value moves.

## Alternatives considered

- **A module path as one string, `"a::b"`.** Rejected: the grammar's `path` is a sequence of identifiers, and a string makes every reader split it, every writer decide it, and the separator a character a segment can never contain. The array is the production and needs no rule.
- **A node as a positional array** — `["fn", true, "f", …]` — alone or beside the object. Rejected: 0007's `signature` and `body` parts are key subsets of an item, and a position has no subset; and an unnamed key cannot be refused by name when it is wrong.
- **`kind` on every node, including `file` and `example`.** Rejected: a tag whose only possible value is the position it already occupies. The one thing it would buy — one uniform node shape — is not worth a key in every digest.
- **A `struct` boolean on `type`.** Rejected: it is derivable from `variants`, and it leaves the fields of a struct with no key. Following §7's row as written would change the digest of all six `type` items in the corpus and leave `Header`'s two fields unrepresentable.
- **`expr_stmt`.** Rejected: the other five statement kinds are the production minus `_statement`; `expr_statement` minus `_statement` is `expr`, and one row out of six is not a reason to keep a suffix the other five do not have. Following §7 as written would change the digest of the 5 corpus items that hold an expression statement.
- **Omitting an absent key instead of writing `null`.** Rejected: a decoder would have to tell "absent because the writer is older" from "absent because the client forgot it", which 0007 settles by refusing an unknown key; and the key set would vary per tree, so "the keys in this order" stops being a property of the node.
- **One `path` node for both a name and a path.** The closest alternative, and the smaller tree: it removes a node that is derived from another by length alone, and removes the one rule that makes a production have two nodes. Its cost is that every item digest containing a bare name changes — 22 of the corpus's 43 items — along with the writer, the parser, the printer, and the decoder being written against 0007. This record keeps two nodes because those bytes are already hashed and a decoder is in flight against them; the alternative is the change that would supersede it, and that price is the whole of what it costs.

## What would reverse this

One `path` node holding one segment or several. Nothing else in this record survives that change differently: the discriminator, the always-present rule, the segment array, and the three table corrections are independent of it. Two other things would reverse a part of it rather than the whole: a wire format that is not JSON — the shapes survive, their encoding does not, and §7's canonical serialization paragraph is where that would change; and a node whose position stops determining its shape, which would put `kind` on every node.

## What it binds

Both compilers' writers and readers; any client that computes an `expect` digest or builds a subtree; the corpus walk that checks §7 against a writer; and every digest, revision root, and check-cache key the contract derives from these bytes. It does not bind the diagnostic catalog, the patch's five parts, or the identity preimages, which are [0007](0007-a-patch-carries-canonical-subtrees.md), [`toolchain-api.md`](../toolchain-api.md) §4, and [`identity.md`](../identity.md) §2.
