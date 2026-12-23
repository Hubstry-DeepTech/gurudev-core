> **Registro histórico (21/12/2026).** Retrato do repositório no commit `93569e0`, trazido do PR #32. Vários itens já foram concluídos; a situação atual está em [`BACKLOG.md`](../../BACKLOG.md).

# Auditoria de Prontidão (*Ready-to-Go*) — GuruDev Core

- **Repositório auditado:** `Hubstry-DeepTech/gurudev-core`
- **Commit base em `main`:** `93569e0` (`Merge pull request #30 from Hubstry-DeepTech/docs/licenca-corrigida-autorizacao-comercial`)
- **Branch da auditoria:** `audit/ready-to-go-plan`
- **Ambiente de verificação:** Linux (Ubuntu 24.04), Python 3.12.3/3.12.16, `pytest 9.2.0`, `coverage 7.17.3`, `ply 3.11`, `black`, `ruff`, `mypy`
- **Nota metodológica sobre rede:** A VM de auditoria possui acesso restrito de rede (PyPI indisponível offline); a dependência declarada `ply==3.11` foi carregada em ambiente virtual isolado fora do repositório para execução integral da suíte de testes, cobertura e sondas empíricas. Os dados de CI remoto foram consultados via `gh` no repositório GitHub.

---

## 1. Sumário Executivo e Veredito de Maturidade

**Veredito atual: NÃO pronta para uso por terceiros (*not ready to go*).**

A GuruDev possui hoje um **interpretador prototípico funcional em checkout local** — com lexer/parser PLY, variáveis, controle de fluxo, funções com parâmetros padrão, classes simples com verificação de tipos primitivos nos atributos, 25 funções/constantes nativas, 17 métodos de `String`, 18 métodos de `Array`, blocos ontológicos com vetor R⁵/R⁶, um MVP sólido de portão de evidências (`evidence_gate`) e uma suíte de regressão construída a partir de fuzzing real (`fuzz/`).

Entretanto, **para uso por terceiros**, existem bloqueadores objetivos em múltiplas camadas:

1. **Empacotamento impróprio para PyPI:** `pyproject.toml` empacota um pacote top-level chamado `src` (`gurudev = "src.cli:main"`), exige `setuptools>=83.0.0`, não inclui `alexandria/data/*.json` em `package-data` e omite a dependência `click` usada por `alexandria/cli.py`.
2. **CI vermelho na `main`:** o job `lint` falha (`black --check` reprova 19 de 21 arquivos), o que faz o job `build` ser **pulado** (`skipped`) em todo push e PR.
3. **Lacunas estruturais de linguagem:** não há indexação de arrays (`a[0]`), literal de objeto/mapa (`{}`), encadeamento de métodos (`a.b().c()`), literal `nulo`/`null`, escapes em strings (`\n`, `\t`), avaliação em curto-circuito em `&&`/`||`, sistema de módulos/imports nem checagem de tipos em variáveis/parâmetros/retornos.
4. **Conflitos na gramática e exceções Python vazando:** o parser PLY gera **151 conflitos *shift/reduce* e 42 *reduce/reduce*** (com 1 regra rejeitada), erros léxicos imprimem aviso e **deixam o programa executar com exit 0**, e 56 casos de regressão do fuzzing (famílias F5, F6, F7, F9, F10) ainda vazam exceções Python cruas (`TypeError`, `ZeroDivisionError`, `ValueError`, `RecursionError`, etc.).
5. **Bug silencioso em `[subescritas]`:** `Bloco` define o atributo `subescritas`, mas `Interpreter._exec_bloco_com_compensacao` lê `bloco.subscritas` (sem "e"), fazendo com que nenhuma subescrita em blocos seja executada de fato.
6. **CLI/REPL quebrados antes desta PR:** `gurudev repl` e `gurudev test` falhavam imediatamente com `ImportError: cannot import name 'GuruDevInterpreter'` e exibiam versão legada `v0.1.0-alpha` (corrigidos com testes nesta PR; detalhes na seção 2.3 e no corpo do PR).
7. **Licença e governança ambíguas:** o repositório usa BSL 1.1 (não Open Source, proíbe uso comercial sem acordo), mas diversos arquivos em `src/quantum_result.py`, `alexandria/` e `experiments/` ainda declaram `Licenca: MIT`; não há `CHANGELOG.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, templates de PR/Issue nem tags/releases.

---

## 2. O Que Funciona Hoje (Comandos e Saída Real)

### 2.1. Suíte de Testes Automatizados

**Baseline no commit `93569e0` (antes das correções desta PR):**

```bash
python -m pytest tests/ assistente/ benchmarks/ -v --tb=short -rsxX
```

Resultado real obtido:
```text
668 passed, 58 xfailed in 31.24s
```
*(726 testes coletados; 0 falhas; 58 falhas esperadas rigorosas `xfail(strict=True)`).*

**Após as correções pequenas de CLI/REPL + novos testes (`tests/test_cli_repl.py`) nesta PR:**

```bash
python -m pytest tests/ assistente/ benchmarks/ -q
```

Resultado real obtido:
```text
683 passed, 58 xfailed in 38.45s
```
*(741 testes coletados; +15 testes unitários de CLI/REPL passando).*

### 2.2. Exemplos `.guru` que Executam com Sucesso (8 de 10)

Todos os 8 comandos abaixo foram executados via `python -m src.cli run <arquivo>` com código de saída `0`:

| Exemplo | Saída resumida verificada | Exit |
|---|---|---|
| `examples/hello.guru` | `Ola, GuruDev!` / `10 + 20 = 30` / `1` `2` `3` / `Trim: GuruDev` / `Maiusculo: GURUDEV` | `0` |
| `examples/calc.guru` | `10 + 20 = 30`, `50 - 15 = 35`, `3 * 7 = 21`, `100 / 4 = 25`, `Ultimo resultado: 25.0`, `Nome: GURUDEV`, `Numeros ordenados: 1, 2, 3, 5, 7, 8, 9` | `0` |
| `examples/fluxo.guru` | `pequeno`, `B`, `0..4`, `0..2` | `0` |
| `examples/funcoes.guru` | `Ola, Mundo!`, `dobrar(21) = 42`, `3 + 7 = 10`, `5! = 120`, parâmetros padrão (`Ana, 0, N/A` / `Bob, 30, N/A` / `Eve, 25, Sao Paulo`) | `0` |
| `examples/teoria_geral_funcao.guru` | Parâmetros opcionais, `#sem: puro`/`efeito` (aceitos sintaticamente), casos gramaticais (`NOM`/`DAT`/`ACU`), `Media de 8, 10 e 7: 8.333333333333334` | `0` |
| `examples/ontologico.guru` | Execução direta + bloco `[bloco]`/`[sobrescrita]`/`¡codigo!` + `String methods: GURUDEV` | `0` |
| `examples/demo_interpreter.guru` | Variáveis, recursão (`5! = 120`, `fib(10) = 55`), laços `for`/`for-each`/`while`, nativas (`hash`, `tamanho`, `absoluto`, `raiz`, `arredondar`, `seno`, `maximo`, `minimo`), classe `Pessoa`, bloco `serie` | `0` |
| `examples/quantum_demo.guru` | Executa código + imprime bloco `R5 (Vetor de Significancia)` com `norm: 1.370464` *(ver ressalva na seção 3.3: não gera R⁶ nem executa a subescrita Python)* | `0` |

### 2.3. Outros Módulos Executados com Evidência

- **`python -m evidence_gate.demo --simulado`** (exit `0`):
  ```text
  - Quem e o agente de contratacao?
    VALIDADO_LITERAL: resposta e afirmacoes sao trechos literais verificados [0.02 s]
  - A lei vale para os Municipios?
    REVISAO_SEMANTICA: ha parafrase ou inferencia nao demonstrada [0.0 s]
  - Qual e a multa por atraso na entrega?
    BLOQUEADO: citacao nao localizada na fonte [0.0 s]
  ```
- **`python examples/run_example.py`** (exit `0`): tokeniza 15 tokens e gera AST `Programa` com 1 elemento.
- **`python examples/basic_usage.py`** (exit `0`): executa `LanguageAnalyzer` (23 linguagens), `TypeMapper`, `CodeTranslator` (porém a tradução Python→JS gera chaves duplicadas inválidas, ver seção 4.6).
- **CLI/REPL após correção desta PR:**
  ```text
  $ python -m src.cli --version
  GuruDev v1.2.0a0 (Hubstry-DeepTech)
  $ printf 'Int x = 10;\nescrever(x * 3);\nsair\n' | python -m src.cli repl
    GuruDev REPL v1.2.0a0
    Hubstry-DeepTech
    Digite codigo GuruDev. "sair" para encerrar.
  gurudev> gurudev> 30
  gurudev>
  ```

---

## 3. O Que Está Quebrado ou Pendente (Evidência Executada)

### 3.1. Exemplos Pendentes (`examples/*_pendente.guru`)

Ambos estão marcados como `xfail(strict=True)` em `tests/test_examples.py` e falham no parsing:

1. **`examples/demo_interpreter_pendente.guru`** (exit `1`):
   ```text
   Erro sintático: token inesperado '{' (tipo: LBRACE) na linha 17
   Erro sintático: token inesperado '!/codigo!' (tipo: CODIGO_END) na linha 124
   gurudev: falha no parsing — AST vazia.
   ```
   *Causa:* linha 17 usa `Object config = {};`, mas a gramática não suporta literal de objeto/dicionário (`{}`).
2. **`examples/hello_pendente.guru`** (exit `1`):
   ```text
   Erro sintático: token inesperado '.' (tipo: DOT) na linha 24
   Erro sintático: token inesperado ')' (tipo: RPAREN) na linha 24
   gurudev: falha no parsing — AST vazia.
   ```
   *Causa:* linha 24 usa `texto.trim().maiusculo()`, mas `p_chamada_metodo` só aceita `ID DOT ID LPAREN ...` (sem recursão pós-fixada).

### 3.2. Quebras Confirmadas no Baseline (`93569e0`)

| Item | Comando / Evidência no baseline `93569e0` | Estado nesta PR |
|---|---|---|
| **REPL (`gurudev repl`)** | `ImportError: cannot import name 'GuruDevInterpreter' from 'src.interpreter'` na 1ª linha digitada | **Corrigido + testado** |
| **Comando `gurudev test`** | Invocava `run_interpreter_test.py` → `ImportError: cannot import name 'GuruDevInterpreter'` | **Corrigido + testado** (chama `pytest`) |
| **Versão da CLI/REPL** | `gurudev --version` imprimia `v0.1.0-alpha` (vs `1.2.0a0` em `pyproject.toml`) | **Corrigido + testado** |
| **CI Job `lint` em `main`** | Run `41207087063`: `lint` **failure** (`black --check src/ alexandria/` falha em 19/21 arquivos); `build` **skipped** | Pendente (P0 — não reformatação ampla nesta PR) |
| **Subescritas em `[bloco]`** | `src/interpreter.py:209` lê `bloco.subscritas`, mas `Bloco` (`src/ast_nodes.py:68`) define `subescritas`. Em `examples/quantum_demo.guru`, o bloco `¿python?` não executa e nunca imprime. | Pendente (P0 — exige decisão de segurança/opt-in) |
| **`alexandria/cli.py`** | `python -m alexandria.cli --help` → `ModuleNotFoundError: No module named 'click'` (`click` não declarado em `pyproject.toml`) | Pendente (P0 empacotamento) |
| **56 casos de regressão de fuzzing** | `tests/test_fuzz_regressoes.py`: 56 `XFAIL` (42 F7, 11 F5, 1 F6, 1 F9, 1 F10) | Pendente (P0 — PR #27 aberto para F9 parte 1) |

### 3.3. Ressalva sobre `examples/quantum_demo.guru`

Apesar do nome e da seção `GuruDev (R) Quantum Results` na CLI, o exemplo declara `[raiz="QUANTUM"]` mas **não** declara `[$$paradigma="quantico"$$]` (logo `gm_paradigma` assume default `"imperativo"`). Por isso, ao rodar `gurudev run examples/quantum_demo.guru`, o runtime **não** aciona `_hexarelacional_vector` (R⁶) nem `dispatch_quantico()` (`QuantumResult`) — apenas o vetor R⁵ de hash categórico. Além disso, a subescrita `¿python?` nas linhas 70–73 é ignorada pelo typo `subscritas`.

---

## 4. Auditoria Detalhada por Camada

### 4.1. Linguagem (Lexer, Parser, Interpretador e Sistema de Tipos)

Sondas empíricas executadas diretamente sobre `src.parser.parse` + `src.interpreter.Interpreter`:

| Sonda | Código executado | Resultado real | Classificação da lacuna |
|---|---|---|---|
| **Indexação de array** | `Array a = [10, 20]; escrever(a[0]);` | `Erro sintático: token inesperado '['` | **P0** — sem `a[i]` nem `a[i] = v` |
| **Literal de objeto/mapa** | `Object o = {};` | `Erro sintático: token inesperado '{'` | **P0** — quebra `demo_interpreter_pendente.guru` |
| **Encadeamento de métodos** | `String s = "  oi  "; escrever(s.trim().maiusculo());` | `Erro sintático: token inesperado '.'` | **P1** — quebra `hello_pendente.guru` |
| **Literal `nulo`/`null`** | `String s = nulo;` | `GuruDevError: variavel 'nulo' nao definida` | **P0** — runtime imprime `nulo`, mas não há literal |
| **Escapes em string** | `String s = "a\nb"; escrever(tamanho(s));` | Imprime `4` (não decodifica `\n`, `\t`, `\"`) | **P0** — `t_STRING_LITERAL` faz apenas `t.value[1:-1]` |
| **Curto-circuito `&&`/`||`** | `Bool r = falso && (1 / 0 == 0);` | `ZeroDivisionError: division by zero` | **P0** — avalia ambos os lados antes do operador |
| **Erro léxico silencioso** | `Int x = 10 @; escrever(x);` | Imprime `[INITIAL] Caractere ilegal '@'`, pula `@` e **executa `10` com exit 0** | **P0** — código inválido passa sem erro |
| **Tipo em variável** | `Int x = "nao_sou_int"; escrever(tipo_de(x));` | Executa sem erro; imprime `String` | **P0** — `_x_DeclaracaoVariavel` ignora `n.tipo` |
| **Tipo em parâmetro/retorno** | `funcao f(Int a) -> Int { return "texto"; } escrever(f("oi"));` | Executa sem erro; imprime `texto` | **P0** — assinatura tipada é decorativa |
| **Aridade de função** | `funcao f(Int a, Int b) -> Int { return a; } escrever(f());` | Executa sem erro; imprime `nulo` | **P0** — faltantes viram `None`, extras são descartados |
| **Atribuição não declarada** | `nao_declarada = 42; escrever(nao_declarada);` | Executa sem erro; imprime `42` | **P0** — `Ambiente.set()` cria local sem checar pai |
| **`ACU` entre escopos** | `ACU.Int x = 1; funcao f() { x = 2; } f();` | Faz shadowing local (`dentro: 2`, `fora: 1`) | **P0** — `set()` não consulta `pai` nem `pai.frozen` |
| **Divisão por zero** | `Int x = 1 / 0;` | `ZeroDivisionError` (exceção Python crua) | **P0** — F5 (11 casos xfail) |
| **Recursão infinita** | `funcao inf(Int n) -> Int { return inf(n + 1); } inf(0);` | `RecursionError` (exceção Python crua) | **P0** — F9 (PR #27 aberto para parte 1) |
| **`Bool` em aritmética** | `escrever(verdadeiro + 1);` | Imprime `2` | **P0** — vaza `isinstance(True, int)` do Python |
| **Função como valor (`mapear`)** | `Array a = [1, 2]; escrever(a.mapear(dobro));` | `GuruDevError: variavel 'dobro' nao definida` | **P1** — `env.funcs` separado de `env.vars` |
| **Herança (`extends`)** | `classe B extends A {} B b = B(); b.oi();` | `GuruDevError: metodo 'oi' nao existe na classe 'B'` | **P1** — `extends`/`implements` ignorados no runtime |
| **`#sem: puro` (Bühler)** | `#sem: puro` + `funcao f() { escrever("efeito"); }` | Executa sem erro | **P0 (Trilha B)** — `AnotacaoSemantica` descartada em `_x()` |
| **Módulos / `importar`** | `importar "mod.guru";` | `Erro sintático` | **P1** — linguagem só suporta programa de arquivo único |
| **Subescrita Python + compensação** | `¿python? 1/0 ?/python?` + `[compensacao] $$erro]` | Não aciona compensação (duplo bloqueio: typo `subscritas` e `except` que engole erro em `last_subscrita_result`) | **P0** |

**Achados adicionais de arquitetura do núcleo:**
- **Conflitos LALR no parser PLY:** ao regenerar tabelas com `yacc.yacc(debug=True)`, o PLY emite:
  - `WARNING: 151 shift/reduce conflicts`
  - `WARNING: 42 reduce/reduce conflicts`
  - `WARNING: rejected rule (empty -> <empty>) in state 375` (causado por duas regras concorrentes para `if_statement`: `p_if_elif_statement` + `elif_chain` vs `p_if_statement` + `else_opt`).
- **Tipos multimodais apenas nominais:** `Formula`, `Temporal`, `Imagem`, `Audio`, `Video`, `Tabela`, `Grafo` existem como tokens no lexer/parser, mas não possuem representação, checagem ou métodos no interpretador.
- **`paralelo { ... }` e `em python { ... }`:** `_x_ExecucaoParalelo` é um laço `for` sequencial idêntico a `_x_ExecucaoSerie`; `_x_ExecucaoEm` apenas executa os statements GuruDev se `lang == "python"` e falha para outras linguagens.
- **Código morto:** `src/symbol_table.py` (111 statements, 0% de cobertura) não é importado por nenhum arquivo do repositório (`src/interpreter.py` define sua própria classe `Ambiente`).
- **Efeito colateral do PLY no disco:** `build_parser()` grava `src/parsetab.py` (86 KB) em tempo de import/execução; em ambientes empacotados/read-only ou diretórios de terceiros, o PLY precisa de estratégia controlada (`tabmodule` pré-gerado no pacote ou `write_tables=False`).
- **Diagnósticos de erro:** erros sintáticos vão para `stdout` via `print()` (sem linha/coluna estruturada nem `stderr`), e erros de runtime (`GuruDevError`) não incluem arquivo, número da linha nem *stack trace* GuruDev.

---

### 4.2. Biblioteca Padrão (`src/nativas.py`)

**Inventário atual:**
- **25 entradas globais** (`Builtins.registro()`): `escrever`, `imprimir`, `tipo_de`, `hash` (SHA-256 truncado em 16 hex), `tamanho`, `converter_int`, `converter_float`, `converter_string`, `converter_bool`, `ler_entrada`, `para_json`, `de_json`, `randint`, `raiz`, `absoluto`, `arredondar`, `seno`, `cosseno`, `tangente`, `logaritmo`, `potencia`, `pi`, `euler`, `maximo`, `minimo`.
- **17 métodos de `String`** (mais alias `length`) e **18 métodos de `Array`** (mais aliases `length`/`push`/`pop`, porém `mapear` e `filtrar` estão inoperantes para funções GuruDev).

**Lacunas verificadas:**
1. **42 falhas conhecidas de validação (família F7 do fuzzing):** funções e métodos chamam Python diretamente sem validar aridade, tipos ou domínios — levantando `TypeError` (27), `ValueError` (5), `RuntimeError` (4), `OverflowError` (3), `ZeroDivisionError` (2) e `JSONDecodeError` (1) em vez de `GuruDevError`.
2. **Ausência de I/O e utilitários básicos para programas reais:** não existem funções para leitura/escrita de arquivos, argumentos de linha de comando (`argv`), variáveis de ambiente, código de saída (`sair(code)`), data/hora, expressões regulares, manipulação de objetos/mapas, nem `teto`/`piso` (`ceil`/`floor`).
3. **`para_json` não serializa `Instancia`:** `_to_json_serializable` só trata `list` e `dict`, falhando com `TypeError` para instâncias de classes GuruDev.
4. **Inconsistência de semântica:** `escrever` e `imprimir` são idênticos (ambos imprimem com quebra de linha, contradizendo `docs/BIBLIOTECA_PADRAO.md`), e `arredondar` retorna `float` sempre.
5. **Cobertura baixa:** `src/nativas.py` tem apenas **66%** de cobertura (91 de 270 statements descobertos).

---

### 4.3. CLI e REPL (`src/cli.py`, `src/repl.py`)

**Estado encontrado no baseline `93569e0`:**
- `gurudev repl` **quebrado**: `ImportError: cannot import name 'GuruDevInterpreter' from 'src.interpreter'` (`src/repl.py:72`).
- `gurudev test` **quebrado**: chamava `run_interpreter_test.py` na raiz, que também importava `GuruDevInterpreter` (`ImportError`).
- `gurudev --version` e `gurudev help` exibiam `v0.1.0-alpha` (defasado em relação a `1.2.0a0` no `pyproject.toml`).
- **0% de cobertura** tanto em `src/cli.py` quanto em `src/repl.py`.

**Estado após correções seguras desta PR:**
- `gurudev repl`, `gurudev test` (agora invocando `pytest`), `--version` e `help` funcionando e cobertos por `tests/test_cli_repl.py` (`src/cli.py` subiu de 0% → **69%**; `src/repl.py` de 0% → **77%**).

**Lacunas remanescentes para terceiros (P1/P2):**
- Parser manual de `sys.argv` em vez de `argparse`/`click`: não suporta flags antes do arquivo (`gurudev run --debug foo.guru` falha), não há `-c "codigo"`, leitura de `stdin`, `gurudev check` (validação sem executar), `gurudev ast`, nem separação `stdout`/`stderr` para erros.
- `gurudev run` obriga extensão `.guru` e não repassa argumentos extras ao script GuruDev.
- REPL não usa `readline` (sem histórico/setas), não avalia/imprime expressões puras automaticamente (exige `escrever(...)`), e a heurística `_needs_more` conta delimitadores mesmo dentro de strings literais (ex.: `String s = "{";` trava esperando fechamento).

---

### 4.4. Empacotamento e Instalação (`pip` / PyPI)

Inspeção direta de `pyproject.toml`, `setup.py`, `requirements.txt` e `Makefile`:

1. **Anti-padrão crítico — pacote top-level chamado `src`:**
   `[tool.setuptools.packages.find]` usa `include = ["src*", "alexandria*"]` e `[project.scripts]` define `gurudev = "src.cli:main"`. Instalar via `pip` cria um módulo global `src` em `site-packages`, colidindo com outros projetos e impedindo `import gurudev`.
2. **Dados JSON fora do wheel:** `alexandria/data/` contém 4 arquivos `.json` essenciais (`programming_languages.json`, `quantum_languages.json`, `quantum_algorithms.json`, `classical_quantum_pairs.json`), mas `pyproject.toml` **não** define `[tool.setuptools.package-data]`, `include-package-data` nem existe `MANIFEST.in`. Em uma instalação via wheel (PyPI), esses arquivos não são empacotados, quebrando `LanguageAnalyzer` e `QuantumComparator`.
3. **Piso excessivo de build:** `requires = ["setuptools>=83.0.0", "wheel"]` falha em ambientes sem acesso à versão mais recente de `setuptools` e é desnecessariamente restritivo.
4. **Dependência não declarada:** `alexandria/cli.py` faz `import click`, mas `click` não aparece em `dependencies`, `optional-dependencies` nem `requirements.txt`; além disso, o comando `alexandria` não está em `[project.scripts]`.
5. **Dependências de desenvolvimento incompletas:** `[project.optional-dependencies] dev` lista apenas `pytest>=6.2.0` (sem `black`, `flake8`/`ruff`, `coverage`, `build`), divergindo do que o CI e `fuzz/requirements-fuzz.txt` usam.
6. **Publicação inexistente no PyPI:** não há workflow de publicação (OIDC / Trusted Publisher), validação `twine check` nem teste pós-instalação do wheel em ambiente limpo.
7. **`Makefile` desatualizado:** herança de `alexandria-lang` v0.1.0 (`PROJECT_NAME = alexandria-lang`, `docs && make html` inexistente, `--cov=alexandria`, comandos `alexandria list-languages` que não estão instalados).

---

### 4.5. Documentação de Uso

Verificação direta de `README.md`, `CONTRIBUTING.md`, `BILINGUAL_INDEX.md` e `docs/`:

1. **Ausência de guia de uso fiel ao runtime (`GETTING_STARTED.md` / referência da linguagem):** a pasta `docs/` concentra documentos teóricos/especificações aspiracionais (`WHITEPAPER.md`, `FORMALIZACAO_MATEMATICA.md`, `GURU_MATRIX5D.md`, `GVM_v.0.1.1.md`, `GURUBYTE_v0.1.1.md`, `GURU_COMPILER_SPECIFICATION.md`), mas não há tutorial prático testado de ponta a ponta para um terceiro aprender a programar no que executa hoje.
2. **Defeito de formatação grave em `docs/BIBLIOTECA_PADRAO.md` (linhas 64–122):** há comandos shell heredoc (`cat <<'EOF' > docs/GRAMMAR_EXTRAS_VOC_EBNF.ebnf`, `cat <<'EOF' > docs/SINTAXE.md`, `cat <<'EOF' > docs/EXEMPLOS_VALIDACAO.md`) vazados dentro do arquivo Markdown.
3. **Divergência entre docs e runtime:**
   - `docs/SINTAXE.md` apresenta como válidos `VOC.ler()`, `Math.abs(-10)`, `Texto.tamanho("abc")` (inexistentes) e como sintaxe da linguagem `func` e `var` (não existem; são `funcao` e tipo explícito).
   - `CONTRIBUTING.md` orienta `make setup` (alvo inexistente no `Makefile`) e cita estrutura `tests/unit/` e `tests/integration/` (inexistentes).
   - `BILINGUAL_INDEX.md` e `docs/README_EN.md` contêm link quebrado para `docs/README.md (Da Gramática EBNF da Guruev)`.
   - Discrepâncias numéricas no `README.md` (citadas aqui apenas para registro; não alteradas conforme regra #2): cita diretório `grammar/` (inexistente), `25 linguagens clássicas` em Alexandria (`alexandria/data/programming_languages.json` contém `23`), e `99 testes` em `test_alexandria_integration.py` (coleta real: `31`).
4. **Poluição na raiz do repositório:** arquivos de diagnóstico/rascunho versionados na raiz (`diag.py`, `full_diag.py`, `full_diag2.py`, `fix_exec_se.txt`, `run_interpreter_test.py`) e gitlink órfão `site-agencia-laos` (`160000 commit 2b3bd44...`) sem `.gitmodules`.

---

### 4.6. Testes e Cobertura

**Distribuição dos 726 testes do baseline (+15 adicionados nesta PR = 741):**

| Grupo | Arquivos | Quantidade | Observação |
|---|---|---:|---|
| Vertical Quântica + Alexandria | `test_piroot_vqe.py` (88), `test_quantum_interface.py` (59), `test_quantum_dispatch.py` (50), `test_quantum_comparator.py` (31), `test_alexandria_integration.py` (31), `test_analyzer.py` (10) | 269 | 37% do baseline; foco de pesquisa |
| Aplicações / Demos / Benchmark | `test_evidence_gate.py` (86), `assistente/test_assistente.py` (33), `benchmarks/v2/test_v2.py` (27), `assistente/test_base_conhecimento.py` (18) | 164 | 23% do baseline |
| Regressões de Fuzzing | `test_fuzz_regressoes.py` | 123 | 67 pass + **56 xfail** (F5, F6, F7, F9, F10) |
| Núcleo da Linguagem (baseline) | `test_correcoes_parser_controle.py` (29), `test_seguranca_fronteira_python.py` (28), `test_classes.py` (26), `test_funcao.py` (24), `test_fluxo.py` (17), `test_interpreter.py` (11), `test_examples.py` (10: 8 pass + **2 xfail**), `test_contratos_biblioteca.py` (9), `test_nativas.py` (7), `test_gurumatrix.py` (6), `test_lexer_cpp_block.py` (3) | 170 | Apenas 23% do baseline |
| CLI / REPL (adicionados nesta PR) | `test_cli_repl.py` | +15 | Eleva CLI (0%→69%) e REPL (0%→77%) |

**Cobertura real medida com `coverage run --source=src,alexandria,evidence_gate`:**

| Módulo | Stmts | Baseline (`93569e0`) | Pós-PR (`audit/ready-to-go-plan`) |
|---|---:|---:|---:|
| `src/__init__.py` | 6 → 12 | 67% | **83%** |
| `src/ast_nodes.py` | 184 | 100% | 100% |
| `src/cli.py` | 118 → 124 | **0%** | **69%** |
| `src/instancia.py` | 10 | 80% | 80% |
| `src/interpreter.py` | 542 | 86% | 86% |
| `src/lexer/gurudev_lexer.py` | 407 | **63%** | 63% |
| `src/nativas.py` | 270 | **66%** | 66% |
| `src/parser.py` | 425 | 81% | 81% |
| `src/quantum_result.py` | 91 | 98% | 98% |
| `src/repl.py` | 65 | **0%** | **77%** |
| `src/semantic_analyzer.py` | 67 | 90% | 90% |
| `src/symbol_table.py` | 111 | **0%** (código morto) | **0%** |
| `alexandria/cli.py` | 134 | **0%** | 0% |
| `alexandria/core/translator.py` | 214 | **21%** | 21% |
| `alexandria/core/bridge.py` | 142 | **35%** | 35% |
| `alexandria/core/type_mapper.py` | 145 | 57% | 57% |
| `alexandria/core/analyzer.py` | 195 | 91% | 91% |
| `alexandria/core/quantum_comparator.py` | 144 | 93% | 93% |
| `alexandria/core/quantum_interface.py` | 112 | 100% | 100% |
| `evidence_gate/*` | 355 | 84%–100% | 84%–100% |
| **Total geral (`src` + `alexandria` + `evidence_gate`)** | **3.772** | **68%** | **~72%** (`src/*` isolado: **75%**) |

*Nota sobre `alexandria/core/translator.py` (21% cobertura):* a execução de `examples/basic_usage.py` mostrou que a tradução Python→JS gera código sintaticamente inválido com chaves duplicadas (`function factorial(n) {\n{\n if n <= 1 {\n{\n`).

---

### 4.7. Integração Contínua (CI)

Consulta real ao GitHub Actions (`gh run list` e `gh run view 41207087063`):

- **Último run em `main` (`41207087063`, 2026-10-31):**
  - `test (3.10)`: `success`
  - `test (3.11)`: `success`
  - `test (3.12)`: `success`
  - `lint`: **`failure`**
  - `build`: **`skipped`** (bloqueado por `needs: [test, lint]`)
- **Reprodução local do job `lint`:**
  - `black --check src/ alexandria/` reprova **19 de 21 arquivos**.
  - `ruff check src/ alexandria/ tests/` aponta **432 ocorrências** (incluindo 36 imports não usados `F401`, 16 `except Exception` cegos, `exec-builtin`, etc.).
  - `mypy src/ alexandria/` aponta múltiplos erros de tipo (`src/symbol_table.py`, `src/quantum_result.py`, `src/nativas.py`, `alexandria/core/bridge.py`, `alexandria/cli.py`, etc.).
- **Lacunas no `.github/workflows/ci.yml`:**
  - Não testa `pip install dist/*.whl` + `gurudev run` em diretório limpo (por isso o erro de `alexandria/data/*.json` fora do wheel e `gurudev repl`/`test` quebrados nunca foram pegos).
  - Não mede nem exige piso mínimo de cobertura (`coverage`).
  - Só roda em `ubuntu-latest` (não testa Windows/macOS).
  - Não testa Python 3.13.
  - `.github/dependabot.yml` monitora apenas `pip` na raiz (não monitora `github-actions`).

---

### 4.8. Versionamento e Release

- **Zero tags git** (`git tag -l` vazio) e **zero GitHub Releases** (`gh release list` vazio).
- **Zero `CHANGELOG.md`**.
- **7 strings de versão divergentes** coexistindo no repositório no baseline:
  - `1.2.0a0` (`pyproject.toml`)
  - `v1.2.0-alpha` (`src/__init__.py`, `src/interpreter.py`)
  - `v1.1.0-alpha` (`src/lexer/gurudev_lexer.py`, `src/ast_nodes.py`, `run_interpreter_test.py`)
  - `v1.0.0-alpha` (`src/parser.py`, `src/semantic_analyzer.py`, `src/symbol_table.py`)
  - `0.3.0` (`src/quantum_result.py`, `alexandria/__init__.py`)
  - `v0.2.0` (`examples/run_example.py`)
  - `v0.1.0-alpha` / `0.1.0` (`src/cli.py`, `src/repl.py`, `Makefile`) *(CLI e REPL alinhados para `__version__` nesta PR)*.
- `pyproject.toml` declara `Development Status :: 2 - Pre-Alpha`, consistente com o estágio técnico real, mas incompatível com um número de versão `1.2.0a0` se interpretado sob SemVer (onde `1.x` sugere estabilidade de API).

---

### 4.9. Licença e Governança

1. **Licença BSL 1.1 (`LICENSE`):**
   - Não é uma licença aprovada pela OSI (o próprio arquivo declara *"is not an Open Source license"*); proíbe uso comercial, SaaS e integração em software comercial sem acordo escrito até a *Change Date* (`2029-05-07`, quando converte para `GPL-3.0`).
   - GitHub classifica `licenseInfo` como `Other` (não reconhecida automaticamente pelo parser de SPDX).
   - **Conflito interno nos arquivos-fonte:** `src/quantum_result.py:13`, `alexandria/__init__.py:6`, `experiments/__init__.py:8`, `experiments/piroot_vqe/*.py` e `experiments/piroot_vqe/README.md` declaram explicitamente **`Licenca: MIT`**, em contradição direta com `LICENSE` (BSL 1.1) e `pyproject.toml`. Para adoção por terceiros (mesmo acadêmicos ou startups avaliando a linguagem), essa ambiguidade é bloqueadora.
2. **Arquivos de governança ausentes:**
   - Existem: `LICENSE`, `README.md`, `CONTRIBUTING.md`.
   - **Faltam:** `SECURITY.md` (política de reporte de vulnerabilidades — essencial dado `exec()` em subescritas e fronteira Python), `CODE_OF_CONDUCT.md` (apenas mencionado no `CONTRIBUTING.md`), `CHANGELOG.md`, `.github/CODEOWNERS`, `.github/PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/`.
3. **PRs abertos no momento da auditoria:**
   - `#27` (`correcoes/f9-recursao` — Correção F9 parte 1: recursão sem fim vira `GuruDevError`)
   - `#29` (`dependabot/pip/coverage-7.16.2`)
   - `#31` (`dependabot/pip/pytest-9.2.0`)
   *(Os PRs de Dependabot também falham no CI por causa do job `lint` quebrado na `main`.)*

---

## 5. Próximos Passos

O plano priorizado (P0 / P1 / P2), com estimativa de esforço, dependências, critérios de aceite verificáveis e separação explícita entre **Núcleo da Linguagem** e **Tese Semântica / Validador**, está detalhado em [`ROADMAP_READY_TO_GO.md`](ROADMAP_READY_TO_GO.md).
