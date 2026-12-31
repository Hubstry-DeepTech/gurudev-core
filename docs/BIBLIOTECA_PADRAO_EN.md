# GuruDev® Standard Library

> 🌐 **Language / Idioma**: [Português](BIBLIOTECA_PADRAO.md) | **English** | [Bilingual Index](../BILINGUAL_INDEX.md)

Official documentation of native objects, methods, and functions of the GuruDev® language.  
**These names are reserved: they cannot be used as identifiers for variables, user functions, classes, etc.**

## Implementation status (current runtime)

> Verified on 2026-10-07 against the interpreter in this repository. The rest of this document describes the planned API; this section records what runs today. Contracts marked as working are verified by `tests/test_contratos_biblioteca.py`.

| Documented | Status today | Use today |
|---|---|---|
| `VOC.escrever(text)` | Works, with a difference: adds a line break at the end | — |
| `VOC.imprimir(text)` | Works | — |
| `VOC.ler()` | Not implemented | `ler_entrada()` |
| `NOM.versao()`, `NOM.autor()` | Not implemented | No equivalent |
| `Math.abs(n)` | Not implemented | `absoluto(n)` |
| `Math.sqrt(n)` | Not implemented | `raiz(n)` |
| `Math.ceil(n)`, `Math.floor(n)` | Not implemented | `teto(n)`, `piso(n)` |
| `Texto.tamanho(t)` | Not implemented | `tamanho(t)` |
| `Texto.maiusculo(t)`, `Texto.minusculo(t)` | Not implemented | `t.maiusculo()`, `t.minusculo()` (method of the string itself) |

### Functions added in 1.2.0

> Verified on 2026-12-31. They work in the interpreter and in the virtual machine (GVM), with the same result, and have a contract in `tests/test_contratos_biblioteca.py`. The full description, with examples run by the tests, is in [REFERENCIA_LINGUAGEM.md](REFERENCIA_LINGUAGEM.md), section "Funções nativas" (in Portuguese).

| Function | What it does | Limits |
|---|---|---|
| `div_inteira(a, b)` | Integer quotient of two `Int` values, rounded down: `div_inteira(-7, 3)` is `-3`. Exact for any size, without going through `Float` | Rejects `Float` and `Bool`. Division by zero is an error |
| `formatar_numero(n, casas)` | Text with a fixed number of decimal places, from 0 to 20: `formatar_numero(12.5, 2)` is `"12.50"` | Follows the rounding of Python's `.2f`: `2.675` becomes `"2.67"`. Not suitable for accounting |
| `eh_numero(texto)` | True if the text has an optional sign, digits and, if there is a dot, digits on both sides | Every accepted text is accepted by `converter_float`. Does not accept spaces, decimal comma or exponent notation |
| `escrever_erro(...)` | Writes to standard error, with the same formatting as `escrever` | Flushes standard output first: when both go to the same destination, the program's order is kept |
| `ler_entrada_toda()` | Returns the rest of standard input; empty text at end of input | 64 MiB limit; above that, or on a byte invalid in the input encoding, an error |

Errors from these functions are language errors and can be handled with `tentar` and `capturar`. These five names are not reserved: a program function or variable with the same name still works.

## Global Objects

| Name    | Description                            | Available Methods             |
|---------|----------------------------------------|------------------------------|
| VOC     | Console access (output and input)      | escrever, imprimir, ler      |
| NOM     | Program properties                     | versao, autor                |
| Math    | Mathematical functions                 | abs, ceil, floor, sqrt       |
| Texto   | Text manipulation utilities            | tamanho, maiusculo, minusculo|

## Methods

### VOC

- `VOC.escrever(texto: String): void`  
  Writes text to standard output (without newline).
  ```gurudev
  VOC.escrever("Hello, GuruDev!");
  ```

- `VOC.imprimir(texto: String): void`  
  Writes text to standard output with newline.
  ```gurudev
  VOC.imprimir("Hello, GuruDev!");
  ```

- `VOC.ler(): String`  
  Reads a line from standard input.
  ```gurudev
  String nome = VOC.ler();
  ```

### NOM

- `NOM.versao(): String`  
  Returns the interpreter version.

- `NOM.autor(): String`  
  Returns the program author.

### Math

- `Math.abs(numero: Int): Int`  
  Returns the absolute value of a number.

- `Math.ceil(numero: Float): Int`  
  Returns the ceiling of a floating-point number.

- `Math.sqrt(numero: Float): Float`  
  Returns the square root of a number.

### Texto

- `Texto.tamanho(texto: String): Int`  
  Returns the length of a string.

- `Texto.maiusculo(texto: String): String`  
  Converts text to uppercase.

- `Texto.minusculo(texto: String): String`  
  Converts text to lowercase.

---

**All these names are reserved and cannot be overridden.**