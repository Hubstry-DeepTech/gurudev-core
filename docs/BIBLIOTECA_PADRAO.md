# Biblioteca Padrão GuruDev®

Documentação oficial dos objetos, métodos e funções nativas da linguagem GuruDev®.  
**Estes nomes são reservados: não podem ser usados como identificadores de variáveis, funções do usuário, classes, etc.**

## Estado de implementação (runtime atual)

> Verificado em 07/10/2026 contra o interpretador deste repositório. O restante deste documento descreve a API planejada; esta seção registra o que executa hoje. Os contratos marcados como funcionando são verificados por `tests/test_contratos_biblioteca.py`.

| Documentado | Estado hoje | Use hoje |
|---|---|---|
| `VOC.escrever(texto)` | Funciona, com diferença: quebra a linha ao final, como `VOC.imprimir` | — |
| `VOC.imprimir(texto)` | Funciona | — |
| `VOC.ler()` | Não implementado | `ler_entrada()` |
| `NOM.versao()`, `NOM.autor()` | Não implementado | Sem equivalente |
| `Math.abs(n)` | Não implementado | `absoluto(n)` |
| `Math.sqrt(n)` | Não implementado | `raiz(n)` |
| `Math.ceil(n)`, `Math.floor(n)` | Não implementado | `teto(n)`, `piso(n)` |
| `Texto.tamanho(t)` | Não implementado | `tamanho(t)` |
| `Texto.maiusculo(t)`, `Texto.minusculo(t)` | Não implementado | `t.maiusculo()`, `t.minusculo()` (método do próprio texto) |

### Funções acrescentadas na 1.2.0

> Verificado em 31/12/2026. Funcionam no interpretador e na máquina virtual (GVM), com o mesmo resultado, e têm contrato em `tests/test_contratos_biblioteca.py`. A descrição completa, com exemplos executados pelos testes, está em [REFERENCIA_LINGUAGEM.md](REFERENCIA_LINGUAGEM.md), seção "Funções nativas".

| Função | O que faz | Limites |
|---|---|---|
| `div_inteira(a, b)` | Quociente inteiro de dois `Int`, arredondado para baixo: `div_inteira(-7, 3)` é `-3`. Exata para qualquer tamanho, sem passar por `Float` | Recusa `Float` e `Bool`. Divisão por zero é erro |
| `formatar_numero(n, casas)` | Texto com casas decimais fixas, de 0 a 20: `formatar_numero(12.5, 2)` é `"12.50"` | Segue o arredondamento do `.2f` do Python: `2.675` vira `"2.67"`. Não serve para cálculo contábil |
| `eh_numero(texto)` | Verdadeiro se o texto tem sinal opcional, algarismos e, se houver ponto, algarismos dos dois lados | Todo texto aceito é aceito por `converter_float`. Não aceita espaços, vírgula decimal nem notação com expoente |
| `escrever_erro(...)` | Escreve na saída de erro, com a mesma formatação de `escrever` | Esvazia antes a saída padrão: quando as duas vão para o mesmo destino, a ordem do programa é mantida |
| `ler_entrada_toda()` | Devolve o que resta da entrada padrão; texto vazio no fim da entrada | Limite de 64 MiB; acima disso, ou com byte inválido na codificação da entrada, erro |

Os erros dessas funções são erros da linguagem e podem ser tratados com `tentar` e `capturar`. Esses cinco nomes não são reservados: função ou variável do programa com o mesmo nome continua valendo.

## Objetos Globais

| Nome    | Descrição                              | Métodos Disponíveis           |
|---------|----------------------------------------|------------------------------|
| VOC     | Acesso ao console (saída e entrada)    | escrever, imprimir, ler      |
| NOM     | Propriedades do programa               | versao, autor                |
| Math    | Funções matemáticas                    | abs, ceil, floor, sqrt       |
| Texto   | Utilidades para manipulação de texto   | tamanho, maiusculo, minusculo|

## Métodos

### VOC

- `VOC.escrever(texto: String): void`  
  Escreve texto na saída padrão (sem nova linha).
  ```gurudev
  VOC.escrever("Olá, GuruDev!");
VOC.imprimir(texto: String): void
Escreve texto na saída padrão com nova linha.

gurudev
VOC.imprimir("Olá, GuruDev!");
VOC.ler(): String
Lê uma linha da entrada padrão.

gurudev
String nome = VOC.ler();
NOM
NOM.versao(): String
Retorna a versão do interpretador.

NOM.autor(): String
Retorna o autor do programa.

Math
Math.abs(numero: Int): Int
Math.ceil(numero: Float): Int
Math.sqrt(numero: Float): Float
Texto
Texto.tamanho(texto: String): Int
Texto.maiusculo(texto: String): String
Texto.minusculo(texto: String): String
Todos esses nomes são reservados e não podem ser sobrescritos. EOF

Crie docs/GRAMMAR_EXTRAS_VOC_EBNF.ebnf
cat <<'EOF' > docs/GRAMMAR_EXTRAS_VOC_EBNF.ebnf // Palavras-chave e nomes reservados RESERVED = "VOC" | "NOM" | "Math" | "Texto" | "escrever" | "imprimir" | "ler" | "tamanho" | "maiusculo" | "minusculo" | "abs" | "ceil" | "floor" | "sqrt" | "versao" | "autor" ;

// Identificador de usuário (não pode ser RESERVED) IDENTIFICADOR = LETTER (LETTER | DIGIT | "_")* ; IDENTIFICADOR_INVALIDO = IDENTIFICADOR onde IDENTIFICADOR ∈ RESERVED ; // Erro!

// Oração de código (nível superior) oracao_de_codigo = declaracao_variavel | chamada_funcao | comando_saida | ... ;

// Comando de saída de texto comando_saida = VOC "." ("escrever" | "imprimir") "(" argumento ")" ";" ;

// Chamada de função geral (exclui RESERVED) chamada_funcao = IDENTIFICADOR "(" argumento? ")" ";" ;

// Exemplo de declaração de variável (garante que não usa RESERVED) declaracao_variavel = tipo IDENTIFICADOR "=" expressao ";" ; EOF

Crie docs/SINTAXE.md
cat <<'EOF' > docs/SINTAXE.md

Sintaxe GuruDev® — Exemplos e regras
Comandos de saída
gurudev
VOC.escrever("Olá, mundo!");    // Válido
VOC.imprimir("Linha nova!");    // Válido
VOC.ler();                      // Válido
Declarações de variável
gurudev
String nome = "GuruDev";        // Válido
Int x = 42;                     // Válido
String VOC = "erro";            // Inválido: nome reservado
Chamada de funções
gurudev
Math.abs(-10);                  // Válido
Texto.tamanho("abc");           // Válido
Math.VOC();                     // Inválido: VOC não é método de Math
Exemplos de código inválido
gurudev
VOC = "teste";                  // Erro: VOC é reservado
func escrever() { ... }         // Erro: escrever é reservado
var Math = 123;                 // Erro: Math é reservado
Regras de terminador
Sempre use ponto-e-vírgula ao final de cada instrução. EOF

Crie docs/EXEMPLOS_VALIDACAO.md
cat <<'EOF' > docs/EXEMPLOS_VALIDACAO.md

Testes de Validação — GuruDev®
Válidos
gurudev
VOC.escrever("Tudo certo!");
String nome = VOC.ler();
Math.abs(-99);
Texto.maiusculo("abc");
Inválidos
gurudev
var escrever = "tentando";   // ERRO: nome reservado
func VOC() { ... }           // ERRO: nome reservado
VOC = 1;                     // ERRO: não pode sobrescrever objeto nativo
Texto.escrever("oi");        // ERRO: método não existe nesse objeto
