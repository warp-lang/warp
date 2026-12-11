<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/warp-lang/.github/main/profile/warp-logo-white.svg">
    <img src="https://raw.githubusercontent.com/warp-lang/.github/main/profile/warp-logo.svg" alt="Warp" width="240">
  </picture>
</p>

# warp

Warp exists to test one measurable claim: a fleet of agents writing one codebase has fewer merge conflicts, fewer failed edits, fewer wasted check cycles, and less reviewer time per useful change than the same work in an existing language, because the source representation makes those failures structurally impossible rather than merely discouraged.

**Status: design stage.** There is no working compiler yet: [`warpboot`](https://github.com/warp-lang/warpboot) parses and prints Warp at the pinned specification, and the [roadmap](docs/roadmap.md) says what each milestone adds.

## Start here

| Read | What it covers |
| --- | --- |
| The design | The claim, the eight guarantees behind it, and what each one costs, in [`docs/design.md`](docs/design.md). |
| The syntax | The syntax rules, the measurements behind them, and the surface in one screen, in [`docs/syntax.md`](docs/syntax.md). |
| The grammar | The grammar, the canonical tree, and the printer's rules, in [`docs/grammar.md`](docs/grammar.md). |
| The toolchain contract | The contract an editor, a checker, and a compiler speak, in [`docs/toolchain-api.md`](docs/toolchain-api.md). |
| The corpus | How `examples/` and `tests/` are written, run, and compared, in [`docs/corpus.md`](docs/corpus.md). |
| How the repositories work | How this repository, `warpboot`, and `warpc` divide the work, in [`docs/repositories.md`](docs/repositories.md). |

## What changes

Three properties of the source representation do the work:

- A change is a patch against the tree, addressed to an item by ID, so two agents editing different items never conflict.
- There is one printed form, so a diff is the semantic change and nothing else.
- A diagnostic is a typed object: a stable code, exact spans, expected and found types, and the edit that fixes it.

It is meant for agents that write most of the code, for people who read the change rather than the lines, and for tools that consume the diagnostics. The first version does not replace Python or JavaScript for general work, add a second syntax, optimize for handwriting speed, or run metaprogramming at runtime. The [design](docs/design.md) states the claim, every guarantee, and its cost.

## License

MIT. See [LICENSE](LICENSE).
