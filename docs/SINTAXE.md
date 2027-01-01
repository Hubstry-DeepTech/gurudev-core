# Sintaxe GuruDev®: exemplos e regras

Este documento resume a forma das instruções mais comuns na versão 1.2.0. Todos os programas e comandos daqui são executados por `tests/test_documentos.py`, e a saída mostrada é a saída real. A descrição completa está na [referência da linguagem](REFERENCIA_LINGUAGEM.md).

## Comandos de saída

`escrever` e `imprimir` escrevem os valores, separados por espaço, e quebram a linha. O prefixo de caso `VOC.` é aceito antes da chamada e não muda o que é escrito.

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

Para ler a entrada, as funções são `ler_entrada()` e `ler_entrada_toda()`. Não existe `ler()`.

```guru
VOC.ler();
```

```erro
funcao 'ler' indefinida
linha 1
```

## Declarações de variável

`Tipo nome = valor;` declara. `nome = valor;` e `nome += valor;` alteram uma variável que já existe. `constante` impede a alteração.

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

Não existe a palavra `var`: o que vem antes do nome é sempre um tipo.

```guru
var total = 123;
```

```erro
tipo 'var' nao existe: variavel 'total'
linha 1
```

## Chamada de funções

Função é chamada pelo nome, e método, com ponto depois do valor. Não existem os objetos `Math` e `Texto`: as funções nativas são chamadas direto.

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

## Nomes reservados

Não podem ser nome de variável nem de função:

- as palavras da linguagem: `se`, `senao`, `senao_se`, `enquanto`, `para`, `retorna`, `quebra`, `continua`, `funcao`, `classe`, `constante`, `serie`, `paralelo`, `em`, `extends`, `implements`, `verdadeiro`, `falso`, `nulo` e as formas em inglês (`if`, `else`, `elif`, `while`, `for`, `return`, `break`, `continue`, `true`, `false`, `null`);
- os casos gramaticais: `NOM`, `VOC`, `ACU`, `DAT`, `GEN`, `INS`, `LOC` e `ABL`;
- os nomes de tipo: `Int`, `Float`, `String`, `Bool`, `Array`, `Object`, `Void`, `Formula`, `Temporal`, `Imagem`, `Audio`, `Video`, `Tabela` e `Grafo`.

Os nomes das funções nativas, como `escrever` e `tamanho`, não são reservados: uma função do programa com o mesmo nome substitui a nativa. `importar`, `como`, `tentar`, `capturar` e `erro` também valem como nomes.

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

## Exemplos de código inválido

O que a gramática não aceita é recusado antes de o programa começar. `gurudev check` mostra o erro sem executar nada.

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

- `VOC` é um caso gramatical: não pode ser nome de variável nem receber valor.
- A palavra para definir função é `funcao`. `func` não existe. O erro acima não vem do nome `escrever`, que pode ser usado.

## Regras de terminador

Declaração, atribuição, chamada, `retorna`, `quebra`, `continua` e `importar` terminam em ponto e vírgula. Bloco entre chaves (`se`, `enquanto`, `para`, `funcao`, `classe`, `tentar`) não leva ponto e vírgula depois da chave: ali, ele é erro de sintaxe.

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

Quando falta o ponto e vírgula, o erro aponta o símbolo seguinte, que pode estar na linha de baixo.
