# 0001. A Rust bootstrap compiler, and `warpc` written in Warp

**Status:** accepted, 2026-12-10. Motivated by the compiler being the largest Warp program that would otherwise never be written in Warp.

## Decision

There is a third repository — called `warpboot` here, provisional until it exists — holding a bootstrap compiler written in Rust. It implements the [toolchain contract](../toolchain-api.md) for the subset of Warp that `warpc` needs. `warpc` is then written in Warp and compiled by the bootstrap compiler. Once `warpc` can build itself, the bootstrap is frozen and kept as the reference implementation to test against.

## Why

- Writing the first compiler in Warp leaves nothing to build it with.
- Writing `warpc` in Rust and leaving it there is the conventional choice and the one that fails the point: the compiler would be the one large program in the system not written in Warp, every language change would be paid twice, and the fleet writing Warp would never touch the largest Warp program in existence.
- The bootstrap is the smallest artifact that can exist: enough Warp to express a compiler — the syntax, the canonical tree, checking, and an evaluator — and nothing more.

## Consequences

- **The bootstrap defines what "runnable Warp" means** until `warpc` builds itself, so its feature set is a scope decision with a deadline attached, not a roadmap item.
- **Two implementations must agree.** The corpus runs through both and the contract's objects are compared exactly: a difference is a bug in one of them. The bootstrap is the reference until `warpc` passes corpus parity, and `warpc` is the reference after. This is only checkable because [§6 of the contract](../toolchain-api.md) makes diagnostics objects rather than prose.
- **Self-checking through a bootstrap is slow.** An evaluator running a checker over a corpus is orders of magnitude off native speed, and the design's [§6](../design.md) orders an evaluator before a backend. Whether the bootstrap has to gain a backend earlier than that order intends is open — and it is the question that decides whether the bootstrap stays temporary.
- **The third repository needs what the other two have:** an `AGENTS.md` with the same issue-and-PR rule, the same CI gates, and the same pointer to [how the repositories work](../repositories.md).

## Alternatives considered

- **`warpc` in Rust, permanently.** Cheapest and most conventional; fails the first two bullets above.
- **Bootstrap in C, Zig, or OCaml.** No property gained, and a smaller set of models fluent in it.
- **No bootstrap: write the spec well enough that agents write the first compiler in Warp directly from it.** Loses the reference implementation, which is the only thing that makes corpus parity checkable, and defers the only test that matters.

## What would reverse this

If `warpc`, once self-hosting, cannot check the corpus fast enough even after a native backend, then the bootstrap stops being temporary and becomes the compiler. That is a new record superseding this one, not an edit to it.
