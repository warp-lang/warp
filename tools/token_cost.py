"""Token cost of syntax choices, measured rather than argued.

    pip install tiktoken
    python tools/token_cost.py

Prints the two tables in docs/syntax.md §2. The sample is small on purpose: it is
enough to show the size of the lever, and the corpus is the real test.
"""

import tiktoken

BASE = '''module header

fn parse_header(bytes: Bytes) -> Header effect {io} requires bytes.len >= 4 {
    let magic = read_u32(bytes, 0)
    if magic != MAGIC {
        return error BadMagic { got: magic }
    }
    let len = read_len(bytes, 4)
    Header { magic: magic, len: len }
}

fn read_len(bytes: Bytes, at: Int) -> Int effect {io} requires at >= 0 {
    let hi = read_u8(bytes, at)
    let lo = read_u8(bytes, at + 1)
    if hi > 8 {
        return error TooLong { got: hi }
    }
    hi * 256 + lo
}

fn validate(header: Header) -> Result<Void, HeaderError> {
    if header.len == 0 {
        return error EmptyHeader
    }
    ok
}
'''

NAMES = ["parse_header", "read_len", "read_u32", "read_u8", "header_error"]

IDENTIFIERS = [
    "parse_header",
    "read_len",
    "header_error",
    "max_retry_count",
    "user_id",
    "http_client",
    "write_header",
    "bytes_len",
    "error_code",
    "buffer_size",
]


def joined(name, style):
    parts = name.split("_")
    camel = parts[0] + "".join(p.capitalize() for p in parts[1:])
    return camel.capitalize() if style == "pascal" else camel


def recase(text, style):
    for name in NAMES:
        text = text.replace(name, joined(name, style))
    return text


def with_end_closers(text):
    out = []
    for line in text.split("\n"):
        if line.strip() == "}":
            indent = line[: len(line) - len(line.lstrip())]
            out.append(indent + "end")
        elif line.endswith(" {"):
            out.append(line[: -len(" {")])
        else:
            out.append(line)
    return "\n".join(out)


def with_semicolons(text):
    out = []
    for line in text.split("\n"):
        stripped = line.strip()
        statement = stripped and not stripped.endswith("{") and stripped != "}"
        out.append(line + ";" if statement else line)
    return "\n".join(out)


def without_braces(text):
    out = []
    for line in text.split("\n"):
        if line.strip() == "}":
            continue
        out.append(line[: -len(" {")] if line.endswith(" {") else line)
    return "\n".join(out)


def variants():
    return {
        "`camelCase` identifiers": recase(BASE, "camel"),
        "`PascalCase` identifiers": recase(BASE, "pascal"),
        "`function` instead of `fn`": BASE.replace("fn ", "function "),
        "`end` instead of braces": with_end_closers(BASE),
        "indentation instead of braces": without_braces(BASE),
        "semicolons": with_semicolons(BASE),
        "no `let` keyword": BASE.replace("let ", ""),
        "no parameter or return types": BASE.replace("(bytes: Bytes) -> Header", "(bytes)")
        .replace("(bytes: Bytes, at: Int) -> Int", "(bytes, at)")
        .replace("(header: Header) -> Result<Void, HeaderError>", "(header)"),
        "no `effect` or `requires` clauses": BASE.replace(" effect {io} requires bytes.len >= 4", "").replace(
            " effect {io} requires at >= 0", ""
        ),
    }


def main():
    encodings = {
        "o200k": tiktoken.get_encoding("o200k_base"),
        "cl100k": tiktoken.get_encoding("cl100k_base"),
    }

    for label, enc in encodings.items():
        base = len(enc.encode(BASE))
        print(f"### {label}: {base} tokens for {BASE.count(chr(10))} lines\n")
        print("| change | tokens | vs base |")
        print("| --- | --- | --- |")
        for name, text in variants().items():
            n = len(enc.encode(text))
            print(f"| {name} | {n} | {(n - base) / base * 100:+.1f}% |")
        print()

    print("### identifier case, 10 representative names\n")
    print("| style | " + " | ".join(encodings) + " |")
    print("| --- | " + " | ".join("---" for _ in encodings) + " |")
    for style, label in (("snake", "`snake_case`"), ("camel", "`camelCase`"), ("pascal", "`PascalCase`")):
        names = IDENTIFIERS if style == "snake" else [joined(n, style) for n in IDENTIFIERS]
        cells = [str(sum(len(enc.encode(n)) for n in names)) for enc in encodings.values()]
        print(f"| {label} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
