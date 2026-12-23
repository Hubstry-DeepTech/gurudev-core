> **Registro histórico (21/12/2026).** Retrato do repositório no commit `93569e0`, trazido do PR #32. Vários itens já foram concluídos; a situação atual está em [`BACKLOG.md`](../../BACKLOG.md).

# Roadmap Ready-to-Go — GuruDev Core

> **Objetivo:** Definir, em ordem executável, o que falta para a GuruDev sair do estágio atual (protótipo de laboratório / pré-alfa em checkout local) e se tornar uma linguagem de programação pronta para uso por terceiros (*ready to go*), com **critérios de aceite verificáveis** por qualquer revisor externo.
>
> **Base empírica:** Todos os itens abaixo derivam diretamente das evidências registradas em [`AUDIT_READY_TO_GO.md`](AUDIT_READY_TO_GO.md) (commit base `93569e0` em `main`).

---

## Princípio Arquitetural: Separação em Duas Trilhas

Um dos principais riscos atuais do repositório é misturar, no mesmo pacote e no mesmo ciclo de maturidade, o **núcleo executável da linguagem** com a **tese semântica / validador** e com módulos de pesquisa (`alexandria/`, `experiments/piroot_vqe/`, `assistente/`, `evidence_gate/`).

Este roadmap separa o trabalho em duas trilhas com critérios de prontidão independentes:

1. **Trilha A — Núcleo da Linguagem (Ready-to-Go para Terceiros):** tudo o que é necessário para que um desenvolvedor externo instale `gurudev`, escreva programas não triviais com previsibilidade, receba erros claros da linguagem (não tracebacks Python), organize código em módulos, consulte documentação fiel ao runtime e confie em releases versionadas com CI verde.
2. **Trilha B — Tese Semântica, Validador e Ecossistema de Pesquisa:** evolução do que diferencia a GuruDev como linguagem ontológica e verificadora de IA (entidades, relações, regras puras verificáveis, validador determinístico com `válido`/`violação`/`indeterminado`, evolução do `evidence_gate` MVP e desacoplamento limpo da vertical quântica/Alexandria).

> **Regra de precedência:** A Trilha B depende de um subconjunto sólido da Trilha A (especialmente sistema de tipos, checagem de aridade, erros `GuruDevError`, contratos de pureza e empacotamento limpo). Não se deve declarar prontidão para terceiros da Trilha B antes de concluir **P0** da Trilha A.

---

## Legenda de Prioridade e Esforço

| Prioridade | Significado |
|---|---|
| **P0 (Bloqueador)** | Sem isso, terceiros não conseguem instalar, confiar ou usar a linguagem de forma segura e previsível. |
| **P1 (Essencial para v1.0)** | Sem isso, a linguagem funciona apenas para scripts didáticos pequenos, não para projetos reais de terceiros. |
| **P2 (Escala e Ecossistema)** | Eleva ergonomia, DX, desempenho e adoção ampla após o núcleo estar sólido. |

| Esforço | Referência (1 pessoa experiente em Python/compiladores) |
|---|---|
| **XS** | ≤ 0,5 dia |
| **S** | 1–2 dias |
| **M** | 3–5 dias |
| **L** | 1–2 semanas |
| **XL** | 3–4+ semanas |

---

## Visão Geral da Ordem de Execução (Caminho Crítico)

```mermaid
flowchart LR
    A1["A-P0-1: CI verde (lint + build)"] --> A2["A-P0-2: Empacotamento gurudev (sair de src/)"]
    A2 --> A3["A-P0-3: Erros da linguagem (F5/F6/F7/F9/F10)"]
    A3 --> A4["A-P0-4: Estruturas basicas (indexacao, {}, nulo, escapes, curto-circuito)"]
    A4 --> A5["A-P0-5: Contrato de tipos, escopo e aridade"]
    A5 --> A6["A-P0-6: Decisao explicita sobre subescritas & licenca"]
    A6 --> M1(["Marco M1: Nucleo Instalavel e Confiavel"])
    M1 --> B1["B-P0-1: Regras e #sem: puro verificaveis"]
    M1 --> A10["A-P1-1..A-P1-7: Modulos, stdlib, encadeamento, docs, release"]
    B1 --> B2["B-P0-2: Entidade + Relacao + Validador deterministico"]
    B2 --> B3["B-P1-1: Evolucao Evidence Gate -> motor semantico"]
```

---

# Trilha A — Núcleo da Linguagem (Ready-to-Go para Terceiros)

## P0 — Bloqueadores (obrigatórios antes de qualquer liberação externa)

| ID | Item | Esforço | Dependências | Critério de Aceite Verificável |
|---|---|---|---|---|
| **A-P0-1** | **Restaurar CI verde (`lint` + `build`) e travar qualidade no PR** — Corrigir formatação `black` (19 arquivos hoje falhando) e violações `flake8` (ou migrar lint para `ruff` com config versionada em `pyproject.toml`), garantindo que os 3 jobs (`test`, `lint`, `build`) rodem e passem na `main` e em PRs. Adicionar passo de smoke test pós-instalação do wheel no job `build`. | S | Nenhuma | `black --check src/ alexandria/` (ou `ruff format --check`) e `flake8` retornam código `0`; job `build` no GitHub Actions executa sem `skipped` e produz `.whl` + `.tar.gz` válidos; `pip install dist/*.whl` em venv limpo executa `gurudev --version` e `gurudev run` com sucesso. |
| **A-P0-2** | **Corrigir empacotamento Python e eliminação do pacote top-level `src`** — Migrar o código de `src/` para `gurudev/` (ou layout `src/gurudev/` com `package-dir`), atualizar `project.scripts` (`gurudev = "gurudev.cli:main"`), configurar `[tool.setuptools.package-data]` para `alexandria/data/*.json`, revisar `requires = ["setuptools>=68"]` (hoje exige `>=83.0.0`), declarar `click` como extra opcional `[alexandria]` e isolar `parsetab.py` em diretório de cache/pacote (evitando escrita no CWD). | M | A-P0-1 | Em diretório temporário fora do repo (inclusive diretório *read-only*), após `pip install dist/gurudev_core-*.whl`: (1) `python -c "import gurudev"` funciona; (2) `python -c "import src"` **não** existe no `site-packages`; (3) `LanguageAnalyzer()` carrega os JSONs sem `FileNotFoundError`; (4) `gurudev run` não cria `parsetab.py` nem `parser.out` no CWD. |
| **A-P0-3** | **Fechar falhas P2/P3 de runtime descobertas no fuzzing (F5, F6, F7, F9, F10)** — Validar tipos e divisão/módulo por zero em `_x_OperacaoBinaria` (F5) e `_x_OperacaoUnaria` (F6); adicionar camada única de validação de aridade/tipos/faixa em `src/nativas.py` levantando `GuruDevError` (F7); concluir PR #27 (limite de recursão) + validar aridade em `_x_ChamadaFuncao`/`_chamar_metodo` (F9); definir limite ou proibição de `String * Int` (F10). | M | A-P0-1 | Todos os 56 casos atualmente `XFAIL` em `tests/test_fuzz_regressoes.py` passam a **PASS** com `GuruDevError` (0 `XFAIL` de fuzz em `pytest tests/test_fuzz_regressoes.py`); bloco `xfail` de `fuzz/analise-falhas.md` fica vazio; nenhuma exceção Python crua (`TypeError`, `ZeroDivisionError`, `ValueError`, `OverflowError`, `RecursionError`, `MemoryError`) escapa nesses casos. |
| **A-P0-4** | **Corrigir fundamentos de lexer/parser/runtime que violam expectativas básicas de qualquer linguagem** — (1) Erros léxicos (`t_error`) devem falhar o parse (acumular erros e retornar erro/exceção, nunca descartar caractere ilegal e executar o programa com exit 0); (2) Decodificar sequências de escape em `STRING_LITERAL` (`\n`, `\t`, `\"`, `\\`); (3) Avaliar `&&` e `||` com curto-circuito real; (4) Adicionar literal `nulo`/`null`; (5) Adicionar indexação e mutação de arrays (`a[i]`, `a[i] = v`); (6) Adicionar literal de objeto/mapa (`{}` e `{"chave": valor}`), desbloqueando `examples/demo_interpreter_pendente.guru`; (7) Remover `bool` de operações aritméticas (`verdadeiro + 1` deve gerar `GuruDevError`). | L | A-P0-3 | Testes unitários novos provam todos os 7 comportamentos: `Int x = 10 @;` retorna código != 0; `tamanho("a\nb") == 3`; `falso && (1/0 == 0)` avalia `falso` sem erro; `Array a = [10,20]; a[0]` retorna `10`; `examples/demo_interpreter_pendente.guru` executa com exit 0 e sai da lista `PENDENTES` de `tests/test_examples.py`. |
| **A-P0-5** | **Unificar semântica de escopo, atribuição e contrato de tipos no núcleo** — (1) Corrigir `Ambiente.set()` para buscar variável na cadeia de escopos (`pai`) e respeitar `frozen` (`ACU`) em escopos externos; rejeitar atribuição a variável não declarada com `GuruDevError`; (2) Escopo próprio para blocos (`se`/`enquanto`/`para`/`para-cada`); (3) Aplicar `_verificar_tipo` de forma consistente em declarações de variável, passagem de parâmetros e retorno de função (não só em atributos de classe), com suporte a tipos de usuário (outra classe). | M | A-P0-3 | Testes cobrem: `Int x = "abc";` levanta `GuruDevError`; `funcao f(Int a) -> Int { return "x"; }` levanta `GuruDevError`; `nao_declarada = 1;` levanta `GuruDevError`; mutação de `ACU` dentro de função levanta `GuruDevError`; atributo cujo tipo é outra classe rejeita instância de classe distinta. |
| **A-P0-6** | **Resolver ambiguidade crítica de `[subescritas]` e segurança** — Corrigir o bug `bloco.subscritas` vs `bloco.subescritas` (`src/interpreter.py:209`), MAS mediante decisão explícita de segurança: execução de `¿python?` deve ser **opt-in explícito** (ex.: flag `--allow-python-subescrita` na CLI / `allow_foreign_exec=False` por padrão no `Interpreter`), falhas dentro de subescrita devem propagar para `$$compensacao$$` quando presente (em vez de serem engolidas silenciosamente), e subescritas em linguagens não implementadas (`rust`, `javascript`, etc.) devem sinalizar aviso/erro claro em vez de no-op silencioso. | S | A-P0-3 | Por padrão (`allow_foreign_exec=False`), bloco com `¿python?` não executa `exec()` e informa claramente; com `allow_foreign_exec=True`, `examples/quantum_demo.guru` executa a subescrita Python e falha em `¿python?` dispara `$$compensacao$$`; suíte `test_fuzz_regressoes.py` continua 100% verde sem executar código aleatório do fuzzer. |
| **A-P0-7** | **Saneamento de licença e conflito jurídico nos cabeçalhos** — Alinhar cabeçalhos de arquivos que hoje declaram `Licenca: MIT` (`src/quantum_result.py`, `alexandria/__init__.py`, `experiments/**`) com a licença oficial do repositório (`LICENSE` — BSL 1.1) ou documentar formalmente um esquema dual/por-diretório em arquivo de governança, após aprovação do licenciador. *(Ação de código/docs sob autorização do fundador — não altera `LICENSE` sem revisão jurídica.)* | XS | Decisão do licenciador | `rg -i "Licenca: MIT" src/ alexandria/ experiments/` retorna `0` ocorrências conflitantes (ou aponta para política multi-licença explícita e consistente com `pyproject.toml`). |

### Critério de Saída — Marco M1 ("Núcleo Instalável e Confiável")
- Todos os itens **A-P0-1** a **A-P0-7** concluídos.
- CI 100% verde em Python 3.10, 3.11 e 3.12 (testes + lint + build + smoke test do wheel).
- `0` falhas e `0` `xfail` em `tests/test_fuzz_regressoes.py`.
- CLI (`run`, `repl`, `test`, `--version`) e pacote `gurudev` funcionando em venv limpo sem checkout do repositório.

---

## P1 — Essencial para Uso Real por Terceiros (v1.0)

| ID | Item | Esforço | Dependências | Critério de Aceite Verificável |
|---|---|---|---|---|
| **A-P1-1** | **Refatorar gramática PLY para eliminar conflitos LALR + encadeamento de métodos/acessos** — Unificar a regra duplicada `p_if_elif_statement`/`p_if_statement` (que gera regra rejeitada no estado 375), eliminar os 151 conflitos *shift/reduce* e 42 *reduce/reduce*, e suportar expressões pós-fixadas gerais (`a.b().c()`, `a.b.c`, `f()(x)`, `a[0].metodo()`), desbloqueando `examples/hello_pendente.guru`. | L | A-P0-4 | Geração de tabelas PLY reporta **0 conflitos reduce/reduce** e conflitos shift/reduce documentados/zerados; `examples/hello_pendente.guru` executa com exit 0 e sai de `PENDENTES` (`0` exemplos pendentes em `tests/test_examples.py`). |
| **A-P1-2** | **Funções de primeira classe, closures e `mapear()`/`filtrar()` funcionais** — Unificar resolução de funções e variáveis (ou suportar objeto `FuncaoGuruDev` chamável em `env.vars`) para que funções GuruDev possam ser passadas como argumento a funções de ordem superior e a `Array.mapear`/`Array.filtrar`. | M | A-P0-5 | Programa `[1, 2, 3].mapear(dobro)` e `[1, 2, 3, 4].filtrar(eh_par)` com funções declaradas em GuruDev executam e retornam `[2, 4, 6]` e `[2, 4]`; testes cobrem closures sobre escopo léxico. |
| **A-P1-3** | **Sistema de módulos / importação multi-arquivo** — Definir sintaxe e semântica de `importar "caminho.guru"` (ou `importar modulo`), com resolução relativa, cache de módulos carregados, prevenção de ciclos infinitos e isolamento de namespace. | M | A-P0-5 | Programa em 2+ arquivos `.guru` importa funções e classes de outro arquivo; importação cíclica levanta `GuruDevError` determinístico; testes cobrem importação relativa, símbolos não encontrados e erro de ciclo. |
| **A-P1-4** | **Herança (`extends`), interfaces (`implements`) e tratamento estruturado de erros** — Implementar lookup de métodos/atributos na superclasse e verificação de contrato de `implements` em `DefinicaoClasse`; adicionar mecanismo de tratamento de erro com acesso à mensagem/tipo no corpo de compensação (ou `tente`/`capture`) e diagnósticos com **arquivo, linha e coluna** em erros léxicos, sintáticos e de runtime. | M | A-P0-5 | Testes verificam: subclasse herda atributos/métodos e pode sobrescrever método do pai; classe que declara `implements I` sem método exigido levanta `GuruDevError`; erro de sintaxe/runtime exibe linha e coluna exatas. |
| **A-P1-5** | **Biblioteca padrão mínima para programas reais** — Expandir `src/nativas.py` (em módulos organizados) com: (1) I/O de arquivos (`ler_arquivo`, `escrever_arquivo`, `arquivo_existe`), (2) argumentos de CLI e ambiente (`args()`, `env(nome)`), (3) `teto`/`piso` (`ceil`/`floor`) e constantes/funções faltantes citadas em `docs/BIBLIOTECA_PADRAO.md`, (4) operações de dicionário/objeto (`chaves`, `valores`, `tem_chave`, `remover_chave`), (5) `para_json` suportando `Instancia`, (6) código de saída explícito (`sair(codigo)`). | M | A-P0-4, A-P0-3 | 100% das funções da stdlib têm contrato testado (caso válido + erro de tipo/aridade -> `GuruDevError`); cobertura de `src/nativas.py` ≥ 90%. |
| **A-P1-6** | **Documentação de uso confiável e limpeza do repositório** — (1) Criar `docs/GETTING_STARTED.md` e `docs/REFERENCIA_LINGUAGEM.md` 100% gerados/verificados contra o runtime real (com testes doctest/CI dos trechos de código); (2) Corrigir `docs/BIBLIOTECA_PADRAO.md` (remover heredocs vazados nas linhas 64–122) e `docs/SINTAXE.md` (alinhar com o runtime atual); (3) Corrigir links quebrados em `BILINGUAL_INDEX.md` e `docs/README_EN.md`; (4) Limpar artefatos temporários/legados da raiz (`diag.py`, `full_diag.py`, `full_diag2.py`, `fix_exec_se.txt`, `run_interpreter_test.py`, gitlink órfão `site-agencia-laos`, `src/symbol_table.py` morto) e atualizar `Makefile` e `CONTRIBUTING.md`. | M | A-P0-2, A-P1-5 | Script automatizado no CI extrai e executa exemplos da documentação de uso; link checker reporta 0 links internos quebrados; `git ls-tree HEAD` não contém gitlink órfão nem scripts de diagnóstico soltos na raiz. |
| **A-P1-7** | **Governança, versionamento SemVer e pipeline de release (PyPI)** — (1) Adotar fonte única de versão (`pyproject.toml` / `importlib.metadata`), eliminando as 7 versões divergentes no código; (2) Criar `CHANGELOG.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `.github/ISSUE_TEMPLATE/`, `.github/PULL_REQUEST_TEMPLATE.md`, `.github/CODEOWNERS`; (3) Publicar primeira tag SemVer (`v0.9.0-beta.1` → `v1.0.0`) com GitHub Release automático e publicação via Trusted Publisher (OIDC) no TestPyPI e PyPI; (4) Adicionar `coverage` com piso mínimo (ex.: ≥ 85% em `gurudev/`) e Dependabot para `github-actions`. | S | A-P0-2, A-P1-6 | Tag `vX.Y.Z` dispara workflow de release que testa, gera sdist/wheel, verifica `twine check`, publica em TestPyPI e valida `pip install -i https://test.pypi.org/simple/ gurudev-core` + `gurudev run` em runner limpo; cobertura no CI falha se cair abaixo do piso definido. |

### Critério de Saída — Marco M2 ("GuruDev v1.0 Ready-to-Go")
- Todos os itens **A-P0-*** e **A-P1-*** concluídos.
- Qualquer terceiro consegue executar `pip install gurudev-core`, ler o `GETTING_STARTED.md`, escrever um projeto multi-arquivo com tipos, classes, coleções, I/O e testes, e obter erros claros e determinísticos.
- `0` exemplos pendentes, `0` xfails de fuzzing, cobertura do núcleo ≥ 85%, primeira release publicada com `CHANGELOG.md`.

---

## P2 — Escala, Ferramentas de Desenvolvedor (DX) e Performance

| ID | Item | Esforço | Dependências | Critério de Aceite Verificável |
|---|---|---|---|---|
| **A-P2-1** | **CLI profissional (`argparse`/`click`) e REPL ergonômico** — Adicionar subcomandos `gurudev check <arquivo>` (validação sintática/estática sem executar), `gurudev ast <arquivo>`, `gurudev fmt`, suporte a `-c "codigo"` e stdin (`-`), histórico/edição (`readline`/prompt), autocompletar e saída de erros no `stderr`. | S | A-P0-2 | `gurudev check arquivo.guru` valida sem executar efeitos colaterais; erros vão para `stderr` com exit code padronizado (1 runtime, 2 sintaxe/CLI); testes cobrem todos os subcomandos. |
| **A-P2-2** | **Extensão VS Code / TextMate grammar + LSP básico** — Syntax highlighting para `.guru` (blocos ontológicos, casos gramaticais, palavras-chave) e servidor LSP mínimo (diagnósticos de parse e go-to-definition). | L | A-P1-1, A-P1-3 | Pacote `.vsix` instalável no VS Code com testes de gramática e diagnósticos em tempo real ao editar `.guru`. |
| **A-P2-3** | **Performance e preparação para bytecode / GVM** — Cache de parser pré-compilado no pacote (evitando custo de rebuild do PLY), benchmark de throughput do interpretador tree-walker e avaliação objetiva de necessidade de VM de bytecode (conforme `docs/GVM_v.0.1.1.md`) baseada em perfilamento real. | XL | A-P1-1 | Suite de benchmarks reproduzível (`benchmarks/runtime/`) publicada com métricas de tempo de startup (< 50 ms para `hello.guru`) e execução. |
| **A-P2-4** | **Isolamento real para execução de código não confiável** — Documentar claramente os limites do interpretador em processo e fornecer runner isolado (container/seccomp ou WASM/Pyodide) para uso em demos públicas e playgrounds web. | L | A-P0-6 | Playground/runner executa código arbitrário com limites de CPU/memória/filesystem/rede impostos pelo SO e testes de tentativa de escape bloqueados. |
| **A-P2-5** | **Execução paralela real (`paralelo { ... }`)** — Definir semântica de concorrência (isolamento de estado / tarefas puras) para que `paralelo { ... }` deixe de ser um alias sequencial de `serie { ... }`. | L | A-P0-5, B-P0-1 | Bloco `paralelo` executa tarefas independentes concorrentemente (comprovado por teste de wall-clock e ausência de *race condition* em dados compartilhados). |

---

# Trilha B — Tese Semântica, Validador e Ecossistema de Pesquisa

> **Separação explícita:** Esta trilha cobre a proposta de valor diferenciadora da GuruDev (verificação determinística de regras sobre entidades/signos para sistemas de IA, além das frentes Alexandria e Vertical Quântica). O núcleo da linguagem (Trilha A) **não** deve ficar bloqueado pelas incertezas de pesquisa da Trilha B, e o README já reconhece a maturidade distinta por camada (núcleo vs tese semântica vs arquitetura semiótica).

## P0 — Base Verificável da Tese Semântica

| ID | Item | Esforço | Dependências | Critério de Aceite Verificável |
|---|---|---|---|---|
| **B-P0-1** | **Tornar `#sem: puro` e anotações de função executáveis e verificáveis** — Associar `AnotacaoSemantica` (`#sem: puro`, `#sem: efeito`, `#sem: expressao`) à `DefinicaoFuncao` na AST (hoje é descartada como nó solto ignorado pelo interpretador) e implementar verificador estático/runtime que rejeita funções `#sem: puro` com efeitos colaterais (`escrever`, I/O, mutação de escopo externo, subescritas, `randint`). | M | A-P0-5 | Programa com `#sem: puro` chamando `escrever(...)` ou mutando variável externa falha com `GuruDevError` antes ou durante a execução; função verdadeiramente pura passa; testes dedicados cobrem todos os casos. |
| **B-P0-2** | **Construtos de 1ª classe para `entidade`, `relacao`, `regra` e Validador Determinístico** — Implementar na gramática e no runtime a declaração de regras sobre entidades/instâncias com verificação de pureza, aridade e tipos, e um validador determinístico que produza tri-estado explícito (`VALIDO`, `VIOLACAO`, `INDETERMINADO`) + trilha estruturada de evidência (regra, instância, campos lidos, resultado). | L | A-P0-5, B-P0-1 | Programa `.guru` declara entidade + regra, executa o validador sobre instâncias completas (produz `VALIDO`/`VIOLACAO`) e incompletas (produz `INDETERMINADO`), emitindo JSON determinístico de evidência validado por schema e testes automatizados. |

## P1 — Produto Verificador e Desacoplamento de Pesquisa

| ID | Item | Esforço | Dependências | Critério de Aceite Verificável |
|---|---|---|---|---|
| **B-P1-1** | **Evoluir `evidence_gate` MVP para consumir regras declarativas da GuruDev** — Permitir que políticas do `evidence_gate` usem o motor de regras/validador da linguagem (B-P0-2) em vez de apenas `if`/`elif` sobre 8 flags pré-calculadas em Python, mantendo garantia *fail-closed* e 0 execução de texto gerado por LLM. | M | B-P0-2 | `pytest tests/test_evidence_gate.py` verde; novo domínio regulatório (fonte normativa identificável) modelado em `.guru` com evidência rastreável e benchmark pré-registrado reproduzível. |
| **B-P1-2** | **Desacoplar módulos de pesquisa e demos do pacote core** — Separar claramente o pacote principal (`gurudev-core`: linguagem + runtime + CLI/REPL) dos pacotes/extras opcionais ou repositórios satélites: `alexandria` (comparação de linguagens + vertical quântica), `experiments/piroot_vqe`, `assistente/` e `evidence_gate/`. Corrigir `alexandria/core/translator.py` (hoje gera sintaxe JS inválida e tem 21% de cobertura) e atualizar contagem real (23 vs 25 linguagens). | M | A-P0-2 | `pip install gurudev-core` instala apenas a linguagem com dependência mínima (`ply`); `pip install "gurudev-core[alexandria]"` instala `alexandria` + `click` e passa 100% dos testes de Alexandria (incluindo `alexandria/cli.py` hoje em 0%). |
| **B-P1-3** | **Especificar e testar semântica real dos Casos Gramaticais (`NOM`, `VOC`, `ACU`, `DAT`, `GEN`, `INS`, `LOC`, `ABL`)** — Hoje apenas `ACU` (parcial), `ABL` (deepcopy), `DAT` (`recipients`), `VOC` (`call_log`) e `INS` (escopo isolado) têm efeito no interpretador, enquanto `NOM`, `GEN`, `LOC` não têm semântica operacional e `PropAtribuicao` apenas registra o caso. Documentar o contrato exato de cada caso e cobrir 100% em testes. | M | A-P0-5 | Tabela de contrato formal publicada em `docs/` e 100% dos 8 casos têm testes unitários determinísticos validando o comportamento especificado (sem casos silenciosamente ignorados). |

## P2 — Evolução Semiótica e Pesquisa Avançada

| ID | Item | Esforço | Dependências | Critério de Aceite Verificável |
|---|---|---|---|---|
| **B-P2-1** | **Evoluir GuruMatrix R⁵/R⁶ de hash categórico para operadores semânticos verificáveis** — Substituir `_categorical_hash` (`(h * 31 + ord(ch)) % 997 / 997.0`) por representação matematicamente fundamentada e testável conforme os papers da fundamentação, mantendo transparência sobre o que é conjectural vs demonstrado. | XL | B-P0-2 | Especificação formal + testes de invariantes algébricos substituindo o hash polinomial arbitrário. |
| **B-P2-2** | **Tipos multimodais reais (`Formula`, `Tabela`, `Grafo`, `Temporal`, `Imagem`, `Audio`, `Video`)** — Hoje esses 7 tipos são apenas tokens léxicos/sintáticos sem implementação no runtime. Priorizar os 2 primeiros úteis à tese (`Tabela`, `Temporal` ou `Grafo`) com API nativa real e remover/marcar explicitamente os demais como reservados. | L | A-P0-5, A-P1-5 | Cada tipo multimodal aceito pela gramática ou possui implementação e testes de runtime, ou gera erro explícito `"tipo '<T>' reservado, ainda nao implementado"` em vez de aceitar qualquer valor sem verificação. |

---

## Resumo de Marcos para Decisão de Go / No-Go

| Marco | Escopo | Pergunta que Responde |
|---|---|---|
| **M0 — Higiene de Engenharia** | `A-P0-1`, `A-P0-2`, `A-P0-7` | O projeto compila, passa CI completo (test + lint + build), instala limpo via `pip` sem poluir `src/` e tem situação de licença inequívoca? |
| **M1 — Núcleo Confiável (Beta)** | `A-P0-3`, `A-P0-4`, `A-P0-5`, `A-P0-6` | Um usuário consegue escrever código não trivial sem cair em tracebacks Python, com tipos/escopo coerentes, indexação, mapas, curto-circuito e segurança de subescritas definida? |
| **M2 — Ready-to-Go (v1.0)** | `A-P1-1` a `A-P1-7` | Um desenvolvedor externo consegue instalar do PyPI, ler o guia oficial, estruturar projetos multi-arquivo com herança/stdlib/closures e confiar em SemVer + governança? |
| **M3 — Diferencial Semântico** | `B-P0-1`, `B-P0-2`, `B-P1-1` a `B-P1-3` | A GuruDev entrega de forma verificável a tese de regras puras, entidades e validador determinístico sobre domínios reais? |
