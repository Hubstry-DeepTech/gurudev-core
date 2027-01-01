# GVM v0.1: compilador, arquivo `.gurub` e máquina virtual

Este documento descreve o que está **implementado** na versão 1.2.0 da linguagem. A GVM v0.1 e o formato GuruByte têm numeração própria. O interpretador (`gurudev run`) é o runtime completo; a GVM executa o subconjunto descrito abaixo. As especificações `GURU_COMPILER_SPECIFICATION.md`, `GURUBYTE_v0.1.1.md`, `GURU_INSTRUCTION_SETv01.md` e `GVM_v.0.1.1.md` continuam como desenho de referência; onde a implementação acrescenta ou deixa de fora algo, está dito aqui.

## Caminho de um programa

```text
arquivo.guru -> AST -> IR -> arquivo.gurub -> GVM
```

| Etapa | Módulo | O que faz |
|---|---|---|
| Análise | `gurudev/parser.py` | Texto para AST (o mesmo analisador do interpretador) |
| Compilação | `gurudev/compilador.py` | AST para IR; recusa o que a GVM não executa |
| IR e verificador | `gurudev/ir.py` | Instruções, blocos, coordenadas; confere operandos, saltos e pilha |
| Arquivo | `gurudev/gurub.py` | Grava e carrega o `.gurub` (texto UTF-8) |
| Execução | `gurudev/gvm.py` | Máquina de pilha com quadros próprios |
| Regras comuns | `gurudev/operadores.py` | Operadores, índices e tipos, usados também pelo interpretador |

## Comandos

```text
gurudev compilar [--saida=ARQUIVO.gurub] [--autoria=TEXTO] programa.guru
gurudev executar [--sem-arquivos] [--raiz-arquivos=PASTA] [--max-recursao=N]
                 [--max-passos=N] [--rastro] programa.gurub [argumentos]
```

`gurudev compilar` grava `programa.gurub` ao lado do fonte e não executa nada. Se o programa usa algo que a GVM não suporta, o comando para com a mensagem e a linha, e nada é gravado. Se havia um `.gurub` de compilação anterior no destino, ele é removido, para não passar por atual. Isso vale também quando o fonte não existe ou não pode ser lido. Se a remoção falhar, o comando avisa que o arquivo está desatualizado. Só é removido arquivo com extensão `.gurub` e com o cabeçalho do formato. A gravação é atômica: usa um arquivo temporário na mesma pasta, que só então toma o lugar do destino. `gurudev executar` entrega ao programa tudo o que vem depois do arquivo, como `gurudev run`.

## O que a GVM v0.1 executa

Literais, variáveis e `constante`, operadores, atribuição composta (`+=`, `-=`, `*=`, `/=`), `se`/`senao_se`/`senao`, `enquanto`, `para`, para-cada, `break`, `continue`, funções (com valor padrão, funções como valor e funções aninhadas), `retorna`, listas, objetos, métodos nativos de texto, lista e objeto, funções nativas (inclusive arquivos, `args()` e `sair()`), blocos `[bloco]` com coordenada e `serie`.

## O que o compilador recusa

| Construção | Mensagem | Motivo |
|---|---|---|
| `classe`, `super` | `classe nao e suportado pela maquina virtual v0.1` | Fora do escopo da v0.1 |
| `importar` | `importar nao e suportado pela maquina virtual v0.1` | Decisão 13 do autor |
| `tentar`/`capturar` | `tentar/capturar nao e suportado pela maquina virtual v0.1` | Tratar erro na GVM depende do mesmo mecanismo da compensação, ainda reservado |
| Bloco de compensação | `COMPENSATE esta reservado` | Decisão 5 do autor |
| `paralelo` | `PARALLELIZE esta reservado` | O interpretador executa em série; a GVM não fixa essa semântica |
| Subescrita em outra linguagem, `em linguagem { ... }` | `... nao e suportado pela maquina virtual v0.1` | Fora do escopo da v0.1 |
| Chamada com mais de 255 argumentos, função com mais de 255 parâmetros, lista literal com mais de 65535 itens, texto literal com mais de 1000000 de caracteres | `... nao e suportado pela maquina virtual v0.1` | Limites do formato |
| Coordenada fora dos eixos | `clave="banana" esta fora do eixo j ...` | Decisão 3 do autor |

As recusas da tabela citam `linha N`. Nenhuma construção recusada é traduzida para algo de resultado diferente.

- Programa grande demais para o formato é recusado sem a linha, com `programa compilado invalido: ...`, `programa aninhado demais para o compilador` ou `compilar: ...`: mais de 20000 blocos, mais de 100000 constantes, mais de 2000000 de instruções no programa ou de 500000 num bloco, mais de 256 para-cada aninhados, expressão aninhada demais, ou `.gurub` acima de 16 MiB.
- `gurudev/compilador.py` também tem recusa para bloco plástico e para modulação. A gramática desta versão não tem sintaxe para eles, e nenhum programa chega a essa recusa.

## Arquivo `.gurub`

Texto UTF-8, com quebras de linha `\n`, em cinco seções na ordem da especificação.

```text
[HEADER]
Signature: GURU
Version: 0.1.1
Encoding: UTF-8
Compiler: "GuruCompiler 1.0 (GuruMatrix 5D Ready)"
Source: "programa.guru"
[CONTEXT]
MatrixVersion: GuruMatrix[5D]
Paradigms: 6
P0001: "orientado_a_objetos"
...
Coordinates: 1
C0001: i=4 j=2 k=7 t=3 l=2 | L2 | ontology=relacao clave=ciencia hermeneutics=ontologico time=execucao_linear | -
[CONSTANTS]
Count: 3
K0001: int 2
K0002: str "x"
K0003: null
[CODEBLOCKS]
Count: 1
BLOCK 0001: MAIN instrs=3
  INSTR: LOAD K0001 | L1 -
  INSTR: DECLARE K0002 - 0 - | L1 C0001
  INSTR: HALT | H0 -
[FOOTER]
Authorship: -
SHA-256: <64 dígitos hexadecimais>
```

- **Coordenadas.** Os índices dos eixos contam a partir de 1 e eixo ausente é `-`. O eixo l aponta para a tabela `Paradigms` do próprio arquivo: as seis primeiras entradas são as de `GURU_MATRIX5D.md`, e as demais entram pela ordem em que aparecem no programa. Depois dos índices vêm a linha do bloco no fonte, os rótulos dos eixos i, j, k e t (conferidos contra os índices na carga) e as anotações fora da matriz (`nivel=holistico`, `clave=geral`).
- **Instruções.** Cada linha `INSTR` termina com a linha do fonte e a coordenada do bloco em que a instrução foi escrita: `L12 C0001`. `H12` indica linha herdada do comando que envolve a instrução; `-` indica instrução fora de qualquer bloco.
- **Referências.** `K` é constante, `B` é bloco, `C` é coordenada, `P` é paradigma e `@n` é a n-ésima instrução do mesmo bloco. Todas contam a partir de 1.
- **Blocos.** `MAIN` é o programa, `FUNC` é o corpo de uma função (com `PARAM` para cada parâmetro) e `EXPR` é o valor padrão de um parâmetro.
- **Rodapé.** `Authorship` traz o texto informado em `--autoria`, ou `-`. Não há rótulo `Signature` para autoria; `Signature: GURU`, no cabeçalho, é só a marca do formato. O `SHA-256` cobre todos os bytes anteriores à linha `SHA-256:`.

O `SHA-256` confere **integridade** (arquivo cortado ou alterado por engano). Ele não comprova autoria: quem altera o arquivo de propósito pode recalcular o valor. `Authorship` é uma declaração de quem compilou, sem verificação.

## Carregador: o `.gurub` é entrada não confiável

O carregador (`gurudev.gurub.desserializar`) lê texto com gramática fechada, linha a linha. Não usa `pickle`, `eval` nem `exec`. Antes de devolver o programa, confere:

1. tamanho do arquivo, UTF-8, quebras de linha e o `SHA-256`;
2. cabeçalho, ordem das seções e contagens;
3. tipo de cada constante (`null`, `bool`, `int`, `float`, `str`);
4. cada opcode e a quantidade e o tipo dos operandos;
5. índices de constantes, blocos e coordenadas, e alvos de salto dentro do bloco;
6. índices dos eixos dentro dos limites e rótulos coerentes com os índices;
7. profundidade da pilha e dos escopos e posição dos iteradores em todos os caminhos de cada bloco: `FOR_NEXT` exige um iterador no topo, nenhuma instrução usa iterador como valor e caminhos que se encontram têm de concordar; e término de cada bloco em `RETURN`, `HALT`, `RAISE` ou `JUMP`.

Qualquer falha vira `arquivo .gurub invalido: ...`, com a linha do `.gurub` quando há. A GVM repete a verificação antes de executar e transforma qualquer falha interna em erro da linguagem. Nomes vindos do arquivo nunca são usados para buscar atributos do Python; métodos chamáveis são só os das tabelas da linguagem.

Para executar `.gurub` de terceiros, use também `--max-passos=N` (limite de saltos e chamadas), `--sem-arquivos` e isolamento do sistema operacional. A GVM restringe a superfície, mas não é uma caixa de areia.

## Conjunto de instruções

Máquina de pilha. Da especificação `GuruInstructionSet v0.1.1`, a GVM v0.1 usa cinco opcodes: `LOAD`, `JUMP`, `CALL`, `RETURN` e `TAG`. Os demais opcodes abaixo são **acréscimos** desta implementação. Os outros opcodes da especificação (`DISPLAY`, `ECHO`, `SAVE`, `MAP_TO`, `BIND`, `TRANSLATE`, `EVALUATE`, `APPLY`, `IF`, `COMPARE`, `PARALLELIZE`, `COMPENSATE`, `EXPORT`, `IMPORT`, `TRANSCODE`, `INTEROP_MAP`, `EMOTE`, `TRACE`, `CLONE`, `MATRIX_LOOKUP`, `MATRIX_ROUTE`, `ANNOTATE`, `MENTOR_HINT`) ficam reservados: o carregador os recusa.

| Opcode | Operandos | Pilha | Efeito |
|---|---|---|---|
| `LOAD` | constante | → v | Empilha a constante. Na especificação, carrega um recurso; aqui, um literal |
| `LOAD_NAME` | nome | → v | Valor de um nome: variável, função, constante nativa ou função nativa |
| `LOAD_VAR` | nome | → v | Valor de uma variável (erro se não existe) |
| `DECLARE` | nome, tipo, marcas, caso | v → | Declara a variável; marcas: 1 aceita nulo, 2 constante |
| `STORE` | nome, marca, caso | v → | Atribui a variável existente, conferindo o tipo declarado |
| `POP` | | v → | Descarta o topo |
| `ADD` `SUB` `MUL` `DIV` `MOD` | | a b → r | Aritmética (`ADD` também concatena) |
| `EQ` `NE` `LT` `GT` `LE` `GE` | | a b → r | Comparação |
| `NEG` `NOT` | | a → r | Menos unário e negação |
| `TO_BOOL` | | a → b | Converte em verdadeiro ou falso |
| `JUMP` | alvo | | Salta |
| `JUMP_IF_FALSE` | alvo | c → | Salta se c é falso |
| `AND_JUMP` | alvo | a → [falso] | `&&`: se a é falso, empilha falso e salta |
| `OR_JUMP` | alvo | a → [verdadeiro] | `\|\|`: se a é verdadeiro, empilha verdadeiro e salta |
| `PUSH_SCOPE` `POP_SCOPE` | | | Abre e fecha um escopo de variáveis |
| `ITER` | | v → it | Prepara o percurso de lista, texto ou objeto |
| `FOR_NEXT` | alvo | it → it v | Próximo item; no fim, descarta o iterador e salta |
| `RAISE` | mensagem | | Erro da linguagem com a mensagem dada |
| `HALT` | | | Fim do programa (só no bloco principal) |
| `BUILD_LIST` | n | v1..vn → lista | Cria a lista |
| `NEW_OBJECT` | | → obj | Cria o objeto vazio |
| `CHECK_KEY` | | obj k → obj k | Exige chave de texto |
| `SET_ENTRY` | | obj k v → obj | Define a chave do objeto em construção |
| `GET_INDEX` | | alvo i → v | `alvo[i]` |
| `CHECK_INDEX` | | alvo i → alvo i | Confere o índice antes de calcular o valor a atribuir |
| `SET_INDEX` | | alvo i v → | `alvo[i] = v` |
| `GET_PROP` | nome | obj → v | `obj.nome` |
| `SET_PROP` | nome, origem | obj v → | `obj.nome = v` |
| `CHECK_CONST` | nome | | Recusa alterar o que parte de uma `constante` |
| `DEFINE` | bloco, marca | | Define a função do bloco no escopo atual |
| `RESOLVE` | nome, marca | → f | Acha a função a chamar, antes de avaliar os argumentos |
| `CALL` | n, caso | f a1..an → r | Chama a função. Na especificação, invoca um bloco |
| `CALL_METHOD` | método, n, origem, raiz | obj a1..an → r | Chama método nativo ou função guardada no objeto |
| `RETURN` | | v → | Retorna v ao chamador, conferindo o tipo de retorno |
| `TAG` | coordenada | | Registra a entrada num `[bloco]` com essa coordenada |

`TAG` só conta visitas (`gurudev executar --rastro`). A coordenada nunca muda o resultado do programa.

### Atribuição composta sem opcode novo

`x += v` em variável é compilado exatamente como `x = x + v`. Em item e em atributo, o alvo é usado duas vezes (na leitura e na gravação) e precisa ser avaliado uma só. Como não há instrução para duplicar o topo da pilha, o compilador guarda o alvo e o índice em variáveis temporárias de um escopo aberto só para a instrução:

```text
a[i] += v      CHECK_CONST a; PUSH_SCOPE; <a>; DECLARE @alvo; <i>; DECLARE @indice;
               LOAD_VAR @alvo; LOAD_VAR @indice; CHECK_INDEX;
               LOAD_VAR @alvo; LOAD_VAR @indice; GET_INDEX; <v>; ADD; SET_INDEX; POP_SCOPE
o.nome += v    CHECK_CONST o; PUSH_SCOPE; <o>; DECLARE @alvo;
               LOAD_VAR @alvo; LOAD_VAR @alvo; GET_PROP nome; <v>; ADD; SET_PROP nome; POP_SCOPE
```

`@` não existe em nomes da linguagem: o programa não consegue escrever nem ler `@alvo` e `@indice`. O formato `.gurub` e a máquina virtual não mudaram.

## Comportamento em relação ao interpretador

O interpretador é o gabarito. A GVM usa os mesmos valores, as mesmas funções nativas e as mesmas regras de operadores e tipos, e segue a mesma ordem de avaliação. O teste diferencial (`diferencial/comparar.py`, `tests/test_diferencial.py`) compara saída, mensagem de erro, linha do erro e código de saída.

Diferenças conhecidas e intencionais:

- Chamadas de função não ocupam a pilha do Python. O limite de recursão é o mesmo valor (`max_recursao`), mas a GVM o alcança sem reservar pilha.
- `gurudev executar` não imprime o bloco "Quantum Results" (`gurudev run --significancia`). O vetor de significância vem de um hash dos rótulos e não é calculado pela GVM.
- `call_log` e `recipients` (casos VOC e DAT) são mantidos; `hermeneutic_log` e `significance_vectors`, não.
