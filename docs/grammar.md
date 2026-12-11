# The grammar

**Status:** draft for review. Complete enough to write a parser and a printer against; depends on [model.md](model.md), [types.md](types.md), and [decision 0002](decisions/0002-error-cases-in-the-return-type.md).

[syntax.md](syntax.md) is a set of rules with one illustrative screen; it says so. This document is the productions behind that screen: what a file is, what every item is, the precedence of every operator, what a pattern is, what the printer emits, and what the canonical tree of a file holds. Where the two disagree, this document is wrong and should be corrected rather than worked around — R1 to R14 are the rules, and nothing here may silently contradict one.

**Notation.** Productions use `=` and `|`; `,` concatenates; `?` marks an optional element, `+` one or more, `*` zero or more, and parentheses group. `IDENT`, `TYPE_IDENT`, `LIFETIME`, `INT`, `FLOAT`, `STRING`, and `NEWLINE` are tokens from §1. Keywords are quoted.

## 1. Lexical form

```
IDENT       = [a-z_] , { [a-z0-9_] }          # R5; `_` alone is not an identifier
TYPE_IDENT  = [A-Z] , { [A-Za-z0-9] }
LIFETIME    = "'" , IDENT
INT         = ( digit , { [0-9_] , digit } )
            | ( "0x" , hex , { [0-9a-fA-F_] , hex } )
            | ( "0o" , oct , { [0-7_] , oct } )
            | ( "0b" ,  ( "0" | "1" ) , { [01_] , ( "0" | "1" ) } )
FLOAT       = digit , { [0-9_] , digit } , "." , digit , { [0-9_] , digit }
              , ( ( "e" | "E" ) , ( "+" | "-" )? , digit , { digit } )?
STRING      = '"' , { string_char } , '"'
COMMENT     = "//" , { any but newline }
NEWLINE     = "\n"
```

- An underscore is a separator inside a number and never doubled or trailing.
- `STRING` accepts `{ expr }` for interpolation and `{{` / `}}` for a literal brace (R13). The braces inside an interpolation are balanced, so an interpolated expression may itself contain a call or a struct literal. Escapes are `\\`, `\"`, `\n`, `\r`, `\t`, `\0`, and `\u{X…}` naming a Unicode scalar value; any other backslash is `WARP-E0001 bad-escape`.
- There is one comment form, `//`, ending at the newline. Block comments do not exist.
- Whitespace is space, tab, and newline, and it is significant only in that a newline ends a statement (§4). Indentation is never significant (R2).
- There are no statement terminators (R3). `;` is not a token; a stray one is `WARP-E0002 unexpected-semicolon`.

### 1.1 Keywords

Reserved everywhere, never contextual (R4):

```
as  break  const  continue  effect  else  ensures  error  example  fn
for  if  in  instruction  let  match  module  mut  primitive  pub
requires  return  skill  true  false  try  type  while
```

- `true` and `false` are literals, reserved because they are keywords.
- `in` belongs to `for`; it is not an operator.
- `pub`, `mut`, `const`, `as`, `break`, `continue`, `in`, `instruction`, and `primitive` are the keywords R4's list did not have, added because the type system, the error decision, the contract's instruction items, and the standard library each need one. Every addition is a keyword rather than a contextual word, for R4's reason.
- Punctuation: `! && || & | ^ << >> == != < <= > >= + - * / % = . :: -> => , : ( ) [ ] { }`.
- Three operators carry more than one meaning, and position decides which. `|` is alternation in a type and bitwise or between two integer expressions. `&` is a shared borrow when it precedes an operand and bitwise and between two operands. `!` is logical not on a `Bool` and the complement on an integer. No other use of any of them is legal, and `=>` appears only in a `match` arm.
- `io`, `net`, and `rand` are not keywords; they are an enumerated token read only after `effect`.

## 2. Files and items

```
file        = module_decl , item*
module_decl = "module" , path
path        = IDENT , { "::" , IDENT }

item        = fn_item | primitive_item | type_item | error_item | const_item
            | example_item | instruction_item | skill_item
```

- Every file begins with its `module` declaration, and it must equal the path derived from the file's location ([types.md](types.md) §10).
- Items are separated by nothing. Each item begins with a keyword or `pub`, so the boundary is never ambiguous; the blank line between items is a printer rule, not syntax.

```
fn_item   = "pub"? , "fn" , IDENT , type_params? , "(" , params? , ")"
            , "->" , ty , effect_clause? , requires_clause? , ensures_clause? , block
type_params     = "<" , ( IDENT | LIFETIME ) , { "," , ( IDENT | LIFETIME ) } , ">"
params          = param , { "," , param }
param           = IDENT , ":" , ty
effect_clause   = "effect" , "{" , effect , { "," , effect } , "}"
requires_clause = "requires" , expr
ensures_clause  = "ensures" , expr
effect          = "io" | "net" | "rand"
```

- The clause order is fixed (R7), so there is no order to choose: return type, effect, requires, ensures. Errors live in the return type ([decision 0002](decisions/0002-error-cases-in-the-return-type.md)) and are not a clause.
- Omitting the effect clause means no effects. `effect {}` is `WARP-E0004 empty-effect-set`, because it is a second spelling of the same thing.

```
primitive_item = "pub"? , "primitive" , "fn" , IDENT , type_params? , "(" , params? , ")"
                 , "->" , ty , effect_clause?
```

- A `primitive fn` is a function declared with no body, and it is the only bodiless form in the grammar ([stdlib.md](stdlib.md)). It carries no contract clauses: there is no body for a precondition to guard, and its behaviour is the runtime's rather than the repository's.
- The keyword is what makes a bodiless function visible. A `fn` with no block is `WARP-E0008 missing-body`, never a primitive by accident.

```
type_item   = "pub"? , "type" , TYPE_IDENT , type_params? , "{" , type_body , "}"
type_body   = ( field+ ) | ( variant+ ) | ( empty )
field       = IDENT , ":" , ty
variant     = TYPE_IDENT , ( "{" , field* , "}" )?

error_item  = "pub"? , "error" , TYPE_IDENT , ( "{" , field* , "}" )?
const_item  = "pub"? , "const" , IDENT , ":" , ty , "=" , expr
```

- A `type` body made of `name: Type` entries is a struct; one made of variants is an enum; an empty body is an empty struct. Mixing the two is `WARP-E0005 mixed-type-body`.
- `error` declares an error case, which is a type ([types.md](types.md) §4). Its body is a field list like a struct's.
- `pub` marks an item as visible outside its module ([types.md](types.md) §10). `example`, `instruction`, and `skill` are never `pub`: they govern their module and are not part of an interface.

```
example_item     = "example" , STRING , block
instruction_item = "instruction" , IDENT , ( "for" , "[" , names , "]" )? , "{" , STRING , "}"
skill_item       = "skill" , IDENT , "for" , "[" , names , "]" , "{" , STRING , "}"
names            = IDENT , { "," , IDENT }
```

- An `example` binds to the item immediately above it (R12). An `example` with no item above it, or inside an `instruction` or `skill`, is `WARP-E0006 orphan-example`.
- An `instruction` scoped to its module omits `for`; one scoped to items names them. A `skill` must name at least one item: it is a procedure about code, and one that governs nothing cannot be checked ([contract §2.1](toolchain-api.md)).
- Names inside `for [ … ]` are resolved to item IDs by the checker. The source carries names, the contract carries IDs.
- Both are prose and both are items: patched, digested, and summarised like any other.

### 2.1 Doc text and remarks

A run of `//` lines immediately above an item, with no blank line between the run and the item, is that item's **doc text** and belongs to its tree. A `//` that follows code on the same line is a **remark** and belongs to that line, which means it belongs to the node whose line it is ([decision 0006](decisions/0006-a-remark-belongs-to-the-node-it-ends.md)): a statement, a field, a variant, a match arm, a block's trailing value, or an item's first or last line. Any other `//` line is `WARP-E0003 misplaced-comment`: prose about code is an `instruction` item, prose about a line is a remark at the end of that line.

That is the whole comment rule. It exists so that comments round-trip, which a printer that guesses where a comment was cannot do, and so that prose that governs items has an identity and is reviewed the way G8 requires.

## 3. Types

```
ty          = atom_ty , ( "|" , atom_ty )*
atom_ty     = "&" , LIFETIME? , "mut"? , atom_ty
            | "fn" , "(" , ty_list? , ")" , "->" , ty
            | primitive | tuple_ty | "(" , ")"
            | TYPE_IDENT , type_args?
            | path , "::" , TYPE_IDENT , type_args?
type_args   = "<" , ty , { "," , ty } , ">"
tuple_ty    = "(" , ty , "," , ty_list? , ")"
ty_list     = ty , { "," , ty }
primitive   = "Bool" | "Int" | "U32" | "F64" | "String" | "Bytes"
```

- `&` binds tighter than `|`, so `&Bytes | BadMagic` is a union of a reference and an error case. The return type of a `fn` type runs to the end of the type, so `fn(A) -> T | E` is a function returning a union; parenthesize the `fn` type to put a union around it.
- `()` is the unit type and the unit value; `(A,)` is the one-element tuple.
- A reference may name its lifetime: `&'a Bytes`, `&'a mut List<T>`. Elision supplies it wherever Rust's three rules decide ([model.md](model.md) §4), so most references are written `&Bytes` and need no lifetime at all.
- Lifetimes are declared in `type_params` alongside type parameters: `fn first<'a, T>(l: &'a List<T>) -> &'a T`, and `type Header<'src> { text: &'src String }` used as `Header<'src>`.

## 4. Statements and blocks

```
block           = "{" , NEWLINE , statement* , expr? , "}"

statement       = let_statement | assign_statement | expr_statement
                | return_statement | break_statement | continue_statement
let_statement      = "let" , "mut"? , IDENT , ( ":" , ty )? , "=" , expr
assign_statement   = expr , "=" , expr
expr_statement     = expr
return_statement   = "return" , expr?
break_statement    = "break"
continue_statement = "continue"
```

- **A newline ends a statement** (R3). One statement per line, no terminator, and no insertion: the line break is the separator, and the grammar never continues a statement past a line it could have ended there. The printer never wraps (§8), so printed code never depends on this rule.
- The last expression of a block, when it is not a statement, is the block's value. A block with no trailing expression has type `Unit`. A statement-position expression's value is discarded.
- `assign_statement` is an expression followed by `=`; the checker requires the left side to be a place ([model.md](model.md) §3). This is the one place the parser looks ahead.

## 5. Expressions

| Row | Form | Associates |
| --- | --- | --- |
| 1 | `try expr` | prefix |
| 2 | `a \|\| b` | left |
| 3 | `a && b` | left |
| 4 | `a \| b` | left |
| 5 | `a ^ b` | left |
| 6 | `a & b` | left |
| 7 | `a == b`, `a != b` | non-associative |
| 8 | `a < b`, `a <= b`, `a > b`, `a >= b` | non-associative |
| 9 | `a << b`, `a >> b` | left |
| 10 | `a + b`, `a - b` | left |
| 11 | `a * b`, `a / b`, `a % b` | left |
| 12 | `a as T` | left |
| 13 | `!a`, `-a`, `&a`, `&mut a`, `*a` | prefix |
| 14 | `f(a)`, `a[i]`, `a.name`, `a::b`, `a::<T>` | postfix |
| 15 | literal, name, `(…)`, block, `if`, `while`, `for`, `match`, `error`, struct literal | — |

```
expr        = "try"? , or_expr
or_expr     = and_expr , ( "||" , and_expr )*
and_expr    = bitor_expr , ( "&&" , bitor_expr )*
bitor_expr  = bitxor_expr , ( "|" , bitxor_expr )*
bitxor_expr = bitand_expr , ( "^" , bitand_expr )*
bitand_expr = eq_expr , ( "&" , eq_expr )*
eq_expr     = cmp_expr , ( ( "==" | "!=" ) , cmp_expr )?
cmp_expr    = shift_expr , ( ( "<" | "<=" | ">" | ">=" ) , shift_expr )?
shift_expr  = add_expr , ( ( "<<" | ">>" ) , add_expr )*
add_expr    = mul_expr , ( ( "+" | "-" ) , mul_expr )*
mul_expr    = cast_expr , ( ( "*" | "/" | "%" ) , cast_expr )*
cast_expr   = unary_expr , ( "as" , atom_ty )*
unary_expr  = ( "!" | "-" ) , unary_expr
            | ( "&" , "mut"? ) , unary_expr
            | "*" , unary_expr
            | postfix_expr
postfix_expr= primary , ( "(" , arguments? , ")" | "[" , expr , "]"
            | "." , ( IDENT | INT ) | "::" , ( IDENT | type_args ) )*
primary     = INT | FLOAT | STRING | "true" | "false"
            | path
            | "(" , expr , ")" | "(" , ")"
            | block
            | if_expr | while_expr | for_expr | match_expr
            | "error" , TYPE_IDENT , ( "{" , init_list? , "}" )?
            | TYPE_IDENT , "{" , init_list? , "}"
arguments   = expr , { "," , expr }
init_list   = init , { "," , init }
init        = IDENT , ":" , expr

if_expr     = "if" , expr , block , ( "else" , "if" , expr , block )* , ( "else" , block )?
while_expr  = "while" , expr , block
for_expr    = "for" , pattern , "in" , expr , block
match_expr  = "match" , expr , "{" , NEWLINE , match_arm+ , "}"
match_arm   = pattern , "=>" , ( expr | block )
```

- `try` applies to the whole expression to its right: `try a + b` is `try (a + b)`. There is no postfix `?` (R4), and `try` never appears in the middle of an expression — write `let x = try f()` and use `x`.
- A cast binds tighter than arithmetic and looser than a unary operator, as in Rust: `-x as U32` is `-(x as U32)` and `a * b as U32` is `a * (b as U32)`. Its target is a single type atom, so `x as U32 | E` does not parse; parenthesize the union. Which casts exist is [types.md](types.md) §7's rule.
- Comparison is non-associative: `a < b < c` is `WARP-E0007 chained-comparison`. There is no ternary and no compound assignment; both are a second spelling of something already written one way (R1).
- Bitwise operators take two integers of the same type and yield that type: `&`, `|`, and `^` on `Int` and `U32`, and `<<` and `>>` shifting by a `U32`. A shift by the type's width or more aborts, as overflow does ([model.md](model.md) §8), and `>>` on an `Int` is arithmetic, so it preserves the sign. `&`, `|`, or `^` on a `Bool` is a type error; write `&&`, `||`, and `!`.
- The precedence order is C's and Rust's, which puts `&`, `|`, and `^` below `==`: `a & b == c` groups as `a & (b == c)`. That grouping surprises a reader, and it is kept because the two languages a model has seen most group it that way, and a different grouping would surprise it more.
- `for` binds a pattern, so `for (k, v) in m` works. Over a `List<T>` it yields `&T`; over a `Map<K, V>` it yields `(&K, &V)` ([model.md](model.md) §3 keeps every binding a borrow of the collection).
- A `match` arm is one line, or a block. Arms are separated by newlines; there is no comma, because there is no terminator.
- **A struct literal may not be the condition of `if`, `while`, or `for`**; parenthesize it. Without that rule, `if x {` cannot be told from a literal whose type is `x`.
- `.` is followed by a field name or an integer (a tuple index). There are no method calls ([types.md](types.md) §11): `.len` is the only field the language provides and every operation is a function call.

## 6. Patterns

```
pattern     = "_"
            | literal
            | IDENT
            | TYPE_IDENT , ( "{" , field_pat* , "}" )?
            | "(" , pattern , "," , pattern_list? , ")"
field_pat   = IDENT | IDENT , ":" , pattern
pattern_list= pattern , { "," , pattern }
```

- A lowercase identifier binds; an uppercase one names a variant or a declared type. R5 makes the case meaningful and the grammar relies on it.
- `match` is exhaustive over the members of the scrutinee's type ([decision 0002](decisions/0002-error-cases-in-the-return-type.md)); a missing member is a check failure with a fix that adds the arm.
- If the scrutinee is a reference, the pattern matches the referent and every binding is a reference to what the pattern would otherwise move. That is the only binding mode, so there is no `ref` and no `*` in a pattern.

## 7. The tree

The canonical tree of a file is its items in source order. The tree holds no source text, no spans, and no formatting: spans are recomputed from the printed form, which is what makes the diagnostic span convention in [contract §6](toolchain-api.md) implementable.

| Node | Fields, in this order |
| --- | --- |
| `file` | `module`, `items` |

Every row that prints a line owns the remark at the end of it (§2.1, [decision 0006](decisions/0006-a-remark-belongs-to-the-node-it-ends.md)): `remark` is the line the node starts on, `close_remark` the line its closing brace sits on, and a block's `value_remark` the line its trailing expression sits on. Absent when there is none.

| `fn` | `public`, `name`, `type_params`, `params`, `returns`, `effects`, `requires`, `ensures`, `body`, `examples`, `doc`, `remark` |
| `type` | `public`, `name`, `type_params`, `struct`, `variants`, `doc`, `remark`, `close_remark` |
| `variant` | `name`, `fields`, `remark` |
| `field` | `name`, `ty`, `remark` |
| `error` | `public`, `name`, `fields`, `doc`, `remark`, `close_remark` |
| `const` | `public`, `name`, `ty`, `value`, `doc`, `remark` |
| `primitive` | `public`, `name`, `type_params`, `params`, `returns`, `effects`, `doc`, `remark` |
| `example` | `name`, `body`, `remark`, `close_remark` — an example is a part of the item above it, not an item of its own, so it has no ID |
| `instruction` | `name`, `for`, `text`, `remark`, `close_remark` |
| `skill` | `name`, `for`, `text`, `remark`, `close_remark` |
| `param` | `name`, `ty` |
| `match arm` | `pattern`, `value`, `remark` |
| statements | each of `let` (`mutable`, `name`, `ty`, `value`), `assign`, `return`, `break`, `continue`, `expr_stmt`, and each carries `remark` |
| expressions | `int`, `float`, `string` (`parts`), `bool`, `name`, `path`, `call`, `index`, `field`, `tuple_index`, `try`, `and`, `or`, `not`, `neg`, `borrow`, `borrow_mut`, `deref`, `binary` (`op`, `left`, `right`), `block` (`statements`, `value`, `value_remark`, `remark`), `if`, `while`, `for`, `match`, `struct_lit`, `error_lit`, `tuple`, `unit` |
| patterns | `wild`, `lit`, `bind`, `variant`, `tuple` |
| types | `prim`, `named` (`path`, `args`), `ref`, `ref_mut`, `tuple`, `unit`, `fn`, `union` |

**Canonical serialization.** The tree is written as JSON: UTF-8, no whitespace, keys in the order the table lists them, arrays in source order, integers as JSON numbers, and strings with `"` and `\` escaped and every control character as `\u00XX`. Nothing else is in the object — no name IDs, no hashes, no source offsets. [identity.md](identity.md) hashes exactly these bytes, so this paragraph decides every digest the contract mentions.

## 8. Printer rules

The printer is total: every tree prints. R1's one spelling is what it emits, and `parse(print(t)) == t` holds for every tree.

1. Indentation is four spaces per level. Nothing is ever a continuation, because no line is ever continued.
2. `{` ends the line that owns it; `}` stands alone at its owner's indentation. `else` follows the closing `}` of the `if` block on the same line: `} else {`.
3. One item per block of text, separated by exactly one blank line. No blank lines inside a block.
4. Binary operators have one space on each side; unary operators none. `:` has one space after it and none before. Every `,` is followed by one space, and no trailing comma is ever printed.
5. **The printer never wraps a line.** A long expression is one long line. Wrapping is a formatting choice, formatting choices produce diff noise, and removing that noise is the printer's job.
6. Doc text prints above the item it belongs to, one `//` line for each. A remark prints at the end of its line, preceded by one space.
7. Numbers print in decimal with no separators: `0x10` prints as `16`. A float prints in the shortest form that reads back as the same value.
8. Strings print with the smallest escape set: `\\`, `\"`, `\n`, `\r`, `\t`, and `\u{…}` for other control characters. Interpolation prints as `{expr}` with `expr` printed.
9. `try` prints with one space: `try f(x)`.
10. A cast prints with one space on each side of `as`: `x as U32`.

Anything the printer would otherwise have to choose — a blank line, a wrap, a base, a spacing — is a rule above instead of a choice. That is what makes the printed form a function of the tree, and what makes `parse(print(t)) == t` checkable rather than aspirational.

## 9. What this document still owes

- **The diagnostic codes.** The `WARP-E00xx` codes here belong to the syntax class, and [diagnostics.md](diagnostics.md) is the catalog that gives each one its condition, template, and fix. A new syntax diagnostic takes the next free number in `0xxx` and adds its row there.
- **The corpus.** Every construct here needs a case in `examples/` and a rejected counterpart in `tests/`; the format is the corpus document's job, and the cases land with the constructs they cover.
