#!/usr/bin/env python3
r"""Write docs/diagnostics.json from the catalog in diagnostics.md §3.

The table is the source of truth and this file is the only place the codes are
listed for a machine. `docs/diagnostics.md` §3 is what a reviewer reads and what
a new code's row is added to; this tool derives the published set from it, and
`tools/check_diagnostics_catalog.py` fails when the committed file is not what
this tool produces, so the two cannot drift.

What one entry holds, and why that and no more:

- `code` — `WARP-<letter><four digits>`, the string a diagnostic carries, so a
  client matches a diagnostic to a row without assembling one.
- `severity` — the word §1 gives the letter: `warning` blocks nothing, `error`
  blocks, `note` never stands alone. It is derived from the code's letter rather
  than read from a second column, and a letter that names no word fails here.
- `template` — the value of `message.template`, verbatim.
- `params` — the names the template needs, in the catalog's own spelling. A bare
  name is a key of `message.params`; a dotted name, `types.expected`, is that
  path on the diagnostic object, which is how §3 spells the one code whose
  parameters are not in `message.params`.
- `fix` — whether the catalog offers a repair at all. Diagnostics §4.4 says a
  fix is offered only where applying it can be promised, and that a row with
  none says so; this is that statement as a boolean. What the repair is remains
  prose, because a client does not apply a catalog's fix — the toolchain emits
  one.
- `governed_by` — the documents whose rules decide when the code fires, each
  with the sections the row names: the row's own citation, split so a client can
  open the document rather than parse a sentence.

Nothing else is copied. The condition is prose for a reviewer, and a second copy
of it here would be a second thing to keep true.

The entries are sorted by code. The table is not in code order (`E0018` precedes
`E0017`), and a published set should not inherit the order a row happened to be
added in: sorting also means moving a row in the table changes nothing here.

Run it after editing §3. It refuses to write a table it cannot read — a header
that is not the six columns, a separator row with a different number of cells, a
row that is not the width of the header, a row it cannot express (a code without
a template, a parameters cell naming nothing, a citation with no document) — and
names the line, because a file of guesses is worse than no file. The separator is
checked because the check that compares this file with the table cannot see a
table's shape: a header that gained a column and a separator that did not stayed
green everywhere else.
"""

import json
import os
import re
import sys

CATALOG = "docs/diagnostics.json"
DOCUMENT = "docs/diagnostics.md"
HEADING = "## 3. The catalog"
COLUMNS = ("Code", "Template", "Params", "Fires when", "Fix", "Governed by")
SEVERITY = {"W": "warning", "E": "error", "N": "note"}
CODE = re.compile(r"^`([WEN]\d{4})`$")
TEMPLATE = re.compile(r"^`([a-z0-9]+(?:-[a-z0-9]+)*)`$")
PARAM = re.compile(r"^([a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)?)$")
TICKED = re.compile(r"`([^`]+)`")
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
NO_PARAMS = ("—", "-", "none")


class Problem(Exception):
    """The table holds a row the published set cannot state."""


def read_text(path):
    with open(path, "rb") as handle:
        return handle.read().decode("utf-8")


def table(text):
    """The header and the rows of the table under §3, as (line number, cells)."""
    lines = text.splitlines()
    try:
        start = next(
            number for number, line in enumerate(lines) if line.strip() == HEADING
        )
    except StopIteration:
        raise Problem(["%s: holds no `%s` heading" % (DOCUMENT, HEADING)])

    header = None
    separator = False
    rows = []
    for number in range(start + 1, len(lines)):
        line = lines[number].strip()
        where = "%s:%d" % (DOCUMENT, number + 1)
        if line.startswith("|"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if header is None:
                header = cells
            elif not separator:
                if not set("".join(cells)) <= set("-: "):
                    raise Problem(
                        ["%s: the row under the header is not the table's separator" % where]
                    )
                if len(cells) != len(header):
                    raise Problem(
                        [
                            "%s: the separator row has %d cells and the header has %d; "
                            "a table whose separator does not match its header is not "
                            "the table this tool reads" % (where, len(cells), len(header))
                        ]
                    )
                separator = True
            else:
                rows.append((number + 1, cells))
            continue
        if header is not None and not separator:
            raise Problem(
                ["%s: the table's header is not followed by a separator row" % where]
            )
        if rows:
            break

    if header is None:
        raise Problem(["%s: §3 holds no table" % DOCUMENT])
    if tuple(header) != COLUMNS:
        raise Problem(
            [
                "%s: §3's table has the columns %s; this tool reads %s"
                % (
                    DOCUMENT,
                    ", ".join("`%s`" % column for column in header),
                    ", ".join("`%s`" % column for column in COLUMNS),
                )
            ]
        )
    if not rows:
        raise Problem(["%s: §3's table holds no rows" % DOCUMENT])
    return rows


def parse_params(cell, where):
    if cell.lower() in NO_PARAMS:
        return []
    names = TICKED.findall(cell)
    if not names:
        raise Problem(
            [
                "%s: the Params cell is %r, which names no parameter; §4.3 "
                "requires the parameters a template needs to be named, and a "
                "template that needs none is written `—`" % (where, cell)
            ]
        )
    for name in names:
        if not PARAM.match(name):
            raise Problem(["%s: %r is not a parameter name" % (where, name)])
    return names


def parse_fix(cell, where):
    if cell.lower().startswith("none"):
        return False
    if not cell:
        raise Problem(
            [
                "%s: the Fix cell is empty; §4.4 requires either a fix or a "
                "stated reason there is none" % where
            ]
        )
    return True


def parse_governed_by(cell, where):
    matches = list(LINK.finditer(cell))
    if not matches:
        raise Problem(["%s: the Governed by cell names no document: %r" % (where, cell)])
    documents = []
    for position, match in enumerate(matches):
        end = matches[position + 1].start() if position + 1 < len(matches) else len(cell)
        sections = cell[match.end() : end]
        for _ in range(2):
            sections = sections.strip().strip(",;").strip()
        target = match.group(2)
        if not re.match(r"^(https?://|/)", target) and not os.path.exists(
            os.path.join(os.path.dirname(DOCUMENT), target)
        ):
            raise Problem(["%s: %r names a document that does not exist" % (where, target)])
        documents.append({"document": target, "sections": sections})
    return documents


def entry(cells, where):
    if len(cells) != len(COLUMNS):
        raise Problem(
            ["%s: the row has %d cells, not %d" % (where, len(cells), len(COLUMNS))]
        )
    code_cell, template_cell, params_cell, _, fix_cell, governed_cell = cells

    code = CODE.match(code_cell)
    if not code:
        raise Problem(
            [
                "%s: %r is not `E<four digits>`, `W<four digits>` or `N<four digits>`"
                % (where, code_cell)
            ]
        )
    digits = code.group(1)

    template = TEMPLATE.match(template_cell)
    if not template:
        raise Problem(
            ["%s: %r is not a template name in `message.template`" % (where, template_cell)]
        )

    return {
        "code": "WARP-" + digits,
        "severity": SEVERITY[digits[0]],
        "template": template.group(1),
        "params": parse_params(params_cell, where),
        "fix": parse_fix(fix_cell, where),
        "governed_by": parse_governed_by(governed_cell, where),
    }


def catalog(text):
    """The published document, or Problem naming every row that cannot be stated."""
    entries = []
    seen = {}
    problems = []
    for line, cells in table(text):
        where = "%s:%d" % (DOCUMENT, line)
        try:
            parsed = entry(cells, where)
        except Problem as problem:
            problems.append(problem.args[0][0])
            continue
        if parsed["code"] in seen:
            problems.append(
                "%s: %s is listed twice, and %s"
                % (where, parsed["code"], seen[parsed["code"]])
            )
            continue
        seen[parsed["code"]] = where
        entries.append(parsed)
    if problems:
        raise Problem(problems)
    entries.sort(key=lambda parsed: parsed["code"])
    return {"codes": entries}


def render(document):
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


def catalog_text():
    """The exact bytes the committed file must hold."""
    try:
        text = read_text(DOCUMENT)
    except OSError as error:
        raise Problem(["%s: cannot be read: %s" % (DOCUMENT, error)])
    return render(catalog(text))


def main():
    try:
        document = catalog(read_text(DOCUMENT))
    except OSError as error:
        print("diagnostics catalog: %s cannot be read: %s" % (DOCUMENT, error))
        return 1
    except Problem as problem:
        print(
            "diagnostics catalog: %d problems, so nothing was written"
            % len(problem.args[0])
        )
        for line in problem.args[0]:
            print("  " + line)
        return 1

    os.makedirs(os.path.dirname(os.path.abspath(CATALOG)), exist_ok=True)
    with open(CATALOG, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(render(document))

    entries = document["codes"]
    print(
        "diagnostics catalog: wrote %s, %d codes, %d with parameters, %d with a fix"
        % (
            CATALOG,
            len(entries),
            sum(1 for entry_ in entries if entry_["params"]),
            sum(1 for entry_ in entries if entry_["fix"]),
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
