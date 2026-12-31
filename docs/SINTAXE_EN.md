# GuruDev® Syntax: Examples and Rules

> 🌐 **Language / Idioma**: [Português](SINTAXE.md) | **English** | [Bilingual Index](../BILINGUAL_INDEX.md)

This document summarizes the form of the most common statements in version 1.2.0. Every program and command here is run by `tests/test_documentos.py`, and the output shown is the real output. Keywords, function names and error messages are in Portuguese, as in the language itself. The full description is in the [language reference](REFERENCIA_LINGUAGEM.md) (in Portuguese).

## Output Commands

`escrever` and `imprimir` write the values, separated by a space, and end the line. The case prefix `VOC.` is accepted before the call and does not change what is written.

```guru
escrever("Olá, mundo!");
imprimir("Linha nova!");
VOC.escrever("Com o caso VOC");
escrever("a", 1, verdadeiro);
```

```saida
Olá, mundo!
Linha nova!
Com o caso VOC
a 1 verdadeiro
```

To read input, the functions are `ler_entrada()` and `ler_entrada_toda()`. There is no `ler()`.

```guru
VOC.ler();
```

```erro
funcao 'ler' indefinida
linha 1
```

## Variable Declarations

`Type name = value;` declares. `name = value;` and `name += value;` change a variable that already exists. `constante` prevents changes.

```guru
String nome = "GuruDev";
Int x = 42;
Float media = 7.5;
Bool ativo = verdadeiro;
constante Int LIMITE = 10;
x += 1;
escrever(nome, x, media, ativo, LIMITE);
```

```saida
GuruDev 43 7.5 verdadeiro 10
```

There is no `var` keyword: what comes before the name is always a type.

```guru
var total = 123;
```

```erro
tipo 'var' nao existe: variavel 'total'
linha 1
```

## Function Calls

A function is called by name, and a method with a dot after the value. The objects `Math` and `Texto` do not exist: built-in functions are called directly.

```guru
escrever(absoluto(-10));
escrever(tamanho("abc"));
escrever("abc".tamanho());
escrever("abc".maiusculo());
```

```saida
10
3
3
ABC
```

```guru
escrever(Math.abs(-10));
```

```erro
variavel 'Math' nao definida
linha 1
```

## Reserved Names

These cannot be used as a variable or function name:

- the language keywords: `se`, `senao`, `senao_se`, `enquanto`, `para`, `retorna`, `quebra`, `continua`, `funcao`, `classe`, `constante`, `serie`, `paralelo`, `em`, `extends`, `implements`, `verdadeiro`, `falso`, `nulo` and the English forms (`if`, `else`, `elif`, `while`, `for`, `return`, `break`, `continue`, `true`, `false`, `null`);
- the grammatical cases: `NOM`, `VOC`, `ACU`, `DAT`, `GEN`, `INS`, `LOC` and `ABL`;
- the type names: `Int`, `Float`, `String`, `Bool`, `Array`, `Object`, `Void`, `Formula`, `Temporal`, `Imagem`, `Audio`, `Video`, `Tabela` and `Grafo`.

The names of built-in functions, such as `escrever` and `tamanho`, are not reserved: a program function with the same name replaces the built-in one. `importar`, `como`, `tentar`, `capturar` and `erro` are also valid names.

```guru
funcao escrever(String texto) {
    imprimir("minha: " + texto);
}
escrever("a");
Int Math = 123;
imprimir(Math);
Int tentar = 1;
imprimir(tentar);
```

```saida
minha: a
123
1
```

## Invalid Code Examples

What the grammar does not accept is rejected before the program starts. `gurudev check` shows the error without running anything.

```guru arquivo=caso.guru
String VOC = "erro";
```

```guru arquivo=atribui.guru
VOC = "teste";
```

```guru arquivo=func.guru
func escrever() { }
```

```console
$ gurudev check caso.guru
caso.guru:1: erro: Erro sintático: token inesperado 'VOC' (tipo: VOC) na linha 1
gurudev check: 1 problema(s) em 1 arquivo(s).
[codigo de saida: 1]
$ gurudev check atribui.guru
atribui.guru:1: erro: Erro sintático: token inesperado '=' (tipo: ASSIGN) na linha 1
gurudev check: 1 problema(s) em 1 arquivo(s).
[codigo de saida: 1]
$ gurudev check func.guru
func.guru:1: erro: Erro sintático: token inesperado '(' (tipo: LPAREN) na linha 1
gurudev check: 1 problema(s) em 1 arquivo(s).
[codigo de saida: 1]
```

- `VOC` is a grammatical case: it cannot be a variable name or be assigned a value.
- The keyword that defines a function is `funcao`. `func` does not exist. The error above does not come from the name `escrever`, which can be used.

## Terminator Rules

Declarations, assignments, calls, `retorna`, `quebra`, `continua` and `importar` end with a semicolon. A block in braces (`se`, `enquanto`, `para`, `funcao`, `classe`, `tentar`) takes no semicolon after the closing brace: there, it is a syntax error.

```guru
Int total = 0;
para (Int i = 1; i <= 3; i += 1) {
    total += i;
}
se (total == 6) { escrever("seis"); } senao { escrever("outro"); }
tentar {
    escrever(total / 0);
} capturar (erro) {
    escrever(erro.mensagem);
}
```

```saida
seis
divisao por zero (linha 7)
```

```guru arquivo=sem_ponto.guru
Int x = 1
escrever(x);
```

```guru arquivo=ponto_a_mais.guru
se (verdadeiro) { escrever("sim"); };
```

```console
$ gurudev check sem_ponto.guru
sem_ponto.guru:2: erro: Erro sintático: token inesperado 'escrever' (tipo: ID) na linha 2
gurudev check: 1 problema(s) em 1 arquivo(s).
[codigo de saida: 1]
$ gurudev check ponto_a_mais.guru
ponto_a_mais.guru:1: erro: Erro sintático: token inesperado ';' (tipo: SEMICOLON) na linha 1
gurudev check: 1 problema(s) em 1 arquivo(s).
[codigo de saida: 1]
```

When a semicolon is missing, the error points to the next symbol, which may be on the line below.
