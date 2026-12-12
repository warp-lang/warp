#!/usr/bin/env python3
"""Fail when the corpus loses its shape or shrinks.

A case is a directory (corpus.md §1). Every directory under tests/ holds an
expected.json that parses as the object corpus.md §3 defines - a contract
string and a diagnostics list - together with at least one .warp file. Every
directory under examples/ holds .warp files, and everything under examples/ is
a .warp file or the warp.toml of a case that holds more than one. A case
holding two or more .warp files holds a warp.toml at its root, because a file
with no manifest above it is its own package root (files.md §3)
and the case would otherwise be read as several packages.

The floors below are today's counts. They only go up, and the pull request that
adds a case raises them, so a case cannot disappear without a reviewer seeing
the number change.

What the cases mean - that every example is accepted and every test produces
exactly its expected diagnostics - is judged by `warpboot corpus` in
warpboot's own CI, at the commit SPEC.lock pins. This script does not repeat it.
"""

import json
import os
import subprocess
import sys

EXAMPLES = "examples"
TESTS = "tests"
MANIFEST = "warp.toml"
EXAMPLES_FLOOR = 10
TESTS_FLOOR = 23


def tracked_files():
    out = subprocess.run(
        ["git", "ls-files", "-z"], capture_output=True, check=True
    ).stdout
    return [p for p in out.decode("utf-8", "replace").split("\0") if p]


def cases(tracked, root):
    """Every case directory under root, and the files each one holds."""
    found = {}
    for path in tracked:
        if not path.startswith(root + "/"):
            continue
        rest = path[len(root) + 1 :]
        if "/" not in rest:
            continue
        name, inner = rest.split("/", 1)
        found.setdefault(name, set()).add(inner)
    return found


def manifest_problem(root, name, inner):
    """A case holding two or more .warp files carries a warp.toml at its root."""
    files = [item for item in inner if item.endswith(".warp")]
    if len(files) > 1 and MANIFEST not in inner:
        return "%s/%s: holds %d .warp files and no %s, so each is its own package root" % (
            root,
            name,
            len(files),
            MANIFEST,
        )
    return None


def main():
    tracked = tracked_files()
    problems = []

    for path in tracked:
        if path.startswith(EXAMPLES + "/"):
            if path.count("/") == 1:
                problems.append("examples: %s is a file, not a case directory" % path)
            elif path.count("/") == 2 and path.endswith("/" + MANIFEST):
                pass  # A case may need one; the rule below checks for it.
            elif not path.endswith(".warp"):
                problems.append("examples: %s is not a .warp file" % path)
        if path.startswith(TESTS + "/"):
            if path.count("/") == 1 and path.endswith(".warp"):
                problems.append("tests: %s is a file, not a case directory" % path)

    example_cases = cases(tracked, EXAMPLES)
    for name in sorted(example_cases):
        inner = example_cases[name]
        if not any(item.endswith(".warp") for item in inner):
            problems.append("examples/%s: holds no .warp file" % name)
        problem = manifest_problem(EXAMPLES, name, inner)
        if problem:
            problems.append(problem)

    test_cases = cases(tracked, TESTS)
    for name in sorted(test_cases):
        inner = test_cases[name]
        if not any(item.endswith(".warp") for item in inner):
            problems.append("tests/%s: holds no .warp file" % name)
        problem = manifest_problem(TESTS, name, inner)
        if problem:
            problems.append(problem)
        if "expected.json" not in inner:
            problems.append("tests/%s: has no expected.json" % name)
            continue
        path = "%s/%s/expected.json" % (TESTS, name)
        try:
            with open(path, "rb") as handle:
                expected = json.loads(handle.read().decode("utf-8"))
        except (ValueError, OSError) as error:
            problems.append("%s: does not parse: %s" % (path, error))
            continue
        if not isinstance(expected, dict):
            problems.append("%s: is not a JSON object" % path)
        elif not isinstance(expected.get("contract"), str):
            problems.append("%s: has no `contract` string" % path)
        elif not isinstance(expected.get("diagnostics"), list):
            problems.append("%s: has no `diagnostics` list" % path)

    if len(example_cases) < EXAMPLES_FLOOR:
        problems.append(
            "examples: %d cases, below the floor of %d"
            % (len(example_cases), EXAMPLES_FLOOR)
        )
    if len(test_cases) < TESTS_FLOOR:
        problems.append(
            "tests: %d cases, below the floor of %d"
            % (len(test_cases), TESTS_FLOOR)
        )

    print(
        "corpus shape: %d examples (floor %d), %d tests (floor %d)"
        % (len(example_cases), EXAMPLES_FLOOR, len(test_cases), TESTS_FLOOR)
    )

    if problems:
        print("\ncorpus shape: %d problems" % len(problems))
        for problem in problems:
            print("  " + problem)
        return 1
    print("corpus shape: every case is shaped as corpus.md defines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
