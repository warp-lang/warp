# 0004. Merges are verified, not performed

**Status:** proposed for review. Settles [design](../design.md) Q1a.

## Decision

The toolchain does not perform merges. A merge is a text merge, done by `git` or by a hosting provider's merge button, and then **checked**: CI re-derives the merge structurally and fails the merge when the text and the structure disagree.

For a merge commit whose parents are `A` and `B` and whose result is `M`:

1. Find the merge base `O`.
2. Derive the structural patches `O → A` and `O → B` from the trees.
3. Apply both patches to `O` structurally.
4. Print the result, and compare it byte for byte with the tree derived from `M`.

If they differ, the merge fails and the check names the item IDs it disagreed about. If they agree, the merge was structural in everything except the mechanism, and it lands.

The rule it enforces: **two patches to different items compose; two patches to the same item do not.** A textual merge that interleaves two edits to one item produces text that differs from the structural result, so it fails — including when the text happens to apply cleanly, which is exactly the case no text-based check would catch.

## Why

- **It is the only option that works behind a merge button.** A merge driver is bypassed by any hosting-provider merge; requiring every merge to go through the toolchain excludes every reviewer who merges from a web page. Both were the alternatives Q1a named.
- **It puts the check where the truth is.** The structural merge is computable from three trees, and the trees are derivable from the printed text (design Q1). So the check needs no side channel, no extra artifact, and no cooperation from git.
- **It costs nothing when nothing conflicts.** A textual merge of disjoint items *is* the structural merge, so the check passes and nobody pays attention. It costs attention only when the merge would have been wrong.
- **It is what "detected before it lands" means.** G1's promise becomes a gate rather than a convention: the failure mode it removes — an edit landing three lines off, or two edits interleaving into a program neither author wrote — is caught by the same toolchain that would have refused it.

## Consequences

- **G1 weakens, and the weakening is stated.** The design's table promises that disjoint edits never conflict; the merge button can still produce a textual merge, so the promise in practice is "an overlapping merge fails before it lands". That sentence replaces the stronger one wherever G1 is described.
- **The toolchain needs a three-way structural merge**, not just a two-way patch: derive, compose, and report the items that disagreed. The same machinery produces the change summary (§7 of the contract), so it is not new work, it is early work.
- **The check runs on the merge result, not the PR head.** On GitHub that is `refs/pull/<n>/merge`, which is only produced when the branch is behind its base. A PR whose branch is up to date has nothing to verify, and the check says so rather than passing silently: it reports *not applicable*.
- **A conflict it finds is not a conflict the author can fix by editing.** The fix is to re-apply one side through a patch, so the report names the patch that has to be re-derived, and the two revisions.
- **CI is now load-bearing for a language guarantee.** The repositories document's required checks gain it (§5), and a repository that cannot run it cannot merge.

## Alternatives considered

- **A git merge driver shipped with `warpc`.** Keeps today's flow, and is bypassed by every hosting-provider merge — the exact event it exists to check. Rejected as insufficient on its own, and unnecessary if the check exists.
- **Branches merge only through the toolchain.** Sound and unusable: it forbids the merge button, and therefore forbids every reviewer who merges from a web page.
- **Nothing, and rely on review.** Relies on a reviewer noticing that two hunks in one item interleaved — the failure this project exists to remove, in the one place a reviewer is least able to see it.
- **Verify on push to `main` instead of before merge.** Detects rather than prevents: the bad merge is already in history, and reverting it is a second change that itself has to skip the check.

## What would reverse this

If the check turns out to fire on merges that a human can see are correct — that is, if the printer's output and the structural merge disagree in practice — then the tree derivation is not total enough to compare text, and the verification must move to comparing trees directly, which needs a committed artifact. And if no hosting provider produces a merge result to check, the decision loses its mechanism and Q1a reopens with that fact recorded.
