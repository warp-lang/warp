#!/usr/bin/env python3
r"""Fail when docs/diagnostics.json is not what diagnostics.md §3 produces.

The table is the source of truth. `tools/diagnostics_catalog.py` derives the
published file from it, and this check regenerates the file in memory and
compares it with the one committed: a template changed in §3 without regenerating
the file, a row added to the table alone, or a hand edit to the JSON all fail
here with the difference printed.

It never writes. Regenerating is `python3 tools/diagnostics_catalog.py`, and the
result is committed in the pull request that changed the table.
"""

import difflib
import sys

# Importing the generator must not leave __pycache__ in someone's checkout.
sys.dont_write_bytecode = True

import diagnostics_catalog


def main():
    catalog = diagnostics_catalog.CATALOG

    try:
        expected = diagnostics_catalog.catalog_text()
    except diagnostics_catalog.Problem as problem:
        print(
            "diagnostics catalog: %d problems, so the table cannot be published"
            % len(problem.args[0])
        )
        for line in problem.args[0]:
            print("  " + line)
        return 1

    try:
        committed = diagnostics_catalog.read_text(catalog)
    except OSError as error:
        print("diagnostics catalog: %s cannot be read: %s" % (catalog, error))
        print("diagnostics catalog: run `python3 tools/diagnostics_catalog.py`")
        return 1

    print(
        "diagnostics catalog: %d codes in the catalog table, %d in %s"
        % (expected.count('"code": '), committed.count('"code": '), catalog)
    )

    if committed == expected:
        print("diagnostics catalog: the published file is what the table produces")
        return 0

    difference = difflib.unified_diff(
        committed.splitlines(keepends=True),
        expected.splitlines(keepends=True),
        fromfile=catalog + " (committed)",
        tofile=catalog + " (the table produces this)",
        n=2,
    )
    print("\ndiagnostics catalog: %s is not what the table produces:" % catalog)
    sys.stdout.write("".join(difference))
    print(
        "\ndiagnostics catalog: run `python3 tools/diagnostics_catalog.py` and "
        "commit what it writes"
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
