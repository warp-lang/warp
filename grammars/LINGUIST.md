# Making GitHub know Warp

**Status:** prepared. Nothing in this directory has been sent to [github-linguist](https://github.com/github-linguist/linguist) yet; §5 is the copy-and-paste that sends it.

GitHub decides how a file is highlighted and whether it counts in a repository's language bar through `github-linguist`. This directory holds Warp's definition for that system: a TextMate grammar, samples that exercise it, and the entry and steps that get it into linguist. §1 and §2 say what GitHub does today and why no `.gitattributes` can change it; §3 to §5 are the definition and the submission.

## 1. What a `.warp` file does on GitHub today

Checked on 2026-12-11 against linguist's `main`:

- `lib/linguist/languages.yml` has no `Warp` entry, and no entry lists `.warp` as an extension: `grep -n '\.warp' languages.yml` prints nothing.
- `grammars.yml` registers no grammar whose scope is `source.warp`.

A `.warp` file therefore reaches GitHub as `Text`: no highlighting, no entry in the language bar, and no `language:Warp` search.

## 2. Why `.gitattributes` cannot fix that

A git attribute can only say something about a path linguist already classifies, or keep a path out of statistics. It cannot add a language.

| Attribute | What it does | What it does not do |
| --- | --- | --- |
| `linguist-language=Rust` | remaps a path to a language linguist already knows | make GitHub know Warp. It renders Warp as Rust, which is a false statement about the file. |
| `linguist-detectable=false`, `linguist-vendored`, `linguist-generated`, `linguist-documentation` | keep a path out of language statistics | put a file into statistics under a new language |
| `-text`, `text`, `eol=` | control line endings in the index and the checkout | anything about language detection: linguist reads the bytes and consults none of them |

Linguist's own strategies are extension, filename, modeline, manpage, XML and a trained classifier (`lib/linguist/strategy/`); none of them reads git attributes. The `linguist-*` attributes that do affect a blob are applied by GitHub after it has classified it ([About repository languages](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-repository-languages)).

This repository keeps `*.warp -text` as it is. A corpus case's expected offsets are byte offsets into the committed file, so a checkout that rewrote line endings would change them. That rule is about the corpus, not about GitHub: when the entry in §5 lands, no attribute is needed for highlighting, and until then none can produce it.

## 3. The definition in this directory

- [`warp.tmLanguage.json`](warp.tmLanguage.json) — the grammar: `scopeName: source.warp`, `fileTypes: ["warp"]`, written against [grammar.md](../docs/grammar.md) §1-§6.
- [`samples/`](samples) — four files, one per construct group:

| File | What it exercises |
| --- | --- |
| [`items.warp`](samples/items.warp) | the item forms: `module`, a `type` with fields and one with variants, `error`, `const`, `fn`, `pub primitive fn`, `example`, `instruction`, `skill` |
| [`functions.warp`](samples/functions.warp) | signatures: type parameters, lifetimes, shared and exclusive references, a `fn`-typed parameter, the effect clause, `requires`, `ensures`, and a union return type whose arm is a qualified path |
| [`statements.warp`](samples/statements.warp) | statements and control: `let`, `let` with a type, `let mut`, assignment, `for`, `while`, `if`/`else if`/`else`, `match` arms, `break`, `continue`, `return`, `try`, and a remark at the end of a line |
| [`expressions.warp`](samples/expressions.warp) | expressions: operator precedence, unary and binary operators, casts, borrow, dereference, calls, indexing, field and tuple access, tuples, struct and error literals, all four integer bases, a float, booleans, and a string holding an interpolation, escapes and doubled braces |

Each sample is valid Warp: `warpboot check`, at the commit `warpboot`'s `SPEC.lock` pins, reads all four with no diagnostics. They are also what linguist asks a new language to contribute — real code, small enough to read in a diff — so §5 step 6 copies them into linguist's `samples/Warp/`.

### Checking the grammar

The grammar is only exercised if it is tokenized. GitHub and every editor that uses TextMate grammars run them on Oniguruma, which [`vscode-oniguruma`](https://github.com/microsoft/vscode-oniguruma) and [`vscode-textmate`](https://github.com/microsoft/vscode-textmate) provide outside an editor:

```sh
npm install vscode-oniguruma vscode-textmate
```

```js
// tokenize.mjs <grammar.json> <file.warp>...
import fs from 'node:fs';
import * as oniguruma from 'vscode-oniguruma';
import * as textmate from 'vscode-textmate';

const [grammarPath, ...files] = process.argv.slice(2);
await oniguruma.loadWASM(fs.readFileSync('node_modules/vscode-oniguruma/release/onig.wasm').buffer);
const grammar = JSON.parse(fs.readFileSync(grammarPath, 'utf8'));
const registry = new textmate.Registry({
  onigLib: { createOnigScanner: (p) => new oniguruma.OnigScanner(p),
             createOnigString: (s) => new oniguruma.OnigString(s) },
  loadGrammar: async (scope) => scope === grammar.scopeName
    ? textmate.parseRawGrammar(JSON.stringify(grammar), 'warp.tmLanguage.json') : null,
});
const loaded = await registry.loadGrammar(grammar.scopeName);
for (const file of files) {
  let stack = textmate.INITIAL;
  fs.readFileSync(file, 'utf8').split('\n').forEach((line, i) => {
    const r = loaded.tokenizeLine(line, stack);
    stack = r.ruleStack;
    for (const t of r.tokens) console.log(i + 1, JSON.stringify(line.slice(t.startIndex, t.endIndex)), t.scopes.join(' '));
  });
}
```

Tokenizing the samples with this script is what produced §4's inventory and §6's list of limitations.

### Compiling it with linguist's own compiler

The program `script/add-grammar` runs is published as `ghcr.io/github-linguist/grammar-compiler`. It parses the grammar, resolves every `#include`, checks that the scopes it declares are the scopes `grammars.yml` lists, and checks every regular expression against the PCRE dialect GitHub's engine uses. A scratch directory shaped like a linguist checkout runs it without cloning one:

```sh
# A scratch tree shaped like a linguist checkout, holding this directory as the submodule:
#   grammars.yml            vendor/grammars/warp: [source.warp]
#   lib/linguist/VERSION    any version string, e.g. 9.0.0
#   vendor/grammars/warp/   a copy of this directory
docker run --rm -v "<scratch>:/src/linguist" -w /src/linguist \
  ghcr.io/github-linguist/grammar-compiler:latest compile --out /src/linguist/out.json
```

It printed `done! processed 1 grammars` with no errors, and wrote `out.json/source.warp.json`. A deliberately broken copy of the grammar — an `#include` naming a rule that does not exist, and an unclosed group in a `match` — was rejected in the same harness with `Invalid regex in grammar: ... (regex "(unclosed": missing )`, so the clean run is not a run over nothing.

The layout of the grammar repository decides whether the compiler sees the grammar at all: it reads `*.tmlanguage` and `*.yaml-tmlanguage` anywhere, `*.plist` under a `Syntaxes` directory, and `*.json` or `*.cson` only under a `grammars` or `syntaxes` directory. `warp.tmLanguage.json` is read because it sits in `grammars/`; the same file at the top of the repository was ignored, and the compiler then reported `Missing scope in repository: source.warp is listed in grammars.yml but cannot be found`. That is the constraint §5 step 1 has to satisfy.

## 4. Scopes

The names follow the TextMate manual's [naming conventions](https://macromates.com/manual/en/language_grammars#naming_conventions): eleven root groups (`comment`, `constant`, `entity`, `invalid`, `keyword`, `markup`, `meta`, `storage`, `string`, `support`, `variable`), the language name last, and the information appended to an existing sub-type rather than a new sub-type invented. Two additions that the eleven root groups do not name are in use throughout TextMate's own grammars and are used here:

- `punctuation.*` for brackets, separators and the delimiters of a string, comment or interpolation, in the `punctuation.section.*`, `punctuation.separator.*` and `punctuation.definition.*` families. [language-c](https://github.com/atom/language-c/blob/master/grammars/c.cson) scopes its brackets as `punctuation.section.parens.begin.bracket.round.c` and its dot as `punctuation.separator.dot`.
- `source.warp` as the grammar's scope name, which is what `source.` before a language name means.

Where a scope refines one that the [Rust grammar](https://github.com/dustypomerleau/rust-syntax/blob/master/syntaxes/rust.tmLanguage.json) already uses — `keyword.other.fn`, `keyword.operator.arrow.skinny`, `entity.name.type.lifetime`, `constant.numeric.hex`, `variable.parameter`, `storage.modifier.visibility` — it is the same scope, because Rust is the language whose surface Warp's is closest to and the themes these scopes are styled by already carry it.

<!-- scopes:begin -->

| Construct | Scope |
| --- | --- |
| the whole file | `source.warp` |
| a `//` comment | `comment.line.double-slash.warp` |
| the `//` that opens a comment | `punctuation.definition.comment.warp` |
| `module`, `module`'s path segments | `keyword.other.module.warp`, `entity.name.namespace.warp` |
| `fn`, and `fn` in a `fn` type | `keyword.other.fn.warp` |
| `primitive` | `keyword.other.primitive.warp` |
| a declared function, and a name being called | `entity.name.function.warp` |
| `type`, `error`, `const`, `let` | `keyword.other.type.warp`, `keyword.other.error.warp`, `keyword.other.const.warp`, `keyword.other.let.warp` |
| `example`, `instruction`, `skill` | `keyword.other.example.warp`, `keyword.other.instruction.warp`, `keyword.other.skill.warp` |
| `effect`, `requires`, `ensures` | `keyword.other.effect.warp`, `keyword.other.requires.warp`, `keyword.other.ensures.warp` |
| `if`, `else`, `while`, `for`, `in`, `match`, `return`, `break`, `continue`, `try` | `keyword.control.warp` |
| `as` | `keyword.operator.cast.warp` |
| `pub`, `mut` | `storage.modifier.visibility.warp`, `storage.modifier.mut.warp` |
| a declared type, an error case, any uppercase name | `entity.name.type.warp` |
| the name of an `instruction` or a `skill` | `entity.name.section.warp` |
| a `const`'s name | `variable.other.constant.warp` |
| `Bool`, `Int`, `U32`, `F64`, `String`, `Bytes` | `storage.type.primitive.warp` |
| a parameter's name | `variable.parameter.warp` |
| any other lowercase name | `variable.other.warp` |
| `'` and the name of a lifetime | `punctuation.definition.lifetime.warp`, `entity.name.type.lifetime.warp` |
| `io`, `net`, `rand` inside `effect { … }` | `constant.language.effect.warp` |
| `true`, `false` | `constant.language.bool.warp` |
| a decimal integer | `constant.numeric.decimal.warp` |
| a hex, octal or binary integer | `constant.numeric.hex.warp`, `constant.numeric.oct.warp`, `constant.numeric.bin.warp` |
| a float | `constant.numeric.float.warp` |
| a string, and its quotes | `string.quoted.double.warp`, `punctuation.definition.string.begin.warp`, `punctuation.definition.string.end.warp` |
| `\n`, `\t`, `\\`, `\"`, `\r`, `\0`, `\u{…}` | `constant.character.escape.warp` |
| `{{` and `}}` | `constant.character.escape.brace.warp` |
| an interpolation, and its braces | `meta.interpolation.warp`, `punctuation.definition.interpolation.begin.warp`, `punctuation.definition.interpolation.end.warp` |
| `&`, `*`, `!`, and the arithmetic and bitwise operators | `keyword.operator.borrow.warp`, `keyword.operator.math.warp`, `keyword.operator.logical.warp`, `keyword.operator.bitwise.warp` |
| `==`, `!=`, `<`, `<=`, `>`, `>=` | `keyword.operator.comparison.warp` |
| `=`, `->`, `=>` | `keyword.operator.assignment.warp`, `keyword.operator.arrow.skinny.warp`, `keyword.operator.arrow.fat.warp` |
| `::`, `.`, `,`, `:` | `punctuation.separator.namespace.warp`, `punctuation.separator.dot.warp`, `punctuation.separator.comma.warp`, `punctuation.separator.colon.warp` |
| `( )`, `[ ]`, `{ }` | `punctuation.section.parens.begin.warp`, `punctuation.section.parens.end.warp`, `punctuation.section.brackets.begin.warp`, `punctuation.section.brackets.end.warp`, `punctuation.section.block.begin.warp`, `punctuation.section.block.end.warp` |
| `<` and `>` around type arguments | `punctuation.section.angle.begin.warp`, `punctuation.section.angle.end.warp` |
| a stray `;`, which §1 does not have as a token | `invalid.illegal.semicolon.warp` |
| a backslash that starts no escape | `invalid.illegal.character.escape.warp` |
| the module declaration, an item's header, an effect clause, a type-argument list, an interpolation, a `::` path, a lifetime | `meta.module.warp`, `meta.function.definition.warp`, `meta.type.declaration.warp`, `meta.error.declaration.warp`, `meta.const.declaration.warp`, `meta.instruction.declaration.warp`, `meta.skill.declaration.warp`, `meta.effect.warp`, `meta.generic.warp`, `meta.interpolation.warp`, `meta.path.warp`, `meta.lifetime.warp` |

<!-- scopes:end -->

The two `invalid.illegal` scopes describe code the grammar rejects, so no valid sample emits them: they are what a stray `;` and an escape such as `A` produce, and both are legal in the language Warp's surface is closest to.

## 5. Submitting to github-linguist

### The entry

Into `lib/linguist/languages.yml`, between `WGSL` and `Wavefront Material` — the list is sorted with capitals before lowercase, so `Warp` follows `WGSL` and precedes `Wavefront`:

```yaml
Warp:
  type: programming
  extensions:
  - ".warp"
  tm_scope: source.warp
  ace_mode: text
  language_id: 74288957
```

- `language_id` is not written by hand: linguist's `CONTRIBUTING.md` says to leave it out, `script/update-ids` fills it in, and for the name `Warp` its formula — the name's SHA-256, read as an integer, modulo 2^30 - 1 — yields `74288957`.
- `ace_mode: text` because Ace has no Warp mode; `ace_mode` is required and `text` is the documented choice when no mode exists.
- `tm_scope: source.warp` must match `grammars.yml` after step 3, or `test_language.rb` fails.
- No `color` and no `codemirror_mode`: a colour is a branding choice rather than a fact about the language, and CodeMirror's `clike` mode would colour Warp as C. A language without them gets the theme's default and an unhighlighted editor, which is honest.

### The steps

1. **A public grammar repository with an accepted licence.** `script/add-grammar` adds the grammar as a submodule, so it must be public, and linguist accepts only the licences listed in [`vendor/licenses/config.yml`](https://github.com/github-linguist/linguist/blob/main/vendor/licenses/config.yml): apache-2.0, bsd-2-clause, bsd-3-clause, cc0-1.0, isc, mit, mpl-2.0, ncsa, permissive, unlicense, wtfpl, zlib. This repository is public and MIT, and already holds the grammar in `grammars/`, which is where the compiler looks for a `.json` grammar. So `https://github.com/warp-lang/warp` can be the grammar repository as it stands. A dedicated repository that holds only `grammars/warp.tmLanguage.json` would also work and would keep linguist's submodule from carrying the specification, but the grammar would then have two homes, which is the reason to prefer this one.
2. **A working environment.** Fork and clone `github-linguist/linguist` and follow "Setting up a working environment" in its [CONTRIBUTING.md](https://github.com/github-linguist/linguist/blob/main/CONTRIBUTING.md): the dev container or Docker, since `script/add-grammar` needs `docker`, `git`, `ruby` and `bundle`.
3. **Register the grammar.** `script/add-grammar https://github.com/warp-lang/warp` adds the submodule at `vendor/grammars/warp`, runs the compiler from §3 against it, records `vendor/grammars/warp: [source.warp]` in `grammars.yml`, caches the licence under `vendor/licenses/`, and regenerates `vendor/README.md`. It may refuse the grammar for a reason §5 step 1 and the compiler in §3 do not cover; the message names it and is the thing to fix, not to work around.
4. **Add the entry** in §5 to `lib/linguist/languages.yml`, without `language_id`.
5. **Generate the id.** `script/update-ids` writes `language_id` and reports the name it updated.
6. **Add the samples.** Copy `samples/*.warp` to `samples/Warp/`. Linguist's `CONTRIBUTING.md` asks that they be real code rather than tutorial output, that each be small enough to read in a diff, and that the pull request state the licence that covers them: these four were written for this repository and are MIT, like the rest of it.
7. **Run the checks.** `script/check-regex-compatibility` and `bundle exec rake test`. The grammar test tokenizes every sample with every candidate grammar, so a sample the grammar cannot read fails the build before a reviewer reads it.
8. **Open the pull request** with linguist's template, filling every field: the entry, the scope, the licence of the samples, and GitHub search results showing `.warp` files in the wild such as `https://github.com/search?type=code&q=path%3A*.warp`. A pull request that skips the template is not reviewed.
9. **After the merge**, the change reaches GitHub with a linguist release and a site rebuild, not on merge — linguist's [troubleshooting guide](https://github.com/github-linguist/linguist/blob/main/docs/troubleshooting.md) says how long and what to check. `gh linguist` on a checkout classifies a file immediately once the local gem is current.

This repository does not open that pull request. `github-linguist/linguist` is external, the grammar's home is a decision about this organisation, and both belong to the owner; [warp#131](https://github.com/warp-lang/warp/issues/131) is the issue that carries it.

## 6. What this does not do, and what the grammar does not cover

- **Nothing here changes GitHub's rendering.** Until §5 has merged and released, a `.warp` file on GitHub is plain text and is absent from the language bar.
- A TextMate grammar is a set of regular expressions, and Warp needs a parser to tell some of its forms apart. The grammar accepts five imprecisions rather than guessing wrong more often:
  - `*` is `keyword.operator.math.warp` whether it multiplies or dereferences, and `&` is `keyword.operator.borrow.warp` whether it borrows or computes a bitwise and — the same merge the Rust grammar makes with `keyword.operator.borrow.and`.
  - `<` opens a type-argument region only when an uppercase letter or a lifetime follows it. A lowercase type parameter (`fn f<t>`, which §2 allows) is therefore scoped as a comparison, and no valid comparison is affected: an uppercase name in this language is a type or a variant, never an integer.
  - A `requires` or `ensures` clause holding a struct literal ends the signature at the literal's `{`; what follows is then scoped by the same token rules a block gets, so the result reads the same and only the `meta.function.definition` wrapper stops there.
  - An item header is recognized at the start of a line, which is the only place §8's printer puts one; `fn` deeper in a line is scoped as the keyword alone.
  - A block is punctuation, not a region, so no `meta.block` is emitted and a token's scope never depends on the statement it sits in. That is what keeps the grammar small enough to read; the cost is that a theme cannot style statements as units.
