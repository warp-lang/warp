# Syntax: the rules, and the reason for each

**Status:** draft for review. Grammar-level surface, not a full grammar.

The [design](design.md) puts the toolchain first and says plainly that syntax is the smaller lever. It is still a free one, as long as every choice is bought with a reason that can be checked. This document defines the surface — one rule per decision, the mechanism behind it, and the alternative it rules out — plus a small measurement of the lever everyone argues about, token cost.

The rules are durable. The exact spellings are not: if a benchmark contradicts a rule, the rule changes and the spelling with it.

## 1. The four levers

Syntax can only help a model four ways, and they trade against each other:

1. **Token cost.** Fewer tokens per program means more program per context window and fewer chances to slip. Measured below: this is a small lever, high single-digit percent at most, and worth knowing rather than optimizing for.
2. **Locality of correctness.** A construct that closes where it opens, and a mistake that is visible within a line or two, lets a model repair itself without re-reading the file. This is the largest lever and it is structural, not lexical.
3. **Entropy.** Every alternative way to write one thing is a choice the model has to get right, and the codebase has already made that choice. One spelling per construct removes the choice. This is free and it compounds across a fleet.
4. **Exposure.** Token sequences dense in training data are handled fluently; novel ones are not. Where 2 and 3 are silent, prefer the common spelling — but never at the cost of 2.

Where the levers disagree: locality beats exposure, exposure beats terseness, and none of them beats a measured result.

## 2. What we measured

`tools/token_cost.py` encodes the same three-function program under nine spellings with two tokenizers. The program is 26 lines, 186 tokens.

| Change to the same program | Tokens | vs base |
| --- | --- | --- |
| base: `snake_case`, braces, `fn`, `let`, typed, contracts | 186 | — |
| `camelCase` identifiers | 186 | 0.0% |
| `PascalCase` identifiers | 186 | 0.0% |
| `function` instead of `fn` | 186 | 0.0% |
| `end` instead of braces | 191 | +2.7% |
| indentation instead of braces | 176 | −5.4% |
| semicolons | 186 | 0.0% |
| no `let` keyword | 182 | −2.2% |
| no parameter or return types | 167 | −10.2% |
| no `effect` or `requires` clauses | 167 | −10.2% |

And the argument that never ends — identifier case — over ten representative names:

| Style | tokens per 10 identifiers (o200k) | (cl100k) |
| --- | --- | --- |
| `snake_case` | 21 | 21 |
| `camelCase` | 21 | 18 |
| `PascalCase` | 21 | 17 |

Three things follow from this, and they are the reason the rest of the document is about correctness rather than brevity:

- **Case style is not a lever.** The folklore that `snake_case` tokenizes better is false on the current tokenizer, where all three styles cost the same 21 tokens over ten names, and worth three tokens in ten on the older one, where `camelCase` is cheapest. Choose by readability, then enforce.
- **Every lexical choice is single-digit percent, and some are free.** Braces, `end`, and no braces sit within 6% of each other, and semicolons cost exactly nothing — the newline they replace already occupies a token. That last one is the reason to measure: the case against semicolons is the ambiguity of automatic insertion, not their price. No lexical argument wins a fleets-of-agents conversation, so none should be used to win one.
- **Required types and contracts cost about a tenth of the source.** That is the one real budget item here, and it is paid knowingly: those tokens are what let a reader skip the body.

Caveats, stated because the numbers are small enough to be abused: one token is 0.5% here, so treat anything under 1% as noise; a toy program is not a corpus; tokenizers differ by model family. The harness is the contribution — re-run it on the corpus before quoting a number.

## 3. The rules

### Surface

**R1. There is one spelling per construct.** No shorthand forms, no aliases, no alternative keywords. The formatter enforces it; the grammar rejects the alternatives rather than warning about them.
*Rules out:* `fn f(a) = expr` beside block functions, `def`/`function`/`fn`, `x` and `x()` for the same thing, both `?` and `if` for the same decision.
*Why:* lever 3. Cheap, permanent, and the only rule that helps every agent on every edit.

**R2. Blocks close with `}` on its own line. Indentation is never significant.**
*Rules out:* Python-style layout, `end`-style closers.
*Why:* an edit whose validity depends on invisible characters is an edit a model cannot verify by reading. Measured cost of the alternatives: `end` +2.7%, indentation −5.4% — a wash either way, so neither buys the risk.

**R3. There are no statement terminators.** One statement per line; `;` is not valid anywhere and is never inferred.
*Rules out:* semicolons, and ASI with its whole family of surprises. Semicolons are measured to be free here, so this rule is decided by ambiguity alone — which is the right reason, and the only one that survived the measurement.
*Why:* the ambiguity is in the parser, and models have been trained on it happening.

**R4. Every semantic operation is a reserved keyword.** `fn`, `let`, `if`, `else`, `match`, `for`, `while`, `return`, `error`, `try`, `effect`, `requires`, `ensures`, `example`, `skill`, `module`, `type`. Always reserved, never contextual, never overloaded.
*Rules out:* `?` and `!` as value operators, `@` attributes, `#` directives, `$` interpolation sigils, and any glyph that carries semantics only in this language.
*Why:* keyword tokens are dense in training data and cost the same as punctuation (`fn` measured 0.0% against `function`). Novel glyphs cost exposure and buy nothing.

**R5. One naming convention, enforced by the formatter.** `snake_case` for values, functions, and modules; `PascalCase` for types; acronyms written as words (`http_client`, `HttpClient`); no shadowing of an outer name.
*Why:* case is measured to be a token wash (§2), so the only argument left is that a reader — human or model — stops spending attention on conventions. No shadowing keeps reading order-independent.

**R6. Signatures are explicit; bodies infer.** Every parameter and return type is written. Locals are inferred, and `let` declares them.
*Why:* the measured 10% is the price of an interface that can be read without searching the body, which is what an agent reads before an edit and a reviewer reads after one.

**R7. Contract clauses sit in the signature, in a fixed order.** `fn name(params) -> Ret effect {tags} requires <condition> ensures <condition>`, always in that order, always in that position.
*Rules out:* contracts as comments, docstring sections, annotations, or attribute lines.
*Why:* one shape means one thing to parse; and a contract the compiler cannot see is a contract nobody checks (design G4).

### Structure

**R8. No trailing blocks after a call.** A closure is a value passed as an argument, written at the call site; it is never a block that hangs off the end of the line.
*Rules out:* `foo(a) { ... }`, and builder chains that end in a lambda.
*Why:* locality. A trailing block shifts every following line and turns a one-line change into a whole-file diff in text, which is exactly the cost the structural side exists to avoid.

**R9. No implicit conversions, no truthiness, no operator overloading.** `if` takes a `Bool`. `==` compares without coercion. Arithmetic operators mean arithmetic on declared types.
*Why:* removes an entire class of model error (the `if user:` family) and an entire class of review question.

**R10. No macros and no embedded DSLs.** Nothing in the language means something different because of where it appears.
*Why:* macros are the largest source of "the model cannot know what this does without evaluation". They also break the canonical tree, because expansion happens after parse.

**R11. Every error case is declared, and every `match` is exhaustive.** An unhandled case is a check failure with a fix, not a runtime path.
*Why:* forces the enumeration into the change, which is what makes a change reviewable from its summary.

**R12. Evidence sits with the item.** Doc text, then `example` blocks, in a fixed position after the body. A public item without either is a warning.
*Why:* locality of evidence — a behavior change arrives with the case that shows it (design G5).

**R13. One string form.** `"..."` with `{expr}` interpolation, explicit escapes, no raw strings, no heredocs, no separate format-string dialect.
*Why:* every dialect is another grammar to get right for a payoff measured in zero.

**R14. One literal form per type.** `1_000` is fine; `0x`, `0b`, `0o` are the only alternate bases; no implicit concatenation of adjacent literals; no unicode escapes in source other than `\u{...}`.
*Why:* same as R13.

## 4. The surface, in one screen

Illustrative — the rules above are the proposal, this is what they look like.

```warp
module header

type Header {
    magic: U32
    len: U32
}

error BadMagic {
    got: U32
}

error ShortBuffer

const magic_number: U32 = 0x5741

// Reads the header block from a byte stream.
fn parse_header(bytes: &Bytes) -> Header | BadMagic | ShortBuffer effect {io} requires bytes.len >= 4 {
    let magic = read_u32(bytes, 0)
    if magic != magic_number {
        return error BadMagic { got: magic }
    }
    let len = read_len(bytes, 4)
    Header { magic: magic, len: len }
}

example "rejects a short buffer" {
    match parse_header(&empty_bytes()) {
        BadMagic { got } => std::assert(got != magic_number)
        ShortBuffer => ()
        Header {
            magic
            len
        } => std::panic("accepted a header from an empty buffer")
    }
}

skill call_parse_header for [parse_header] {
    "Never pass untrusted bytes to parse_header; check the length and the magic number first."
}
```

No semicolons, no ternary, no trailing block, one claim per line, and the effect, the precondition, the evidence, and the instruction an agent needs are all in the item rather than beside it.

## 5. What we will not do

- **Terseness for its own sake** (K, APL, J). Token-cheap, exposure-poor, and every construct raises the cost of review.
- **Novel operators or glyphs.** No `<=>`, no `|>`, no `::` beyond path qualification. Exposure is the only thing that makes them cheap and they are the one thing a new language has none of.
- **Significant layout.** See R2.
- **Multiple ways to say one thing**, including "convenience" aliases. See R1.
- **DSLs**, macros, and attribute-style metaprogramming. See R10.
- **Optional statement terminators** in any form. See R3.

## 6. How these get validated

Every rule above is a hypothesis about generation, so each gets tested the same way: generate the same task set under the base grammar and a variant with the rule reversed, and compare

- share of generated programs that fail to parse at all,
- median check cycles to first green (design H3),
- tokens spent per accepted change,
- reviewer minutes per accepted change (design H5).

A rule ships if it wins on one of those or costs nothing measurable. R1, R3, and R9 should be near-free wins; R6 and R7 should lose on tokens and win on cycles and review, and if they don't, the price is wrong. R2 and R5 we cannot validate with a comparison because the alternatives are worse for reasons the benchmark doesn't see — invisible failure, and conventions that vary per codebase — which is worth saying out loud rather than pretending the numbers decided it.
