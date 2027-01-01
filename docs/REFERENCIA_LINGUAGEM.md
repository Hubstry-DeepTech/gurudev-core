# Referência da linguagem GuruDev

Versão descrita: 1.2.0. Todos os programas e comandos desta referência são executados por `tests/test_documentos.py`, e a saída mostrada é a saída real. O mesmo teste confere que a referência cita todas as funções e métodos nativos, todos os valores dos eixos da GuruMatrix e todas as opções da linha de comando.

Para começar pelo básico, leia antes o [guia de início](GUIA_INICIO.md).

## Forma do programa

Um programa é uma sequência de instruções, cada uma terminada por ponto e vírgula. Blocos usam chaves. Os arquivos são texto UTF-8 com extensão `.guru`.

```guru
// comentario de uma linha
/* comentario
   de varias linhas */
Int x = 1; Int y = 2;
escrever(x + y);
```

```saida
3
```

As palavras da linguagem têm forma em português e, em parte, em inglês. As duas valem.

| Português | Inglês | Uso |
|---|---|---|
| `se`, `senao_se`, `senao` | `if`, `elif`, `else` | Decisão |
| `enquanto` | `while` | Laço com condição |
| `para` | `for` | Laço contado e para-cada |
| `retorna` | `return` | Retorno de função |
| `quebra` | `break` | Sai do laço |
| `continua` | `continue` | Vai para a próxima volta |
| `verdadeiro`, `falso` | `true`, `false` | Valores lógicos |
| `nulo` | `null` | Ausência de valor |
| `funcao`, `classe`, `constante` | | Declarações |
| `isto` | `this` | A instância, dentro de um método |
| | `extends`, `implements`, `super` | Herança e interfaces |
| `importar`, `como` | | Módulos; só são palavras especiais na instrução `importar` |
| `tentar`, `capturar` | | Erros; só são palavras especiais na instrução `tentar` |
| `serie`, `paralelo`, `em` | | Blocos de execução |

```guru
Int n = 0;
while (n < 5) {
    n = n + 1;
    if (n == 2) { continua; }
    if (n == 4) { quebra; }
    escrever(n);
}
escrever(true == verdadeiro);
escrever(null == nulo);
```

```saida
1
3
verdadeiro
verdadeiro
```

## Tipos e valores

| Tipo | Valores | Exemplo |
|---|---|---|
| `Int` | Inteiros de qualquer tamanho | `42` |
| `Float` | Decimais; aceita também inteiros | `3.14` |
| `String` | Texto entre aspas duplas | `"olá"` |
| `Bool` | `verdadeiro` e `falso` | `verdadeiro` |
| `Array` | Lista de valores | `[1, "a", [2]]` |
| `Object` | Pares de chave de texto e valor; aceita qualquer valor | `{"a": 1}` |
| `Funcao` | Função usada como valor | `Funcao f = tamanho;` |
| `Void` | Só `nulo`; usado em retorno | |
| Nome de classe | Instância da classe ou de uma filha | `Conta c = Conta();` |

```guru
escrever(tipo_de(1));
escrever(tipo_de(1.5));
escrever(tipo_de("a"));
escrever(tipo_de(falso));
escrever(tipo_de([1]));
escrever(tipo_de({"a": 1}));
escrever(tipo_de(tamanho));
escrever(tipo_de(nulo));
escrever("linha\tcom tab e \"aspas\"");
Float f = 2;
escrever(f);
```

```saida
Int
Float
String
Bool
Array
Object
Funcao
Void
linha	com tab e "aspas"
2
```

O tipo declarado é conferido em variáveis, parâmetros, retornos e atributos. Variável declarada sem valor começa em `nulo`. Tipo que não existe é erro quando recebe valor.

```guru
Int semValor;
escrever(semValor);
Bool b = 1;
```

```saida
nulo
```

```erro
tipo incompativel: variavel 'b' e Bool, recebeu Int
linha 3
```

```guru
Data d = 1;
```

```erro
tipo 'Data' nao existe: variavel 'd'
linha 1
```

Limites conhecidos dos tipos:

- Tipos compostos, como `Int[]` e `Array<Int>`, são aceitos na declaração, mas o conteúdo não é conferido.
- Os tipos multimodais `Formula`, `Temporal`, `Imagem`, `Audio`, `Video`, `Tabela` e `Grafo` estão só documentados; usá-los com valor é erro.

```guru
Imagem foto = "onda.png";
```

```erro
tipo multimodal 'Imagem' ainda nao implementado
linha 1
```

## Operadores

| Operadores | Significado | Observação |
|---|---|---|
| `+` | Soma, concatenação de texto e de listas | Com texto de um dos lados, o outro vira texto |
| `-` `*` `/` `%` | Aritmética | `/` sempre devolve `Float`; divisão por zero é erro |
| `==` `!=` | Igualdade | `1 == 1.0` é verdadeiro; `1 == verdadeiro` é falso |
| `<` `>` `<=` `>=` | Ordem | Só entre números ou entre textos |
| `&&` `\|\|` `!` | E, ou, não | `&&` e `\|\|` param cedo e devolvem `Bool` |
| `-x` | Menos unário | Só para números |

Precedência, da menor para a maior: `||`, `&&`, igualdade, ordem, soma e subtração, multiplicação e divisão, operadores unários. Parênteses mudam a ordem.

```guru
escrever(2 + 3 * 4);
escrever((2 + 3) * 4);
escrever(7 / 2);
escrever(7 % 3);
escrever(div_inteira(7, 2));
escrever("a" + 1 + verdadeiro);
escrever([1, 2] + [3]);
escrever(1 == 1.0);
escrever(1 == verdadeiro);
escrever("abc" < "abd");
escrever(1 < 2 && 2 < 3 || falso);
escrever(!verdadeiro);
escrever(falso && naoExiste);
escrever(0 || "texto");
```

```saida
14
20
3.5
1
3
a1verdadeiro
[1, 2, 3]
verdadeiro
falso
verdadeiro
verdadeiro
falso
falso
verdadeiro
```

São falsos: `falso`, `nulo`, `0`, `0.0`, texto vazio, lista vazia e objeto vazio. Todo o resto é verdadeiro.

```guru
escrever(1 / 0);
```

```erro
divisao por zero (linha 1)
linha 1
```

```guru
escrever(1 < "a");
```

```erro
operador '<' nao suportado para Int e String (linha 1)
linha 1
```

Não existe operador de divisão inteira: use a função `div_inteira(a, b)`, descrita em [Divisão inteira](#divisão-inteira). Também não existem potência como operador (use `potencia`), resto composto (`%=`) e incremento (`++`). A atribuição composta (`+=`, `-=`, `*=` e `/=`) está na seção seguinte.

## Variáveis, constantes e escopo

`Tipo nome = valor;` declara. `nome = valor;` altera uma variável que já existe. Cada par de chaves de `se`, `enquanto` e `para` abre um escopo: o que é declarado dentro não existe fora.

```guru
Int total = 0;
se (verdadeiro) {
    Int parcial = 5;
    total = total + parcial;
}
escrever(total);
escrever(parcial);
```

```saida
5
```

```erro
variavel 'parcial' nao definida
linha 7
```

`constante` protege o nome, inclusive contra alteração do conteúdo por esse nome.

```guru
constante Array DIAS = ["seg", "ter"];
escrever(DIAS[0]);
DIAS.adicionar("qua");
```

```saida
seg
```

```erro
'DIAS' e constante e nao pode mudar (linha 3)
linha 3
```

Limite conhecido: a proteção é do nome. Outra variável que aponte para a mesma lista ainda a altera.

### Atribuição composta

`alvo += valor;` equivale a `alvo = alvo + valor;`. O mesmo vale para `-=`, `*=` e `/=`. O alvo pode ser uma variável, um item de lista, uma chave de objeto ou um atributo, e é avaliado uma só vez: em `notas[proximo()] += 10`, a função `proximo` é chamada uma vez.

```guru
Int total = 10;
total += 5;
total -= 3;
total *= 2;
escrever(total);
Float media = total;
media /= 5;
escrever(media);
String nome = "Guru";
nome += "Dev";
escrever(nome);
Array notas = [7, 8];
notas[0] += 1;
Object conta = {"saldo": 100};
conta.saldo -= 30;
conta["saldo"] *= 2;
escrever(notas, conta);
funcao proximo() -> Int {
    escrever("chamou proximo");
    retorna 1;
}
notas[proximo()] += 10;
escrever(notas);
para (Int i = 0; i < 6; i += 2) { escrever(i); }
```

```saida
24
4.8
GuruDev
[8, 8] {'saldo': 140}
chamou proximo
[8, 18]
0
2
4
```

- As regras de tipo são as da forma por extenso. Como `/` sempre devolve `Float`, `x /= 2` é erro de tipo quando `x` é `Int`; declare a variável como `Float`.
- A ordem é: o alvo e o índice, o valor atual, o lado direito, a conta e a gravação. Se o lado direito alterar a variável do alvo, a conta usa o valor lido antes.
- `lista += [item]` cria uma lista nova e a guarda na variável. `lista.adicionar(item)` altera a lista que já existe.
- Alvo que parte de `constante` ou de módulo é erro, como em qualquer alteração.
- A atribuição composta é uma instrução, não um valor: `Int y = x += 1;` não existe. Não aceita prefixo de caso (`ACU.x += 1`). No terceiro campo do `para`, só vale para variável simples, como já ocorre com `=`.

```guru
Int x = 10;
x /= 2;
```

```erro
tipo incompativel: variavel 'x' e Int, recebeu Float
linha 2
```

## Decisão e laços

```guru
Int x = 15;
se (x % 15 == 0) { escrever("FizzBuzz"); }
senao_se (x % 3 == 0) { escrever("Fizz"); }
senao { escrever(x); }

Int i = 3;
enquanto (i > 0) { escrever(i); i = i - 1; }

para (Int j = 0; j < 3; j = j + 1) { escrever(j * j); }

para (Int v : [10, 20]) { escrever(v); }
para (String letra : "ab") { escrever(letra); }
para (String chave : {"a": 1, "b": 2}) { escrever(chave); }
```

```saida
FizzBuzz
3
2
1
0
1
4
10
20
a
b
a
b
```

O para-cada percorre lista, texto (letra a letra) e objeto (chave a chave), e aceita qualquer expressão depois dos dois pontos. `break` e `continue` valem dentro de laços; fora deles, são erro.

```guru
para (Int v : 5) { escrever(v); }
```

```erro
para: Int nao pode ser percorrido; use Array, String ou Object (linha 1)
linha 1
```

```guru
escrever("antes");
break;
```

```saida
antes
```

```erro
break fora de laco
linha 2
```

## Funções

```guru
funcao potencia_de_dois(Int n) -> Int {
    se (n == 0) { retorna 1; }
    retorna 2 * potencia_de_dois(n - 1);
}

funcao rotulo(String texto, String prefixo = "> ", Int vezes = 1) -> String {
    retorna prefixo.repetir(vezes) + texto;
}

funcao sem_retorno() { }

escrever(potencia_de_dois(10));
escrever(rotulo("item"));
escrever(rotulo("item", "* ", 2));
escrever(sem_retorno());
```

```saida
1024
> item
* * item
nulo
```

- O tipo de retorno, depois de `->`, é opcional. Quando existe, é conferido.
- Parâmetros com valor padrão podem ser omitidos na chamada.
- A função enxerga as variáveis do lugar em que foi definida.
- A função precisa estar definida antes de a chamada ser executada.
- Quantidade errada de argumentos e tipo errado são erros, com a linha da chamada.

```guru
funcao soma(Int a, Int b) -> Int { retorna a + b; }
escrever(soma(1));
```

```erro
funcao 'soma' espera 2 argumento(s), recebeu 1
linha 2
```

```guru
funcao idade() -> Int { retorna "dez"; }
escrever(idade());
```

```erro
tipo incompativel: retorno de 'idade' e Int, recebeu String
linha 2
```

Funções são valores do tipo `Funcao`: podem ser guardadas, passadas e devolvidas, e lembram as variáveis de onde nasceram.

```guru
funcao contador() -> Funcao {
    Int n = 0;
    funcao proximo() -> Int { n = n + 1; retorna n; }
    retorna proximo;
}

Funcao c = contador();
c();
c();
escrever(c());

Object ferramentas = {"medir": tamanho};
escrever(ferramentas.medir("abcd"));
```

```saida
3
4
```

A recursão tem limite: 1000 chamadas aninhadas em `gurudev run` e `gurudev executar` (a opção `--max-recursao=N` muda o valor) e 100 no uso embutido. No Windows, a pilha do sistema limita o valor a cerca de 6500, ou 1600 no Python 3.10; acima disso, vale um limite menor, com aviso na saída de erro.

```guru
funcao sem_fim(Int n) -> Int { retorna sem_fim(n + 1); }
sem_fim(0);
```

```erro
profundidade maxima de recursao excedida
linha 1
```

### Anotação `#sem:`

`#sem: palavra`, escrita numa linha antes de uma função, é só uma anotação para quem lê o código. O analisador a aceita e a guarda na árvore do programa, e nada mais a usa:

- não é ligada à função que vem depois;
- não é verificada: qualquer palavra é aceita, e não há conferência de que a função faz o que a anotação diz;
- não garante pureza: uma função anotada com `#sem: puro` pode alterar variáveis de fora, escrever na saída e gravar arquivos, sem erro e sem aviso;
- não muda o resultado do programa, nem no interpretador nem na máquina virtual.

```guru
Int chamadas = 0;

#sem: puro
funcao dobro(Int n) -> Int {
    chamadas += 1;
    escrever("escrevendo dentro de uma funcao anotada como pura");
    retorna n * 2;
}

#sem: qualquer_palavra
escrever(dobro(21), chamadas);
```

```saida
escrevendo dentro de uma funcao anotada como pura
42 1
```

A verificação de pureza não existe nesta versão.

## Textos

O texto não muda: os métodos devolvem um texto novo. A posição começa em zero.

| Método | Resultado |
|---|---|
| `tamanho()`, `length()` | Quantidade de caracteres |
| `vazio()` | Verdadeiro para texto vazio |
| `maiusculo()`, `minusculo()` | Tudo em maiúsculas ou minúsculas |
| `maiusculo_primeiro()`, `minusculo_primeiro()` | Só a primeira letra |
| `trim()` | Sem espaços nas pontas |
| `contem(t)`, `comeca_com(t)`, `termina_com(t)` | Testes |
| `indice(t)`, `ultimo_indice(t)` | Posição da primeira e da última ocorrência; -1 se não há |
| `substring(inicio, fim)` | Trecho de `inicio` até antes de `fim` |
| `substituir(de, por)` | Troca todas as ocorrências |
| `dividir(separador)` | Lista de partes |
| `repetir(n)` | O texto repetido n vezes |
| `inverter()` | De trás para a frente |

```guru
String s = "  Guru Dev  ";
escrever(s.trim().tamanho());
escrever(s.trim().maiusculo());
escrever(s.trim().minusculo());
escrever("guru".maiusculo_primeiro() + " " + "Dev".minusculo_primeiro());
escrever("banana".contem("nan"));
escrever("banana".comeca_com("ba"));
escrever("banana".termina_com("x"));
escrever("banana".indice("an"));
escrever("banana".ultimo_indice("an"));
escrever("banana".indice("z"));
escrever("banana".substring(1, 4));
escrever("banana".substituir("a", "o"));
escrever("a,b,c".dividir(","));
escrever("ab".repetir(3));
escrever("abc".inverter());
escrever("".vazio());
escrever("abc".length());
escrever("abc"[1]);
```

```saida
8
GURU DEV
guru dev
Guru dev
verdadeiro
verdadeiro
falso
1
3
-1
ana
bonono
['a', 'b', 'c']
ababab
cba
verdadeiro
3
b
```

```guru
String s = "abc";
s[0] = "z";
```

```erro
String nao pode ser alterada por indice (linha 2)
linha 2
```

## Listas

A posição começa em zero. Posição fora da lista é erro.

| Método | Resultado | Altera a lista |
|---|---|---|
| `tamanho()`, `length()` | Quantidade de itens | Não |
| `vazio()` | Verdadeiro para lista vazia | Não |
| `primeiro()`, `ultimo()` | Primeiro e último item | Não |
| `contem(v)`, `indice(v)` | Teste e posição; `indice` de valor ausente é erro | Não |
| `fatia(inicio, fim)` | Lista nova com o trecho | Não |
| `copiar()` | Lista nova com os mesmos itens | Não |
| `juntar(separador)` | Texto com os itens | Não |
| `mapear(f)`, `filtrar(f)` | Lista nova com `f` aplicada ou com os itens aprovados | Não |
| `adicionar(v)`, `push(v)` | Põe no fim | Sim |
| `inserir(posicao, v)` | Põe na posição | Sim |
| `remover(v)` | Tira a primeira ocorrência do valor | Sim |
| `remover_ultimo()`, `pop()` | Tira e devolve o último | Sim |
| `ordenar()`, `inverter()` | Reordena | Sim |
| `limpar()` | Esvazia | Sim |

```guru
Array a = [3, 1, 2];
a.adicionar(5);
a.push(4);
a.inserir(0, 9);
escrever(a);
escrever(a.tamanho() + a.length());
escrever(a.primeiro() + a.ultimo());
escrever(a.contem(5));
escrever(a.indice(5));
escrever(a.fatia(1, 3));
a.remover(9);
escrever(a.remover_ultimo());
escrever(a.pop());
a.ordenar();
escrever(a);
a.inverter();
escrever(a.juntar("-"));
Array copia = a.copiar();
copia.limpar();
escrever(copia.vazio());
escrever(a);
a[0] = 30;
escrever(a[0]);

funcao quadrado(Int x) -> Int { retorna x * x; }
funcao grande(Int x) -> Bool { retorna x > 3; }
escrever(a.mapear(quadrado).filtrar(grande));
```

```saida
[9, 3, 1, 2, 5, 4]
12
13
verdadeiro
4
[3, 1]
4
5
[1, 2, 3]
3-2-1
verdadeiro
[3, 2, 1]
30
[900, 4]
```

```guru
Array a = [1, 2];
escrever(a[2]);
```

```erro
indice 2 fora dos limites: Array de tamanho 2 (linha 2)
linha 2
```

## Objetos

Um `Object` guarda pares de chave e valor, na ordem em que entraram. A chave é texto. `obj.chave` lê uma chave e devolve `nulo` se ela não existe; `obj["chave"]` exige que exista.

| Método | Resultado | Altera o objeto |
|---|---|---|
| `chaves()`, `valores()`, `itens()` | Listas de chaves, de valores e de pares | Não |
| `tem_chave(c)` | Teste | Não |
| `obter(c, padrao)` | Valor da chave, ou o padrão (ou `nulo`) | Não |
| `tamanho()`, `vazio()` | Quantidade de chaves e teste de vazio | Não |
| `copiar()` | Objeto novo com as mesmas chaves | Não |
| `remover(c)` | Tira a chave | Sim |
| `limpar()` | Esvazia | Sim |

```guru
Object o = {"nome": "Ana", "idade": 30};
o.cidade = "Rio";
o["idade"] = 31;
escrever(o);
escrever(o.chaves());
escrever(o.valores());
escrever(o.itens());
escrever(o.tem_chave("nome"));
escrever(o.obter("pais", "Brasil"));
escrever(o.obter("pais"));
escrever(o.pais);
escrever(o.tamanho());
Object c = o.copiar();
c.remover("cidade");
escrever(c.tamanho());
c.limpar();
escrever(c.vazio());
escrever(o.tamanho());
```

```saida
{'nome': 'Ana', 'idade': 31, 'cidade': 'Rio'}
['nome', 'idade', 'cidade']
['Ana', 31, 'Rio']
[['nome', 'Ana'], ['idade', 31], ['cidade', 'Rio']]
verdadeiro
Brasil
nulo
nulo
3
2
verdadeiro
3
```

```guru
Object o = {"a": 1};
escrever(o["b"]);
```

```erro
chave 'b' nao existe no objeto (linha 2)
linha 2
```

## Funções nativas

| Função | Resultado |
|---|---|
| `escrever(...)`, `imprimir(...)` | Escrevem os valores e quebram a linha |
| `escrever_erro(...)` | Como `escrever`, mas na saída de erro |
| `ler_entrada()` | Lê uma linha da entrada padrão |
| `ler_entrada_toda()` | Lê o que resta da entrada padrão, até o fim |
| `tamanho(v)` | Tamanho de texto, lista ou objeto |
| `tipo_de(v)` | Nome do tipo |
| `converter_int(v)`, `converter_float(v)`, `converter_string(v)`, `converter_bool(v)` | Conversões |
| `absoluto(n)`, `arredondar(n, casas)`, `teto(n)`, `piso(n)` | Arredondamentos |
| `div_inteira(a, b)` | Divisão inteira de dois `Int`, arredondada para baixo |
| `formatar_numero(n, casas)` | Texto com número fixo de casas decimais |
| `eh_numero(texto)` | Verdadeiro se o texto é um número em forma simples |
| `maximo(...)`, `minimo(...)` | Maior e menor |
| `potencia(base, expoente)`, `raiz(n, indice)`, `logaritmo(n, base)` | Potência, raiz e logaritmo |
| `seno(x)`, `cosseno(x)`, `tangente(x)` | Trigonometria, em radianos |
| `randint(inicio, fim)` | Inteiro sorteado entre os dois, inclusive |
| `hash(v)` | SHA-256 do valor, em hexadecimal |
| `para_json(v)`, `de_json(texto)` | Conversão de e para JSON |
| `pi`, `euler` | Constantes |

```guru
escrever(tamanho("abc") + tamanho([1, 2]) + tamanho({"a": 1}));
escrever(converter_int("42") + converter_int(3.9));
escrever(converter_float("2.5") * 2);
escrever(converter_string(10) + "!");
escrever(converter_bool(0));
escrever(absoluto(-7));
escrever(arredondar(3.14159, 2));
escrever(teto(2.1));
escrever(piso(2.9));
escrever(maximo(3, 9, 4));
escrever(minimo(3, 9, 4));
escrever(potencia(2, 10));
escrever(raiz(81));
escrever(raiz(27, 3));
escrever(logaritmo(100, 10));
escrever(arredondar(seno(0) + cosseno(0) + tangente(0), 3));
escrever(arredondar(pi, 4));
escrever(arredondar(euler, 4));
Int sorteado = randint(1, 6);
escrever(sorteado >= 1 && sorteado <= 6);
escrever(tamanho(hash("abc")));
escrever(de_json("{\"a\": [1, 2.5, true, null]}"));
escrever(de_json(para_json({"b": [1, "x"]})));
imprimir("fim");
```

```saida
6
45
5
10!
falso
7
3.14
3
2
9
3
1024
9
3
2
1
3.1416
2.7183
verdadeiro
16
{'a': [1, 2.5, verdadeiro, nulo]}
{'b': [1, 'x']}
fim
```

Funções nativas conferem a quantidade e o tipo dos argumentos.

```guru
escrever(tamanho(10));
```

```erro
tamanho() espera String, Array ou Object no argumento 1, recebeu Int
linha 1
```

### Divisão inteira

`div_inteira(a, b)` devolve o quociente inteiro de dois `Int`, arredondado para baixo: `div_inteira(-7, 3)` é `-3`, e não `-2`.

- A conta é feita só com inteiros, sem passar por `Float`, e é exata para números de qualquer tamanho. `piso(a / b)` passa por `Float` e pode errar em números de 16 algarismos ou mais.
- Só aceita `Int`. `Float` e `Bool` são erro, mesmo quando o valor é inteiro, como `7.0`.
- Divisão por zero é erro.
- Vale sempre `div_inteira(a, b) * b + a % b == a`.

```guru
escrever(div_inteira(7, 2));
escrever(div_inteira(-7, 3));
escrever(div_inteira(7, -3));
escrever(div_inteira(-7, 3) * 3 + -7 % 3);
Int grande = 90071992547409930;
escrever(div_inteira(grande, 10));
escrever(piso(grande / 10));
```

```saida
3
-3
-3
-7
9007199254740993
9007199254740992
```

```guru
escrever(div_inteira(7.0, 2));
```

```erro
div_inteira() espera Int no argumento 1, recebeu Float
linha 1
```

```guru
Int partes = 0;
escrever(div_inteira(10, partes));
```

```erro
div_inteira(): divisao por zero
linha 2
```

### Número com casas fixas

`formatar_numero(n, casas)` devolve um texto com exatamente `casas` casas decimais, de 0 a 20. O separador é sempre o ponto.

- `Float` segue o arredondamento do formato `.2f` do Python, feito sobre o valor binário guardado. `2.675` é guardado como 2.67499999..., e vira `"2.67"`. Num empate exato, como `0.125`, o último algarismo vai para o par: `"0.12"`.
- Por isso, `formatar_numero` **não serve para cálculo contábil**. Para dinheiro, faça a conta em centavos, com `Int`, e monte o texto no fim, como no segundo exemplo.
- `Int` é escrito exato, sem passar por `Float`.
- Número negativo que arredonda para zero mantém o sinal: `"-0.00"`.
- O resultado é `String`. Infinito e valor indefinido saem como `inf`, `-inf` e `nan`.

```guru
escrever(formatar_numero(12.5, 2));
escrever(formatar_numero(3.14159, 3));
escrever(formatar_numero(2.675, 2));
escrever(formatar_numero(0.125, 2));
escrever(formatar_numero(2.5, 0));
escrever(formatar_numero(7, 2));
escrever(formatar_numero(-0.001, 2));
escrever("R$ " + formatar_numero(1234.5, 2).substituir(".", ","));
```

```saida
12.50
3.142
2.67
0.12
2
7.00
-0.00
R$ 1234,50
```

```guru
Int centavos = 3 * 1999;
String resto = converter_string(centavos % 100);
se (centavos % 100 < 10) { resto = "0" + resto; }
escrever(div_inteira(centavos, 100) + "," + resto);
```

```saida
59,97
```

```guru
escrever(formatar_numero(1.5, 21));
```

```erro
formatar_numero(): as casas devem ficar entre 0 e 20
linha 1
```

### Texto numérico

`eh_numero(texto)` diz se o texto é um número em forma simples: sinal opcional (`+` ou `-`), algarismos de `0` a `9` e, se houver ponto, algarismos dos dois lados dele.

- Todo texto que `eh_numero` aceita é aceito por `converter_float`. Número grande demais para `Float` (acima de cerca de 1.8e308) é aceito e vira `inf` em `converter_float`.
- Não aceita espaços, nem no começo nem no fim; vírgula decimal (`"1,5"`); nem notação com expoente (`"1e3"`).
- Também não aceita `"inf"`, `"nan"`, `".5"`, `"5."`, sublinhado (`"1_000"`) nem algarismos de outros alfabetos. `converter_float` aceita essas formas, espaços nas pontas e expoente; `eh_numero` é mais restrita de propósito.
- O argumento tem de ser `String`.

```guru
escrever(eh_numero("12"), eh_numero("-3.50"), eh_numero("+4"));
escrever(eh_numero(" 12"), eh_numero("1,5"), eh_numero("1e3"));
escrever(eh_numero(".5"), eh_numero("5."), eh_numero(""));
String campo = "19.90";
se (eh_numero(campo)) { escrever(converter_float(campo) * 2); }
```

```saida
verdadeiro verdadeiro verdadeiro
falso falso falso
falso falso falso
39.8
```

```guru
escrever(eh_numero(12));
```

```erro
eh_numero() espera String no argumento 1, recebeu Int
linha 1
```

### Saída de erro e entrada até o fim

`escrever_erro(...)` formata os valores como `escrever` e os envia à saída de erro, com quebra de linha no fim. Serve para avisos que não devem se misturar ao resultado do programa.

`ler_entrada_toda()` devolve, num só texto, tudo o que resta da entrada padrão.

- No fim da entrada, ou sem entrada, devolve texto vazio. `ler_entrada()`, na mesma situação, é erro.
- Depois de `ler_entrada()`, devolve o que vem depois da linha já lida.
- O limite é de 64 MiB (67108864 bytes em UTF-8). Entrada maior é erro.
- Byte inválido na codificação da entrada padrão é erro. Em Linux e macOS, a codificação costuma ser UTF-8; no Windows, com a entrada vinda de arquivo ou de outro programa, pode ser a do sistema.
- Em Linux e macOS, as quebras de linha chegam como estão. No Windows, o Python entrega `\r\n` como `\n`.
- Num terminal, a função espera o sinal de fim de entrada: Ctrl+D, ou Ctrl+Z e Enter no Windows.
- Quando a saída padrão e a saída de erro vão para o mesmo destino, as linhas aparecem na ordem em que o programa as escreveu: `escrever_erro` esvazia antes a saída padrão.

No console abaixo, `< medidas.txt` entrega o arquivo como entrada padrão, e `2> avisos.txt` grava a saída de erro em outro arquivo.

```texto arquivo=medidas.txt
12.5
7
abc
3,2
-0.25
```

```guru arquivo=somar.guru
Float soma = 0.0;
Int ignoradas = 0;
para (String linha : ler_entrada_toda().dividir("\n")) {
    se (linha.vazio()) { continua; }
    se (eh_numero(linha)) {
        soma += converter_float(linha);
    } senao {
        escrever_erro("linha ignorada: " + linha);
        ignoradas += 1;
    }
}
escrever("soma: " + formatar_numero(soma, 2));
se (ignoradas > 0) { sair(2); }
```

```console
$ gurudev run somar.guru < medidas.txt 2> avisos.txt
soma: 19.25
[codigo de saida: 2]
$ cat avisos.txt
linha ignorada: abc
linha ignorada: 3,2
$ gurudev run somar.guru
soma: 0.00
```

Os erros das cinco funções desta seção (`div_inteira`, `formatar_numero`, `eh_numero`, `escrever_erro` e `ler_entrada_toda`) são erros da linguagem: têm linha e podem ser tratados com `tentar` e `capturar`.

Esses nomes não são reservados, como os das outras funções nativas. Função do programa com o mesmo nome substitui a nativa, e variável com o mesmo nome continua sendo variável.

```guru
funcao eh_numero(Int n) -> Bool { retorna n > 0; }
Int formatar_numero = 3;
escrever(eh_numero(5), formatar_numero + 1);
tentar {
    escrever(div_inteira(1, 0));
} capturar (erro) {
    escrever(erro.mensagem);
}
```

```saida
verdadeiro 4
div_inteira(): divisao por zero
```

## Arquivos, argumentos e código de saída

| Função | Resultado |
|---|---|
| `ler_arquivo(caminho)` | Conteúdo do arquivo, em UTF-8 |
| `escrever_arquivo(caminho, texto)` | Cria ou substitui o arquivo |
| `anexar_arquivo(caminho, texto)` | Escreve no fim do arquivo |
| `arquivo_existe(caminho)` | Verdadeiro se o caminho é um arquivo; falso para pasta ou caminho inexistente |
| `args()` | Lista dos argumentos do usuário, como `String`, sem o nome do programa |
| `sair(codigo)` | Encerra o programa na hora; `codigo` é `Int` de 0 a 255 |

- Os caminhos são relativos à pasta em que o comando foi executado. Só `importar` é relativo ao arquivo `.guru`.
- As quebras de linha não são traduzidas: o que é gravado é o que é lido.
- Arquivo que não está em UTF-8, arquivo inexistente e pasta no lugar de arquivo são erros da linguagem.
- `sair()` não é capturado por bloco de compensação. `Bool`, `Float` e `String` em `sair()` são erro.
- No uso embutido, sem `Permissoes`, o programa não lê, não grava e não importa.

```guru
ler_arquivo("dados.txt");
```

```erro
ler_arquivo(): acesso a arquivos nao permitido. Quem executa o programa precisa conceder permissao de leitura
linha 1
```

```guru
escrever("antes");
sair(verdadeiro);
```

```saida
antes
```

```erro
sair() espera Int no argumento 1, recebeu Bool
linha 2
```

```texto arquivo=lista.txt
uva
caju
```

```guru arquivo=arquivos.guru
escrever(args());
escrever(arquivo_existe("lista.txt"));
escrever(arquivo_existe("nao_ha.txt"));
Array linhas = ler_arquivo("lista.txt").trim().dividir("\n");
escrever(linhas);
escrever_arquivo("copia.txt", linhas.juntar(";"));
anexar_arquivo("copia.txt", ";fim");
escrever(ler_arquivo("copia.txt"));
sair(tamanho(args()));
escrever("nunca chega aqui");
```

```console
$ gurudev run arquivos.guru a -b --c
['a', '-b', '--c']
verdadeiro
falso
['uva', 'caju']
uva;caju;fim
[codigo de saida: 3]
$ gurudev run arquivos.guru
[]
verdadeiro
falso
['uva', 'caju']
uva;caju;fim
$ gurudev run --sem-arquivos arquivos.guru
[]
gurudev: erro em runtime — GuruDevError: arquivo_existe(): acesso a arquivos nao permitido. Quem executa o programa precisa conceder permissao de leitura
  em arquivos.guru, linha 2
[codigo de saida: 1]
```

## Classes

```guru
classe Animal {
    String nome = "";
    Int patas = 4;

    funcao iniciar(String nome) {
        this.nome = nome;
    }

    funcao som() -> String { retorna "..."; }

    funcao falar() -> String {
        retorna isto.nome + " faz " + this.som();
    }
}

classe Cao extends Animal {
    funcao som() -> String { retorna "au"; }

    funcao falar() -> String {
        retorna super.falar() + "!";
    }
}

Animal a = Animal("Bicho");
Cao c = Cao("Rex");
escrever(a.falar());
escrever(c.falar());
escrever(c.patas);
c.patas = 3;
escrever(c.patas);
Animal outro = c;
escrever(tipo_de(outro));
```

```saida
Bicho faz ...
Rex faz au!
4
3
Cao
```

- Atributos são declarados com tipo e valor inicial; o tipo é conferido a cada atribuição.
- `iniciar` é o construtor. A instância é criada chamando o nome da classe.
- `this` e `isto` são a instância. `super.metodo()` chama a versão da classe mãe.
- `extends` herda atributos e métodos. `implements` exige que a classe tenha os métodos da outra.
- Uma variável do tipo da mãe aceita instância da filha.

```guru
classe Forma {
    funcao area() -> Float { retorna 0.0; }
}

classe Quadrado implements Forma {
    Float lado = 1.0;
}
```

```erro
classe 'Quadrado' nao tem o metodo 'area' da interface 'Forma'
linha 5
```

```guru
classe Ponto { Int x = 0; }
Ponto p = Ponto();
p.x = "um";
```

```erro
tipo incompativel: Ponto.x e Int, recebeu String
linha 3
```

```guru
classe Ponto { Int x = 0; }
Ponto p = Ponto();
escrever(p.y);
```

```erro
atributo 'y' nao existe em 'Ponto'
linha 3
```

Limites conhecidos: método de instância e classe não podem ser usados como valor; não há atributos nem métodos de classe (estáticos); atributo não aceita `constante`.

## Módulos

`importar "caminho.guru" como nome;`

- O caminho é relativo ao arquivo que importa.
- Cada arquivo é carregado uma vez, mesmo importado de vários lugares.
- Os nomes do módulo ficam isolados: `nome.funcao()`, `nome.Classe()`, `nome.variavel`.
- Quem importa lê os nomes do módulo, mas não os altera.
- Nomes iniciados por `_` são privados do módulo.
- `importar` só vale no nível superior do arquivo.
- Arquivo ausente e importação circular são erros.

```guru arquivo=texto_util.guru
Int chamadas = 0;
String _separador = "-";

funcao titulo(String s) -> String {
    chamadas = chamadas + 1;
    retorna s.maiusculo() + _separador;
}

classe Par {
    Int a = 0;
    Int b = 0;
    funcao iniciar(Int a, Int b) { this.a = a; this.b = b; }
    funcao soma() -> Int { retorna this.a + this.b; }
}
```

```guru arquivo=usa_modulo.guru
importar "texto_util.guru" como util;

escrever(util.titulo("um"));
escrever(util.titulo("dois"));
escrever(util.chamadas);
util.Par p = util.Par(2, 3);
escrever(p.soma());
escrever(util._separador);
```

```guru arquivo=ausente.guru
importar "nao_existe.guru" como x;
```

```guru arquivo=ciclo_a.guru
importar "ciclo_b.guru" como b;
```

```guru arquivo=ciclo_b.guru
importar "ciclo_a.guru" como a;
```

```guru arquivo=dentro.guru
funcao carregar() {
    importar "texto_util.guru" como util;
}
```

```console
$ gurudev run usa_modulo.guru
UM-
DOIS-
2
5
gurudev: erro em runtime — GuruDevError: acesso a '_separador' nao permitido: nomes iniciados por '_' sao internos
  em usa_modulo.guru, linha 8
[codigo de saida: 1]
$ gurudev run ausente.guru
gurudev: erro em runtime — GuruDevError: importar: arquivo nao encontrado: 'nao_existe.guru' (procurado em 'nao_existe.guru')
  em ausente.guru, linha 1
[codigo de saida: 1]
$ gurudev run ciclo_a.guru
gurudev: erro em runtime — GuruDevError: importacao circular: ciclo_a.guru -> ciclo_b.guru -> ciclo_a.guru
  em ciclo_b.guru, linha 1
[codigo de saida: 1]
$ gurudev check dentro.guru
dentro.guru:2: erro: importar so pode aparecer no nivel do arquivo
gurudev check: 1 problema(s) em 1 arquivo(s).
[codigo de saida: 1]
```

## Erros

Todo erro de execução é um erro da linguagem, com mensagem em português, arquivo e linha. A linha de comando mostra a mensagem e, abaixo, `em arquivo.guru, linha N`. O código de saída é 1.

```guru arquivo=erro.guru
Array a = [1, 2];

escrever(a[5]);
```

```guru arquivo=sintaxe.guru
Int x = 1;
Int y = ;
```

```console
$ gurudev run erro.guru
gurudev: erro em runtime — GuruDevError: indice 5 fora dos limites: Array de tamanho 2 (linha 3)
  em erro.guru, linha 3
[codigo de saida: 1]
$ gurudev check sintaxe.guru
sintaxe.guru:2: erro: Erro sintático: token inesperado ';' (tipo: SEMICOLON) na linha 2
gurudev check: 1 problema(s) em 1 arquivo(s).
[codigo de saida: 1]
```

Sem `tentar`, um erro encerra a execução.

### tentar e capturar

`tentar { ... } capturar (erro) { ... }` executa o primeiro bloco. Se nele ocorrer um erro da linguagem, a execução passa para o segundo bloco e o programa continua depois dele. O nome entre parênteses é livre. Essa variável só existe dentro do `capturar` e recebe um `Object` com três chaves:

| Chave | Tipo | Conteúdo |
|---|---|---|
| `mensagem` | `String` | A mensagem do erro, a mesma que a linha de comando mostraria |
| `linha` | `Int` ou `nulo` | A linha em que o erro ocorreu |
| `arquivo` | `String` ou `nulo` | O arquivo `.guru` em que o erro ocorreu; `nulo` quando o programa não veio de um arquivo |

```guru
funcao dividir(Int a, Int b) -> Float {
    retorna a / b;
}
Array feitos = [];
tentar {
    feitos.adicionar("inicio");
    escrever(dividir(10, 4));
    escrever(dividir(1, 0));
    feitos.adicionar("fim");
} capturar (erro) {
    escrever("falhou: " + erro.mensagem);
    escrever(erro.linha);
}
escrever(feitos);
```

```saida
2.5
falhou: divisao por zero (linha 2)
2
['inicio']
```

- **O que captura:** todo erro da linguagem, ou seja, os que sem `tentar` encerrariam o programa com mensagem e linha.
- **O que não captura:** `sair()`, que encerra o programa com o código pedido; `retorna`, `quebra` e `continua`, que seguem o caminho normal para fora do `tentar`; o estouro de recursão (`profundidade maxima de recursao excedida` e pilha esgotada dentro de função nativa); e defeito interno do interpretador.
- **Nada é desfeito:** capturar um erro não desfaz o que já foi alterado antes dele. Variáveis, listas, objetos, atributos e arquivos ficam como estavam no momento do erro. No exemplo acima, `feitos` guarda `"inicio"`.
- **Escopo:** cada um dos dois blocos tem escopo próprio, como os blocos de `se`.
- **Aninhamento:** o `tentar` mais interno trata primeiro. Um erro dentro do `capturar` não é tratado pelo mesmo `tentar`: sobe para o `tentar` de fora, se houver, ou encerra o programa.
- **Compensação de bloco:** a compensação continua como era. Erro tratado por um `tentar` dentro do bloco não a aciona; erro fora de `tentar`, ou dentro de um `capturar`, a aciona.
- `importar` não pode ficar dentro de `tentar`: só vale no nível do arquivo.
- Não há bloco `finalmente` nem instrução para o programa criar um erro próprio.
- A máquina virtual não executa `tentar`: `gurudev compilar` recusa o programa e informa a linha.

```guru
tentar {
    tentar {
        escrever([1, 2][5]);
    } capturar (erro) {
        escrever("interno: " + erro.mensagem);
        escrever(nao_existe);
    }
    escrever("nao chega aqui");
} capturar (erro) {
    escrever("externo: " + erro.mensagem);
}
```

```saida
interno: indice 5 fora dos limites: Array de tamanho 2 (linha 3)
externo: variavel 'nao_existe' nao definida
```

```guru
funcao desce(Int n) -> Int {
    retorna desce(n + 1);
}
tentar {
    desce(0);
} capturar (erro) {
    escrever("nao captura");
}
```

```erro
profundidade maxima de recursao excedida
linha 2
```

Dentro de um bloco com compensação, o `tentar` trata o primeiro erro e a compensação trata o segundo:

```guru
$$bloco$$
¡codigo!
tentar {
    escrever(1 / 0);
} capturar (erro) {
    escrever("tratado pelo tentar");
}
escrever(nao_existe);
!/codigo!
$$compensacao$$
$$erro]
escrever("tratado pela compensacao");
$$/erro$$
$$/compensacao$$
$$/bloco$$
```

```saida
tratado pelo tentar
tratado pela compensacao
```

## Blocos e GuruMatrix

Um bloco reúne uma sobrescrita (os metadados) e o código. Os delimitadores valem com colchetes ou com cifrões: `[bloco]` e `$$bloco$$`, `[nivel="..."]` e `$$nivel="..."$$`, e assim por diante.

| Atributo da sobrescrita | Eixo | Valores |
|---|---|---|
| `ont` | i, categoria | `substancia`, `quantidade`, `qualidade`, `relacao`, `lugar`, `tempo`, `situacao`, `condicao`, `acao`, `paixao` |
| `clave` | j, campo ou relação semântica | `arte`, `ciencia`, `filosofia`, `tradicao_espiritual`, `similitude`, `homologia`, `equivalencia`, `simetria`, `equilibrio`, `compensacao` |
| `nivel` | k, nível hermenêutico | `literal`, `alegorico`, `moral`, `mistico`, `funcional`, `estetico`, `ontologico` |
| `tempo` | t, tempo de execução | `compilacao`, `interpretacao`, `execucao_linear`, `execucao_paralela`, `visualizacao` |
| `paradigma` | l, paradigma ou linguagem | Lista aberta; os seis primeiros índices são `orientado_a_objetos`, `funcional`, `imperativo`, `python`, `lua` e `javascript` |
| `raiz` | | Nome do bloco; não é eixo |

- Os índices contam a partir de 1. Eixo não declarado fica ausente; nada é inventado.
- Acentos e maiúsculas são equivalentes: `Ciência` e `ciencia` são o mesmo valor.
- Sinônimos aceitos: `espiritual` para `tradicao_espiritual`; `ter`, `fazer` e `sofrer` para `condicao`, `acao` e `paixao`; `visualizacao_educacao` para `visualizacao`.
- No eixo j, os quatro primeiros valores são campos do conhecimento e os seis últimos são as relações semânticas. Hoje as relações só classificam: nenhuma delas muda a execução.
- `clave="geral"` significa sem campo definido: o eixo j fica ausente.
- Os níveis 8 a 13 (`holistico`, `matematico`, `simbolico`, `parabolico`, `historico`, `linguistico`) são aceitos como anotação, fora da matriz: o eixo k fica ausente.
- Valor fora dos eixos é erro, com a linha, em `gurudev run`, `gurudev check`, `gurudev matriz` e `gurudev compilar`.
- A GuruMatrix classifica, consulta e rastreia. Ela nunca muda o resultado do programa.

```guru arquivo=matriz.guru
$$bloco$$
$$sobrescrita$$
$$nivel="Ontológico"$$
$$clave="Ciência"$$
$$ont="relacao"$$
$$tempo="execucao_linear"$$
$$paradigma="funcional"$$
$$raiz="FIS"$$
$$/sobrescrita$$
¡codigo!
funcao energia(Float m) -> Float { retorna m * 9.0; }
Float e = energia(2.0);
escrever(e);
!/codigo!
$$/bloco$$
[bloco]
[sobrescrita]
[nivel="holistico"]
[clave="geral"]
[paradigma="qiskit"]
[/sobrescrita]
¡codigo!
escrever(energia(1.0));
!/codigo!
[/bloco]
```

```guru arquivo=fora.guru
[bloco]
[sobrescrita]
[nivel="basico"]
[tempo="ontem"]
[/sobrescrita]
¡codigo!
escrever("rodou");
!/codigo!
[/bloco]
```

```console
$ gurudev run matriz.guru
18
9
$ gurudev matriz matriz.guru
GuruMatrix[i][j][k][t][l] — matriz.guru

linha  tipo      nome     i          j          k             t                  l            anotacoes
-----  --------  -------  ---------  ---------  ------------  -----------------  -----------  ----------------------------
16     bloco     -        -          -          -             -                  7 qiskit     clave=geral, nivel=holistico
1      bloco     FIS      4 relacao  2 ciencia  7 ontologico  3 execucao_linear  2 funcional  -
11     funcao    energia  4 relacao  2 ciencia  7 ontologico  3 execucao_linear  2 funcional  -
12     variavel  e        4 relacao  2 ciencia  7 ontologico  3 execucao_linear  2 funcional  -

Entradas: 4 | celulas ocupadas: 2 | sem coordenadas (fora da matriz): 0
Indices a partir de 1; '-' e coordenada ausente.
$ gurudev matriz --celula=4,2,7,3,2 matriz.guru
GuruMatrix[i][j][k][t][l] — matriz.guru
Consulta: celula 4,2,7,3,2

linha  tipo      nome     i          j          k             t                  l            anotacoes
-----  --------  -------  ---------  ---------  ------------  -----------------  -----------  ---------
1      bloco     FIS      4 relacao  2 ciencia  7 ontologico  3 execucao_linear  2 funcional  -
11     funcao    energia  4 relacao  2 ciencia  7 ontologico  3 execucao_linear  2 funcional  -
12     variavel  e        4 relacao  2 ciencia  7 ontologico  3 execucao_linear  2 funcional  -

Entradas: 3 | celulas ocupadas: 2 | sem coordenadas (fora da matriz): 0
Indices a partir de 1; '-' e coordenada ausente.
$ gurudev matriz --plano=l=qiskit matriz.guru
GuruMatrix[i][j][k][t][l] — matriz.guru
Consulta: plano l=qiskit

linha  tipo   nome  i  j  k  t  l         anotacoes
-----  -----  ----  -  -  -  -  --------  ----------------------------
16     bloco  -     -  -  -  -  7 qiskit  clave=geral, nivel=holistico

Entradas: 1 | celulas ocupadas: 2 | sem coordenadas (fora da matriz): 0
Indices a partir de 1; '-' e coordenada ausente.
$ gurudev check fora.guru
fora.guru:3: erro: nivel="basico" esta fora do eixo k da GuruMatrix (nivel hermeneutico) (linha 3). Valores aceitos: literal, alegorico, moral, mistico, funcional, estetico, ontologico; ou, como anotacao fora da matriz: holistico, matematico, simbolico, parabolico, historico, linguistico
fora.guru:4: erro: tempo="ontem" esta fora do eixo t da GuruMatrix (tempo de execucao) (linha 4). Valores aceitos: compilacao, interpretacao, execucao_linear, execucao_paralela, visualizacao
gurudev check: 2 problema(s) em 1 arquivo(s).
[codigo de saida: 1]
$ gurudev run fora.guru
gurudev: coordenada da GuruMatrix fora dos eixos; nada foi executado.
[codigo de saida: 1]
```

Com `--json`, a saída traz os eixos, as células ocupadas e as entradas. Coordenada ausente aparece como `null`.

```guru arquivo=minimo.guru
[bloco]
[sobrescrita]
[nivel="moral"]
[/sobrescrita]
¡codigo!
escrever(1);
!/codigo!
[/bloco]
```

```console
$ gurudev matriz --json --plano=k=moral minimo.guru
{
  "matriz": "GuruMatrix[i][j][k][t][l]",
  "indices_a_partir_de": 1,
  "eixos": {
    "i": {
      "nome": "categoria ontologica",
      "rotulos": [
        "substancia",
        "quantidade",
        "qualidade",
        "relacao",
        "lugar",
        "tempo",
        "situacao",
        "condicao",
        "acao",
        "paixao"
      ]
    },
    "j": {
      "nome": "campo do saber ou relacao semantica",
      "rotulos": [
        "arte",
        "ciencia",
        "filosofia",
        "tradicao_espiritual",
        "similitude",
        "homologia",
        "equivalencia",
        "simetria",
        "equilibrio",
        "compensacao"
      ],
      "sem_campo": "geral"
    },
    "k": {
      "nome": "nivel hermeneutico",
      "rotulos": [
        "literal",
        "alegorico",
        "moral",
        "mistico",
        "funcional",
        "estetico",
        "ontologico"
      ],
      "anotacoes_fora_da_matriz": [
        "holistico",
        "matematico",
        "simbolico",
        "parabolico",
        "historico",
        "linguistico"
      ]
    },
    "t": {
      "nome": "tempo de execucao",
      "rotulos": [
        "compilacao",
        "interpretacao",
        "execucao_linear",
        "execucao_paralela",
        "visualizacao"
      ]
    },
    "l": {
      "nome": "paradigma ou linguagem-alvo",
      "rotulos": [
        "orientado_a_objetos",
        "funcional",
        "imperativo",
        "python",
        "lua",
        "javascript"
      ],
      "lista_aberta": true
    }
  },
  "celulas_ocupadas": [
    {
      "coordenada": [
        null,
        null,
        3,
        null,
        null
      ],
      "entradas": 1
    }
  ],
  "entradas": [
    {
      "arquivo": "minimo.guru",
      "linha": 1,
      "tipo": "bloco",
      "nome": null,
      "coordenada": {
        "i": null,
        "j": null,
        "k": {
          "indice": 3,
          "rotulo": "moral"
        },
        "t": null,
        "l": null
      },
      "anotacoes": {}
    }
  ],
  "sem_coordenadas": [],
  "arquivo": "minimo.guru",
  "consulta": {
    "tipo": "plano",
    "valor": "k=moral"
  }
}
```

O vetor de significância mostrado por `gurudev run --significancia` é calculado a partir de um hash dos rótulos do bloco. Ele não mede significado.

### Série, paralelo e compensação

- `serie { ... }` executa as instruções em ordem, no mesmo escopo.
- `paralelo { ... }` hoje executa em série, na ordem escrita. Não há paralelismo.
- Um bloco pode ter compensação: se o código falha, o bloco de erro é executado. `sair()` não é capturado. O convívio com `tentar` está em [Erros](#erros).
- Subescritas em outra linguagem só executam Python, e só com `--allow-python-subescrita`. O que isso permite está em [Limites de segurança](#limites-de-segurança).
- `em python { ... }` executa o corpo como código GuruDev, na ordem escrita, e não como Python. `em` com outro nome de linguagem é erro.

```guru
serie {
    Int a = 1;
    escrever(a);
}
paralelo {
    escrever("primeiro");
    escrever("segundo");
}
escrever(a);
```

```saida
1
primeiro
segundo
1
```

### Casos gramaticais

Um caso pode vir antes de uma declaração (`DAT funcao ...`) ou como prefixo (`VOC.escrever(...)`, `DAT.x = 1`). O que cada um faz hoje:

| Caso | Efeito implementado |
|---|---|
| `VOC` | Registra o nome da função chamada ou definida (`call_log`) |
| `DAT` | Registra a variável como destinatária (`recipients`) |
| `ABL` | Guarda uma cópia independente do valor |
| `INS` | A função chamada não enxerga as variáveis de fora |
| `ACU` | Atribui, criando a variável se ela não existe |
| `NOM`, `GEN`, `LOC` | Aceitos; sem efeito na execução |

```guru
Array original = [1, 2];
ABL.copia = original;
copia.adicionar(3);
escrever(original);
escrever(copia);
ACU.novo = 10;
escrever(novo);
VOC.escrever("chamada registrada");
```

```saida
[1, 2]
[1, 2, 3]
10
chamada registrada
```

## Linha de comando

| Comando | O que faz |
|---|---|
| `gurudev run [opções] arquivo.guru [argumentos]` | Executa no interpretador |
| `gurudev check arquivo.guru` | Confere sintaxe, importações e GuruMatrix, sem executar |
| `gurudev matriz [opções] arquivo.guru` | Mostra a classificação na GuruMatrix |
| `gurudev compilar [opções] arquivo.guru` | Gera `arquivo.gurub` ao lado do fonte |
| `gurudev executar [opções] arquivo.gurub [argumentos]` | Executa na máquina virtual |
| `gurudev repl` | Modo interativo |
| `gurudev test` | Roda a suíte de testes do repositório |
| `gurudev --version`, `gurudev help` | Versão e ajuda |

As opções do `gurudev` vêm antes do arquivo. Tudo o que vem depois do arquivo pertence ao programa, inclusive o que começa com `-`. Opção desconhecida antes do arquivo é erro.

| Opção | Comandos | Efeito |
|---|---|---|
| `--sem-arquivos` | `run`, `executar` | O programa não lê nem grava arquivos |
| `--raiz-arquivos=PASTA` | `run`, `executar` | Arquivos e importações só dentro da pasta |
| `--max-recursao=N` | `run`, `executar` | Limite de chamadas aninhadas (padrão 1000) |
| `--significancia` | `run` | Mostra o bloco "Quantum Results" depois da saída |
| `--matriz-estrita` | `run` | Sem efeito, mantida por compatibilidade: valor fora dos eixos já é erro |
| `--allow-python-subescrita` | `run` | Executa subescritas Python |
| `--debug` | `run` | Diagnóstico do analisador |
| `--json`, `--celula=i,j,k,t,l`, `--plano=eixo=valor,...` | `matriz` | Saída em JSON e consultas |
| `--saida=ARQUIVO.gurub`, `--autoria=TEXTO` | `compilar` | Destino e texto de autoria |
| `--rastro`, `--max-passos=N` | `executar` | Visitas por coordenada e limite de saltos e chamadas |

Código de saída: 0 em sucesso, 1 em erro, ou o valor passado a `sair()`.

```guru arquivo=eco.guru
escrever(args().juntar(" | "));
```

```console
$ gurudev run eco.guru --sem-arquivos -x valor
--sem-arquivos | -x | valor
$ gurudev run --opcao-que-nao-existe eco.guru
gurudev: opcao desconhecida '--opcao-que-nao-existe'.
As opcoes do gurudev vem antes do arquivo; veja 'gurudev help'.
[codigo de saida: 1]
```

## Máquina virtual (GVM v0.1)

O interpretador (`gurudev run`) é o runtime completo, isto é, a parte que executa o programa: ele roda toda a linguagem descrita nesta referência. A máquina virtual (GVM) executa um subconjunto. `gurudev compilar` traduz o programa para um arquivo `.gurub`, e `gurudev executar` o roda. O interpretador é o gabarito: no que a máquina virtual executa, ela dá a mesma saída, o mesmo erro e o mesmo código de saída. O formato do arquivo e o conjunto de instruções estão em [GVM_IMPLEMENTACAO_v0.1.md](GVM_IMPLEMENTACAO_v0.1.md).

| Suportado | Recusado na compilação |
|---|---|
| Literais, variáveis, `constante`, operadores | Classes e `super` |
| Atribuição composta (`+=`, `-=`, `*=`, `/=`) | `tentar` e `capturar` |
| `se`, `enquanto`, `para`, para-cada, `break`, `continue` | `importar` |
| Funções, `retorna`, funções como valor | Compensação (`COMPENSATE` reservado) |
| Listas, objetos, textos e seus métodos | `paralelo` (`PARALLELIZE` reservado) |
| Funções nativas, arquivos, `args()`, `sair()` | Subescritas em outra linguagem e `em linguagem { ... }` |
| `[bloco]` com coordenada, `serie`, casos gramaticais, `#sem:` | Coordenada fora dos eixos |

O que a máquina virtual não executa, o compilador recusa. Nenhuma construção recusada é traduzida para algo de resultado diferente. A lista acima foi conferida em `gurudev/compilador.py`:

- As recusas da tabela informam a linha do programa.
- O compilador também recusa, com a linha, chamada com mais de 255 argumentos, função com mais de 255 parâmetros, lista literal com mais de 65535 itens e texto literal com mais de 1000000 de caracteres.
- Programa grande demais para o formato é recusado sem a linha: mais de 20000 blocos (cada função é um bloco), mais de 100000 constantes, mais de 2000000 de instruções no programa ou de 500000 num bloco, mais de 256 para-cada aninhados, expressão aninhada demais, ou arquivo `.gurub` acima de 16 MiB.
- O compilador tem recusa prevista para bloco plástico e para modulação, mas a gramática desta versão não tem sintaxe para eles: nenhum programa chega a essa recusa.
- `gurudev executar` não calcula o vetor de significância (`gurudev run --significancia`).

```guru arquivo=soma.guru
funcao soma(Array numeros) -> Int {
    Int total = 0;
    para (Int n : numeros) { total = total + n; }
    retorna total;
}
escrever(soma([1, 2, 3]));
escrever(soma([1, "dois"]));
```

```guru arquivo=com_classe.guru
Int x = 1;
classe Ponto { Int x = 0; }
```

```console
$ gurudev compilar soma.guru
gurudev compilar: soma.gurub (2 bloco(s), 36 instrucao(oes), 13 constante(s), 1784 bytes)
$ gurudev executar soma.gurub
6
gurudev: erro em runtime — GuruDevError: tipo incompativel: variavel 'total' e Int, recebeu String
  em soma.guru, linha 3
[codigo de saida: 1]
$ gurudev run soma.guru
6
gurudev: erro em runtime — GuruDevError: tipo incompativel: variavel 'total' e Int, recebeu String
  em soma.guru, linha 3
[codigo de saida: 1]
$ gurudev compilar com_classe.guru
gurudev compilar: erro: com_classe.guru: classe nao e suportado pela maquina virtual v0.1: Ponto (linha 2)
gurudev compilar: nada foi gravado.
[codigo de saida: 1]
```

## Uso embutido

```python
from gurudev import GVM, GuruDevError, Interpreter, Permissoes, compilar_fonte, parse

# interpretador: sem permissoes, nada de arquivos
interp = Interpreter(argumentos=["a", "b"])
interp.interpretar(parse('escrever(args()); sair(4);'))
print("codigo:", interp.codigo_saida)

# erro da linguagem, com a linha
try:
    Interpreter().interpretar(parse("Int x = 1;\nescrever(x / 0);"))
except GuruDevError as erro:
    print(erro, "| linha", erro.linha)

# permissao explicita, limitada a uma pasta
try:
    Interpreter(permissoes=Permissoes(ler=True, raiz=".")).interpretar(
        parse('ler_arquivo("../fora.txt");')
    )
except GuruDevError as erro:
    print(erro)

# maquina virtual
programa = compilar_fonte("escrever(6 * 7);", "embutido.guru")
GVM().executar(programa)
```

```saida
['a', 'b']
codigo: 4
divisao por zero (linha 2) | linha 2
ler_arquivo(): '../fora.txt' fica fora da pasta permitida
42
```

## Limites de segurança

Esta seção reúne o que a versão 1.2.0 faz e não faz para conter um programa. Cada item foi conferido no código (`gurudev/sistema.py`, `gurudev/cli.py`, `gurudev/interpreter.py`, `gurudev/nativas.py`, `gurudev/ir.py` e `gurudev/gurub.py`).

**O interpretador não isola o programa do computador.** O programa roda dentro do processo do Python, com o usuário e as permissões de quem chamou `gurudev`. As opções abaixo reduzem o que o programa alcança; não são barreira contra código hostil. Programa de origem desconhecida deve rodar com isolamento do sistema operacional: contêiner ou máquina virtual, usuário sem privilégio e sem rede.

### Acesso a arquivos

| Como o programa é executado | Leitura e gravação | `importar` |
|---|---|---|
| `gurudev run`, `gurudev executar` e `gurudev repl` | Qualquer caminho que o usuário possa ler ou gravar, inclusive caminho absoluto e com `..` | Qualquer arquivo `.guru`, no interpretador; a máquina virtual não tem `importar` |
| Com `--raiz-arquivos=PASTA` | Só dentro da pasta, depois de resolvidos `..` e links | Só dentro da pasta |
| Com `--sem-arquivos` | Nenhuma | Continua permitido |
| Uso embutido (`Interpreter()` e `GVM()`) sem `Permissoes` | Nenhuma | Nenhum |

- As funções são `ler_arquivo`, `escrever_arquivo`, `anexar_arquivo` e `arquivo_existe`. `escrever_arquivo` substitui o arquivo sem perguntar. Não há função para apagar arquivo, criar pasta ou listar pasta.
- `--raiz-arquivos` não vale para o arquivo passado na linha de comando, que é lido pelo próprio `gurudev`.
- A pasta permitida é conferida antes de o arquivo ser aberto. Se outro processo trocar o caminho por um link entre a conferência e a abertura, a conferência não protege.
- A linguagem não tem função de rede, de variável de ambiente, de criação de processo nem de execução de comando. A subescrita Python tem tudo isso, como descrito abaixo.

```guru arquivo=limites.guru
escrever(arquivo_existe("limites.guru"));
tentar {
    ler_arquivo("../fora.txt");
} capturar (erro) {
    escrever(erro.mensagem);
}
```

```console
$ gurudev run --raiz-arquivos=. limites.guru
verdadeiro
ler_arquivo(): '../fora.txt' fica fora da pasta permitida
$ gurudev run --sem-arquivos limites.guru
gurudev: erro em runtime — GuruDevError: arquivo_existe(): acesso a arquivos nao permitido. Quem executa o programa precisa conceder permissao de leitura
  em limites.guru, linha 1
[codigo de saida: 1]
```

### Interoperabilidade com Python

Um bloco pode trazer uma subescrita, que é um trecho em outra linguagem entre `¿python?` e `?/python?`.

- Sem `--allow-python-subescrita`, o trecho não é executado, e não há erro nem aviso.
- Com `gurudev run --allow-python-subescrita` (ou `Interpreter(allow_foreign_exec=True)`), o trecho é entregue ao `exec()` do Python com todas as funções embutidas. Ele pode importar qualquer módulo, ler e gravar qualquer arquivo, usar a rede e executar comandos do sistema.
- `--sem-arquivos` e `--raiz-arquivos` não valem para o trecho Python.
- As variáveis que o trecho cria passam a existir no programa GuruDev.
- Subescritas em outras linguagens são guardadas e não são executadas.
- Fora da subescrita, o programa não alcança objetos do Python: nomes iniciados por `_` são recusados e, por padrão, nenhum atributo do Python é consultado.
- A máquina virtual não executa subescritas: o compilador recusa. O Assistente recusa programa que contenha subescrita.

Só use `--allow-python-subescrita` com programa em que você confia como confiaria num programa Python.

```guru arquivo=subescrita.guru
[bloco]
¡codigo!
escrever("codigo GuruDev");
!/codigo!
[subescritas]
¿python?
with open("nota.txt", "w", encoding="utf-8") as f:
    f.write("gravado pelo Python")
conteudo = open("nota.txt", encoding="utf-8").read()
?/python?
[/subescritas]
[/bloco]
escrever(conteudo);
```

```console
$ gurudev run --sem-arquivos subescrita.guru
codigo GuruDev
gurudev: erro em runtime — GuruDevError: variavel 'conteudo' nao definida
  em subescrita.guru, linha 13
[codigo de saida: 1]
$ gurudev run --allow-python-subescrita --sem-arquivos subescrita.guru
codigo GuruDev
gravado pelo Python
$ gurudev compilar subescrita.guru
gurudev compilar: erro: subescrita.guru: subescrita em outra linguagem nao e suportado pela maquina virtual v0.1: python (linha 6)
gurudev compilar: nada foi gravado.
[codigo de saida: 1]
```

No primeiro comando, a subescrita não rodou, e por isso a variável `conteudo` não existe. No segundo, o Python gravou e leu um arquivo mesmo com `--sem-arquivos`.

### Limites de tamanho

| O que | Limite |
|---|---|
| Chamadas aninhadas | 1000 em `gurudev run` e `gurudev executar`; `--max-recursao=N` aceita de 1 a 100000. No uso embutido, 100 |
| `ler_arquivo()` | 64 MiB por arquivo, verificados antes da abertura. Se o arquivo crescer depois da verificação, a leitura pode ultrapassar esse limite |
| `ler_entrada_toda()` | 64 MiB |
| `repetir()` | Resultado de até 1000000 de caracteres |
| Inteiro escrito na saída | 4300 algarismos na configuração padrão do Python; acima disso, erro da linguagem. O limite é do Python: depende da versão e pode ser mudado na configuração dele (`PYTHONINTMAXSTRDIGITS`) |
| Inteiro escrito no código do programa | O mesmo limite do Python, da linha acima; quando ele é ultrapassado, o `gurudev` termina com erro interno do Python (defeito registrado no [BACKLOG](../BACKLOG.md)) |
| Passos da máquina virtual | Sem limite por padrão; `gurudev executar --max-passos=N` limita saltos e chamadas |
| Arquivo `.gurub` | Até 16 MiB, com linhas de até 4194304 caracteres e inteiros de até 4000 algarismos |

Não há limite para o tempo de execução, a memória, o tamanho de textos montados por `+`, o tamanho de listas e objetos, o tamanho de inteiros nas contas, o tamanho da saída nem o tamanho do que `escrever_arquivo` grava. Um laço sem fim roda até ser interrompido, e `gurudev run` não tem opção equivalente a `--max-passos`.

### Arquivo `.gurub` e Assistente

- O carregador trata o `.gurub` como entrada não confiável: confere o formato inteiro antes de executar e não usa `pickle`, `eval` nem `exec`. O `SHA-256` do rodapé confere integridade, não autoria. Os detalhes estão em [GVM_IMPLEMENTACAO_v0.1.md](GVM_IMPLEMENTACAO_v0.1.md).
- O servidor do Assistente não executa código por padrão. Quando a execução é ligada, o que só é aceito em endereço local, o programa roda sem arquivos e sem entrada padrão, com 5 segundos de tempo, saída de até 40000 bytes e limites de memória, CPU e tamanho de arquivo pedidos ao sistema operacional. Esses limites não equivalem a isolamento do sistema operacional. As regras estão em [POLITICA_ASSISTENTE.md](POLITICA_ASSISTENTE.md).

## Limites conhecidos

- Não há operador de divisão inteira: use `div_inteira`. `formatar_numero` não serve para cálculo contábil, e `eh_numero` não aceita espaços, vírgula decimal nem expoente.
- A mensagem de erro de execução do `gurudev` sai na saída padrão. Só `escrever_erro` usa a saída de erro.
- `tentar` não tem `finalmente`, o programa não cria erro próprio, e o estouro de recursão não é capturável. Não existem `%=` nem `++`.
- Tipos compostos não são conferidos, e os tipos multimodais não estão implementados.
- `constante` e a proteção de módulo valem para o nome, não para o valor alcançado por outro nome.
- `paralelo` executa em série.
- A GVM v0.1 não executa classes, `super`, `importar`, `tentar`, compensação, `paralelo`, subescritas nem `em`. O interpretador é o runtime completo.
- `#sem:` é só anotação: não é verificada e não garante pureza.
- O interpretador não isola o programa do computador: veja [Limites de segurança](#limites-de-segurança).
- O modo interativo não aceita `senao` nem `capturar` em linha separada, comentário de várias linhas nem blocos. Nele, `ler_entrada_toda()` consome as linhas seguintes da sessão.
- A lista completa e atualizada está em [BACKLOG.md](../BACKLOG.md).
