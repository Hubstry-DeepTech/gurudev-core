# Implementação da GuruMatrix 5D, Compilador e GVM

Documentação técnica da implementação de referência sobre o commit `a38acef` do
repositório `Hubstry-DeepTech/gurudev-core`, sem alteração dos módulos de fronteira
(`lexer`, `parser`, `ast_nodes`, `interpreter`, `nativas`, `erros`, `cli` e `repl`)
e sem adição de dependências externas.

---

## 1. Visão Geral dos Módulos

| Módulo | Responsabilidade |
|--------|------------------|
| `gurudev/gurumatrix.py` | Eixos 5D (base 1), normalização, validação, matriz esparsa, consultas por célula e por plano, saída em tabela e JSON. |
| `gurudev/compilador/ir.py` | Representação intermediária (`Instrucao`, `ParametroIR`, `BlocoCodigo`, `ModuloGurub`) e tabela fechada de opcodes. |
| `gurudev/compilador/compilador.py` | Compilador AST → IR com rastreamento de linha e coordenada 5D por instrução e recusa explícita de construtos fora do escopo. |
| `gurudev/compilador/gurub.py` | Serializador textual UTF-8 do formato `.gurub` v0.1.1 com `Authorship` e `Checksum: SHA256-...`. |
| `gurudev/gvm/vm.py` | Máquina virtual de pilha com quadros de chamada próprios, reaproveitamento direto das regras do interpretador e da tabela dinâmica de nativas. |
| `gurudev/gvm/carregador.py` | Carregador seguro de `.gurub` (entrada não confiável), sem `pickle`, `eval` ou `exec`. |
| `gurudev/comandos_gvm.py` | Pontos de entrada `cmd_matriz(args)`, `cmd_compilar(args)` e `cmd_executar(args)` para futura ligação à CLI. |

---

## 2. GuruMatrix 5D (`gurudev/gurumatrix.py`)

### 2.1 Eixos (contagem a partir de 1)

- **Eixo 1 (`i` — Ontologia, 10 categorias):**
  1. `Substância`, 2. `Quantidade`, 3. `Qualidade`, 4. `Relação`, 5. `Lugar`,
  6. `Tempo`, 7. `Situação`, 8. `Condição`, 9. `Ação`, 10. `Paixão`.
- **Eixo 2 (`j` — Campo/Relação Semântica, 10 valores de `GURU_MATRIX5D.md`):**
  1. `Arte`, 2. `Ciência`, 3. `Filosofia`, 4. `Tradição Espiritual` (alias `"espiritual"`),
  5. `Similitude`, 6. `Homologia`, 7. `Equivalência`, 8. `Simetria`,
  9. `Equilíbrio`, 10. `Compensação`.
  - O rótulo `"geral"` significa **ausência de campo** (`campo = None`) e não gera erro.
- **Eixo 3 (`k` — Nível Hermenêutico, 7 níveis na matriz):**
  1. `Literal`, 2. `Alegórico`, 3. `Moral`, 4. `Místico`, 5. `Funcional`,
  6. `Estético`, 7. `Ontológico`.
  - Os níveis **8 a 13** (`Holístico`, `Matemático`, `Simbólico`, `Parabólico`,
    `Histórico`, `Linguístico`) são aceitos como anotação em `nivel_estendido`,
    mantendo `hermeneutica = None` (fora da matriz 5D).
- **Eixo 4 (`t` — Tempo de Execução, 5 valores):**
  1. `compilacao`, 2. `interpretacao`, 3. `execucao_linear`,
  4. `execucao_paralela`, 5. `visualizacao` (também aceita `"visualizacao/educacao"`).
- **Eixo 5 (`l` — Paradigma):** eixo aberto; aceita qualquer texto não vazio,
  normalizado sem acentos e em minúsculas (espaços/hifens convertidos para `_`).

Acentos e maiúsculas são sempre equivalentes. Qualquer valor fora dos eixos gera
`ErroGuruMatrix` (subclasse de `GuruDevError`) contendo `linha N`.

### 2.2 Coordenadas Ausentes e Limite Conhecido do Parser (`a38acef`)

Coordenada ausente permanece ausente (`None`). No parser atual (`gurudev/parser.py`):

- `Bloco.gm_paradigma` recebe `"imperativo"` por padrão quando omitido, mas
  `Sobrescrita.paradigma` só é preenchido quando declarado no código. Assim,
  `extrair_coordenada_bloco` distingue com precisão paradigma declarado de padrão.
- `Bloco.gm_tempo` recebe sempre `"compilacao"` por padrão e `Sobrescrita` ainda
  não possui campo `tempo`. Enquanto o parser não expuser `sobrescrita.tempo`,
  `gm_tempo == "compilacao"` em `Bloco` é tratado como padrão do parser (e registrado
  em `padroes_parser`), mantendo `tempo = None`. Se uma versão futura do parser
  preencher `sobrescrita.tempo`, o valor passará a ser reconhecido automaticamente
  como declarado.

A matriz apenas **classifica, consulta e rastreia**. Ela nunca altera o resultado
da execução e **não utiliza** o vetor de significância baseado em hash do
interpretador atual.

---

## 3. Compilador e Construtos Não Suportados (`gurudev/compilador/`)

O compilador suporta: literais (`Int`, `Float`, `String`, `Bool`, `null`),
variáveis, `constante`, casos gramaticais (`VOC`, `NOM`, `ACU`, `DAT`, `GEN`,
`INS`, `LOC`, `ABL`), operadores aritméticos, unários, relacionais e lógicos
com curto-circuito (`&&`, `||`), `se`/`senao_se`/`senao`, `enquanto`, `para`,
`para-cada`, `break`/`quebra`, `continue`/`continua`, `serie`, funções, recursão,
parâmetros padrão (compilados em blocos `padrao` próprios), escopo léxico,
fechamentos, funções como valor, `return`/`retorna`, listas, objetos, acesso e
atribuição por índice e propriedade, e chamadas de métodos/funções nativas.

### Recusa explícita na compilação

São recusados em tempo de compilação com `ErroCompilacao` contendo `"não suportado"`
e `"linha N"`:

- `DefinicaoClasse` (`classe`)
- `BlocoCompensacao`, `BlocoErro`, `BlocoDesempenho`, `BlocoAlternativa` (`compensação`)
- `SubescritaLinguagem` (`subescrita`)
- `ExecucaoParalelo` (`paralelo`)
- `ExecucaoEm` (`bloco 'em'`)
- `BlocoPlastico`, `BlocoModulacao`, `ModulacaoAlvo`
- Qualquer nó de importação (`Importar` / `*import*`) e qualquer nó AST desconhecido.

Cada instrução emitida registra `linha` (herdando do nó, dos filhos imediatos ou
do bloco envolvente quando o parser PLY deixa `lineno=0` em não-terminais) e
`coordenada_id` (índice na tabela deduplicada de coordenadas 5D).

---

## 4. Conjunto de Instruções (Especificação + Acréscimos)

### 4.1 Opcodes reaproveitados de `GURU_INSTRUCTION_SETv01.md`

| Opcode | Operando | Semântica |
|--------|----------|-----------|
| `LOAD` | `Kxxxx` | Empilha constante do pool `[CONSTANTS]`. |
| `COMPARE` | `"==" \| "!=" \| "<" \| ">" \| "<=" \| ">="` | Desempilha `dir`, `esq`; empilha `Bool` seguindo `_iguais` / regras do interpretador. |
| `JUMP` | `pppp` | Salto incondicional para o índice de instrução `pppp` no bloco atual. |
| `CALL` | `{"argc": N, "caso": ...}` | Invoca chamável na pilha com `N` argumentos (quadro próprio na GVM ou nativa). |
| `RETURN` | *(nenhum)* | Retorna o valor no topo da pilha (em `<modulo>`, gera `return fora de funcao`). |

### 4.2 Acréscimos à especificação (`OPCODES_ACRESCIMO`)

Definidos para suportar execução completa da linguagem em máquina virtual de pilha:

| Categoria | Opcode | Operando | Semântica |
|-----------|--------|----------|-----------|
| Pilha / Tipos | `POP` | *(nenhum)* | Descarta o topo da pilha. |
| Pilha / Tipos | `TO_BOOL` | *(nenhum)* | Converte o topo da pilha para `Bool` (curto-circuito `&&`/`||`). |
| Pilha / Tipos | `HALT` | *(nenhum)* | Encerra o bloco `<modulo>`. |
| Escopos | `ENTER_SCOPE` | *(nenhum)* | Cria novo `Ambiente` filho no quadro atual. |
| Escopos | `EXIT_SCOPE` | *(nenhum)* | Restaura o `Ambiente` pai do quadro atual. |
| Variáveis | `DECL_VAR` | `{"nome","tipo","constante","caso","tem_valor","literal_nulo"}` | Declara variável ou constante validando tipo e caso gramatical. |
| Variáveis | `STORE_VAR` | `{"nome","caso","literal_nulo"}` | Atribui a variável existente (ou declara se `caso` presente), checando `constante` e tipo. |
| Variáveis | `LOAD_VAR` | `"nome"` | Lê variável estritamente via `env.get(nome)`. |
| Variáveis | `LOAD_IDENT` | `"nome"` | Resolve variável, função local, constante nativa ou nativa como `FuncaoValor`. |
| Funções | `DECL_FUNC` | `{"bloco": id, "caso": ...}` | Vincula o `BlocoCodigo` de função no `env.funcs` atual (capturando escopo léxico). |
| Funções | `RESOLVE_CALLABLE` | `{"nome","caso"}` | Resolve chamável antes de avaliar argumentos, mantendo ordem de erros do interpretador. |
| Operadores | `BINARY_OP` | `"+" \| "-" \| "*" \| "/" \| "%"` | Executa operação binária aritmética ou concatenação de `String`/`Array`. |
| Operadores | `UNARY_OP` | `"-" \| "!"` | Executa negação numérica ou lógica. |
| Controle | `JUMP_IF_FALSE` | `pppp` | Desempilha condição; salta para `pppp` se falsa. |
| Controle | `JUMP_IF_TRUE` | `pppp` | Desempilha condição; salta para `pppp` se verdadeira. |
| Controle | `ITER_INIT` | *(nenhum)* | Valida iterável (`Array`, `String`, `Object`) e empilha iterador na pilha de iteradores do quadro. |
| Controle | `ITER_NEXT` | `pppp` | Avança iterador do topo; empilha próximo item ou desempilha iterador e salta para `pppp`. |
| Controle | `ITER_POP` | *(nenhum)* | Remove iterador ativo do quadro (usado em `break` dentro de `para-cada`). |
| Controle | `FLOW_ERROR` | `"mensagem"` | Emite `GuruDevError` em tempo de execução (ex.: `break`/`continue` fora de laço). |
| Coleções | `BUILD_ARRAY` | `N` | Desempilha `N` elementos e empilha `list`. |
| Coleções | `BUILD_OBJECT` | `N` | Desempilha `N` pares `(chave, valor)`, valida chaves `String` e empilha `dict`. |
| Índices | `LOAD_INDEX` | *(nenhum)* | Valida índice via interpretador e empilha `alvo[indice]`. |
| Índices | `CHECK_IMMUTABLE` | `"raiz"` | Recusa mutação se a variável raiz estiver congelada (`constante`). |
| Índices | `CHECK_INDEX_WRITE` | *(nenhum)* | Valida alvo/índice e recusa escrita em `String` antes de avaliar o valor à direita. |
| Índices | `STORE_INDEX` | *(nenhum)* | Executa `alvo[indice] = valor`. |
| Propriedades | `LOAD_PROP` | `"prop"` | Lê propriedade de objeto (recusa nomes iniciados por `_`). |
| Propriedades | `LOAD_PROP_VAR` | `{"objeto","propriedade"}` | Lê propriedade de variável (inclui checagem de `super` e `_`). |
| Propriedades | `STORE_PROP` | `{"propriedade","origem"}` | Atribui propriedade em `Object`. |
| Métodos | `CHECK_METHOD_NAME` | `{"metodo","eh_id_super"}` | Valida nome de método (recusa `_` e `super`) antes de avaliar expressão receptora. |
| Métodos | `LOAD_METHOD_RECEIVER` | `{"objeto","metodo"}` | Valida nome de método e carrega variável receptora. |
| Métodos | `CALL_METHOD` | `{"metodo","argc","raiz","origem"}` | Despacha função guardada em `Object` ou métodos de `ObjectMethods`/`StringMethods`/`ArrayMethods`. |

---

## 5. Formato `.gurub` v0.1.1 e Carregador Seguro

Por padrão, o arquivo `.gurub` é salvo **ao lado do fonte `.guru`, com o mesmo nome**
(`caminho_gurub_padrao`). O arquivo possui 5 seções textuais UTF-8 na ordem estrita:

1. `[HEADER]`: `Signature: GURU`, `Version: 0.1.1`, `Encoding: UTF-8`, `Compiler`, `Source` (opcional).
2. `[CONTEXT]`: tabela esparsa `C0000..Cxxxx` de coordenadas 5D validadas.
3. `[CONSTANTS]`: literais tipados `K0000..Kxxxx` (`null`, `bool`, `int`, `float` finito, `str` JSON).
4. `[CODEBLOCKS]`: `BLOCK 0000` (`modulo`) seguido de blocos `funcao` e `padrao`, cada instrução anotada com `@L<linha> @C<xxxx>`.
5. `[FOOTER]`: `Checksum: SHA256-<64 hex>`, `Authorship: <autoria>`, `Compiled With`, `MatrixVersion: GuruMatrix[5D]`.
   - O rodapé **nunca** usa o campo `Signature` para autoria; o campo de autoria chama-se `Authorship`.

### Segurança do Carregador (`gurudev/gvm/carregador.py`)

Todo `.gurub` é tratado como **entrada não confiável**:

- Não utiliza `pickle`, `eval`, `exec`, `marshal` ou importação dinâmica.
- Aplica leitura limitada a `max_tamanho_bytes + 1` (padrão 10 MiB) em modo binário UTF-8, separando linhas **apenas por `\n`** (preservando separadores Unicode como `U+2028`, `U+2029`, `U+0085` e `\r` em textos, nomes e autoria).
- Aceita **apenas dígitos ASCII** (`0-9`) em todos os campos numéricos do formato e recusa literais inteiros com mais de 4.300 dígitos já na compilação (com linha).
- Recusa bytes nulos, UTF-8 inválido, seções ausentes/duplicadas/fora de ordem, versão desconhecida, constantes não finitas (`NaN`/`Infinity`), opcodes fora da allowlist, operandos malformados, índices de constante/coordenada/bloco inválidos, saltos fora dos limites do bloco e excesso de limites (`LimitesCarregador`).
- Valida estaticamente em todos os caminhos alcançáveis a **altura da pilha**, a **profundidade de escopos** e a **profundidade de iteradores** (`_verificar_fluxo_bloco`), garantindo convergência consistente, ausência de subfluxo/estouro e retorno/parada limpos; qualquer invariante de bytecode violada em execução direta é reportada como `"bytecode inválido"` sem vazar mensagens internas do Python.
- Verifica `Checksum: SHA256-...` com comparação em tempo constante (`hmac.compare_digest`).
- A gravação de `.gurub` é **atômica** (arquivo temporário no mesmo diretório + `fsync` + `os.replace`) e, quando a compilação falha, apenas o arquivo `.gurub` de destino obsoleto é removido.

> **Importante — Limite do SHA-256:** O checksum SHA-256 detecta **corrupção acidental**
> ou truncamento do arquivo `.gurub`, mas **não impede falsificação deliberada**. Um
> atacante que consiga modificar o arquivo também pode recalcular o SHA-256 do rodapé.
> Por isso, o carregador valida integralmente toda a estrutura, limites, opcodes,
> operandos, saltos e fluxo de pilha/escopos/iteradores independentemente do checksum;
> garantir autenticidade exigiria assinatura criptográfica com chave verificável fora do arquivo.

---

## 6. Máquina Virtual de Pilha (`gurudev/gvm/vm.py`)

- **Sem recursão do Python para chamadas GuruDev:** a GVM mantém uma pilha explícita
  de `QuadroChamada` dentro de um único laço iterativo (`_executar_laco`). Até mesmo
  a avaliação de valores padrão de parâmetros (`padrao_bloco`) usa quadros próprios
  via máquina de estado `_LigacaoPendente`, sem recursão Python.
- **Reaproveitamento das regras do interpretador e nativas:** utiliza diretamente
  `Ambiente`, `FuncaoValor`, `Builtins.registro()`, `StringMethods`, `ArrayMethods`,
  `ObjectMethods`, `_iguais`, `_eh_numero`, `_nome_tipo`, `_erro_operador`,
  `_recusar_nome_interno`, `Interpreter._verificar_tipo` e `Interpreter._validar_indice`.
- **Nativas novas sem alterar a GVM:** `Builtins.registro()` é consultado
  dinamicamente no início de cada execução; novas funções ou constantes nativas passam
  a funcionar automaticamente.
- **Sinal `SairPrograma` e argumentos:** se qualquer nativa lançar uma exceção cujo
  nome de classe (na MRO) seja `SairPrograma`, a GVM encerra de forma limpa devolvendo
  `codigo_saida = int(exc.codigo)`. Os argumentos do programa são recebidos por
  parâmetro em `GVM.executar(modulo, argumentos=...)` e repassados caso
  `Builtins.registro` passe a aceitá-los.
- **Ponte para `Array.mapear`/`filtrar`:** como `nativas.py` não é alterado e
  `ArrayMethods` recebe um callable Python, `_como_chamavel` entrega um adaptador que
  executa o corpo na própria pilha de quadros da GVM compartilhando o contador
  `max_recursao`.

---

## 7. Comandos Prontos para CLI (`gurudev/comandos_gvm.py`)

- `cmd_matriz(args) -> int`: inspeciona a GuruMatrix 5D de um `.guru` em tabela ou
  `--json`, com filtros de plano (`--ontologia`, `--campo`, `--hermeneutica`,
  `--tempo`, `--paradigma`) ou célula exata (`--celula`).
- `cmd_compilar(args) -> int`: compila `.guru` em `.gurub` ao lado do fonte (ou em
  `-o`/`--saida`) de forma atômica, aceitando `--autoria`; em caso de falha, remove
  apenas o `.gurub` de destino obsoleto.
- `cmd_executar(args) -> int`: aceita opções da GVM (`--rastro`, `--max-recursao`,
  `-h`/`--help`) apenas **antes** do arquivo `.gurub`; tudo o que vem após o `.gurub`
  (inclusive argumentos iniciados por `-`) pertence integralmente ao programa. Carrega
  com `carregar_gurub`, executa na `GVM` (lendo `Interpreter.MAX_RECURSAO`
  dinamicamente quando `--max-recursao` não é informado) e retorna o código de saída
  (incluindo o de `SairPrograma`).

Nenhum dos comandos permite que exceções cruas do Python cheguem ao usuário.

---

## 8. Teste Diferencial e Benchmarks

### 8.1 Resultado Diferencial (Interpretador = gabarito)

Executado ponta a ponta (`AST → Compilador → .gurub → Carregador Seguro → GVM`)
em **265 programas** (`tests/gvm/test_diferencial.py`, semente fixa `20261226`):

| Conjunto | Total | Iguais | Divergentes | Não suportados | Erro GuruMatrix | Erro de parse |
|----------|------:|-------:|------------:|---------------:|----------------:|--------------:|
| `examples/*.guru` | 10 | 3 | 0 | 6 | 1 | 0 |
| `tests/fuzz_regressoes/casos/*.guru` | 63 | 61 | 0 | 2 | 0 | 0 |
| `tests/fuzz_regressoes/conformidade/*.guru` | 60 | 30 | 0 | 24 | 1 | 5 |
| Corpus de contratos (`tests/`) | 12 | 12 | 0 | 0 | 0 | 0 |
| Gerados (semente `20261226`) | 120 | 120 | 0 | 0 | 0 | 0 |
| **Total** | **265** | **226** | **0** | **32** | **2** | **5** |

- Os **32 não suportados** correspondem exclusivamente a recusas explícitas na
  compilação: `classe` (17), `subescrita` (10), `paralelo` (3) e `compensação` (2).
- Os **2 erros de GuruMatrix** correspondem a `examples/ontologico.guru` e sua cópia
  em `conformidade/4a23a461057da314.guru`, que declaram `$$nivel="basico"$$` (fora dos
  eixos 1–7 e 8–13) e também contêm `subescrita`.

### 8.2 Medição de Tempo (Python 3.12.16, mediana de 7 execuções)

| Programa | Interpretador | GVM (execução) | Compilar + `.gurub` + Carregar + GVM | Razão (Interp/GVM) |
|----------|--------------:|---------------:|-------------------------------------:|-------------------:|
| 1. `fib(18)` recursivo | 123,39 ms | 120,38 ms | 121,81 ms | 1,02x |
| 2. Somatório iterativo (`para 1..2000`) | 27,94 ms | 35,46 ms | 36,43 ms | 0,79x |
| 3. Coleções (`mapear`/`filtrar` + objetos, 200 itens) | 5,07 ms | 6,31 ms | 7,94 ms | 0,80x |

A GVM atual prioriza fidelidade semântica, segurança de carregamento e independência
da pilha do Python (sem otimização de registradores ou slots locais por índice).
Por rodar em Python puro, seu desempenho é próximo ao interpretador em chamadas
recursivas e ligeiramente mais lento em laços curtos devido ao despacho por
instrução e ao controle explícito de escopos.
