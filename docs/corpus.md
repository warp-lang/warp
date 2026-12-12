# The corpus

**Status:** draft for review. Defines what a case is, how an expected result is recorded, and what "compared exactly" means. Depends on [grammar.md](grammar.md), [identity.md](identity.md), and the [contract](toolchain-api.md).

[repositories.md](repositories.md) makes `examples/` and `tests/` the acceptance test for every repository in the project, and the parity rule compares two implementations "item for item, code for code, span for span, fix for fix". Neither directory exists and nothing says what a case looks like, so there is nothing to accept and nothing to compare. This document supplies both, and it is short on purpose: a corpus that is hard to add a case to is a corpus that stops growing.

## 1. A case is a directory

```
examples/header/
    header.warp
examples/lexer/
    warp.toml
    lexer.warp
    scan.warp
tests/0001-effect-not-declared/
    header.warp
    expected.json
```

- A case is a directory of `.warp` files, and it is a package ([files.md](files.md) §3). A case that holds one `.warp` file needs no manifest, because that file is its own package root: its module path is its stem, and its package name is that stem ([files.md](files.md) §3), so `examples/header/header.warp` is the package `header` holding the module `header`. A case that holds more than one `.warp` file carries a `warp.toml` at its root, and the case directory is then the package root: a file's module path is its path from that root ([files.md](files.md) §2), and the package name is `name` from the manifest, or the directory's name when the key is absent ([files.md](files.md) §3). A case needs a package name because a revision carries it ([identity.md](identity.md) §6).
- A file's module path is its path from the package root without the extension, with `::` between segments ([types.md](types.md) §10, [files.md](files.md) §2). In a case that holds one file the root is that file, so the path is its stem: `examples/header/header.warp` declares `module header`. In a case holding a manifest the root is the case directory, so a file at `lexer/scan.warp` declares `module lexer::scan`.
- A case may declare `fn main(args: &List<String>) -> Int` in module `main`. A case without one is a library: it checks and its examples run, but it cannot be run as a program.

## 2. `examples/`

An example is a program the language accepts, and it is the documentation of a construct as much as its test.

- Every file checks with status `ok` — no errors, no warnings.
- Every `example` block in it runs and passes when run.
- An example that needs a program entry point declares `fn main`.
- An example is minimal: it shows what it is named after, and nothing else. An example that needs a second file is a directory, and one that needs a fixture is a test.

## 3. `tests/`

A test is a program the language rejects, together with the exact diagnostics it produces.

```json
{
  "contract": "4.0.0",
  "diagnostics": [
    {
      "code": "WARP-E0132",
      "severity": "error",
      "item": "w1:7k3q9r2mx8tb0c4vdh5n6s1pa",
      "span": { "item": "w1:7k3q9r2mx8tb0c4vdh5n6s1pa", "from": 118, "to": 131 },
      "message": { "template": "effect-not-declared", "params": { "effect": "io", "callee": "w1:9f2m1xqke7v0cdtp8rz5n3bau" } },
      "fix": [ { "title": "Declare the `io` effect", "edits": [ { "item": "w1:7k3q9r2mx8tb0c4vdh5n6s1pa", "replace": "signature", "with": { "...": "subtree" } } ] } ],
      "related": []
    }
  ]
}
```

- The file lists **every** diagnostic the case produces, including notes and warnings. A case that lists only the errors it is about would not fail when a new warning appears, and the parity rule would not see it either.
- Objects are the contract's objects (§6), written the way the contract specifies them: codes, item IDs, item-relative spans, templates with parameters, and machine-applicable fixes as subtrees.
- IDs in an expected file are the IDs the case's text derives ([identity.md](identity.md) §2), because a case holds no `ids/` records and is therefore a package whose items are all unregistered ([identity.md](identity.md) §4). Adding an item to a case changes no existing ID; re-creating a deleted one does.
- A test case with no diagnostics is an example. The two directories are different claims, `tests/` says "rejected with exactly this" and `examples/` says "accepted", and a case belongs in exactly one of them.

## 4. Comparison

- **Sorted, then identical.** Each implementation sorts its diagnostics by `(item, span.from, span.to, code)` and compares the resulting JSON to `expected.json` byte for byte, after canonicalizing both (no whitespace, keys in the order of contract §6). Sorting is part of the format so that two correct implementations that produce the same diagnostics in a different order are not reporting a difference.
- **Everything is compared, including `fix` and `related`.** A fix is a promise (contract §6), so a case where one implementation suggests a fix and the other does not is a bug in one of them.
- **Rendered text is never compared**, because it is never in a contract object: the human sentence is produced by the template at the point of display.
- **No `--update` flag.** An expected file changes in the pull request that changes the behavior, so the change is reviewed as a change to the specification's consequences. A flag that rewrites expectations makes every check pass and no reviewer notice.

## 5. Running the corpus

```
warpboot corpus <dir>      # runs every case under <dir>
warpc    corpus <dir>
```

- Output is JSON Lines, one object per case, in sorted order by case path:

  ```json
  {"case":"tests/0001-effect-not-declared","status":"errors","diagnostics":[…]}
  ```

- Exit code `0` when every case matches, `1` when any does not, `2` for usage or a contract mismatch. The failing case and the first differing field are written to stderr, so a failing run names its bug without a diff viewer.
- A case that does not parse at all reports its syntax diagnostic like any other case; the run does not stop.

## 6. Parity

While both implementations exist, both run the same corpus from the same `SPEC.lock` commit and their JSON Lines output must be **identical**, not merely passing. Two properties make that a real test rather than a ritual:

- Every object names items and types by IDs both implementations derive from the same text, a case holding no records to read them from ([identity.md](identity.md) §4), so there is no naming to disagree about.
- Every object is an object, so there is no prose to disagree about.

A difference is a bug in one implementation, and which one is decided by the specification, not by the older implementation ([repositories.md](repositories.md) §4).

## 7. Adding a case

- In the same pull request as the behavior it tests: a corpus case and the behavior it demands land together ([repositories.md](repositories.md) §4).
- Expected diagnostics come from the case being wrong in exactly one way. A case whose program has two independent errors tests whichever one the implementation reports first, and that ordering is not part of the contract.
- A case is named for what it shows, not for its code number: `effect-not-declared-in-nested-call` tells a reviewer what broke; `0132` does not. Only `tests/` cases that exist to pin one code may start with it.

## 8. Not defined here

- **The benchmark** of design §7 is not the corpus. It measures agent behavior on languages that exist, and its cases are not correctness cases for this language.
- **Fuzzing and round-trip properties** — `parse(print(t)) == t` over the corpus, printer idempotence, and patch idempotence — are checks an implementation runs over the corpus but they are not corpus cases; they need no expected output, only a crash or a mismatch to report.
