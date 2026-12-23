> **Registro histórico (21/12/2026).** Retrato do repositório no commit `93569e0`, trazido do PR #32. Vários itens já foram concluídos; a situação atual está em [`BACKLOG.md`](../../BACKLOG.md).

# Plano de Trabalho Detalhado — GuruDev Ready-to-Go (v1.0 para Terceiros)

- **Repositório:** `Hubstry-DeepTech/gurudev-core`
- **Base empírica:** [`AUDIT_READY_TO_GO.md`](AUDIT_READY_TO_GO.md) e [`ROADMAP_READY_TO_GO.md`](ROADMAP_READY_TO_GO.md) (PR #32, branch `audit/ready-to-go-plan`, commit base `93569e0` em `main`).
- **Objetivo:** Fornecer um plano operacional completo, passo a passo, cobrindo **todos os problemas encontrados na auditoria**, organizado por camada, com ordem de execução, paralelização entre agentes, caminho crítico, estimativas de esforço e critérios de aceite objetivos para levar o núcleo da linguagem GuruDev ao estado *ready to go* para terceiros.
- **Escopo deste documento:** Apenas planejamento executável. Nenhuma correção listada aqui foi implementada neste commit; `LICENSE`, `README.md` e documentos de tese/fundamentação permanecem intocados.

---

## Sumário Executivo

| Métrica | Valor |
|---|---|
| **Total de itens no plano** | **30 itens** distribuídos em **10 camadas** |
| **Fases de execução** | **6 fases (Fase 0 → Fase 5)** com 6 marcos verificáveis (**G0–G5**) |
| **Esforço total sequencial (1 engenheiro)** | **37,5 a 51,5 dias-eng** (~7,5 a 10,5 semanas) |
| **Calendário estimado com paralelização (2–3 agentes)** | **18 a 26 dias úteis** (~3,5 a 5 semanas) |
| **Apenas bloqueadores P0 (Gates G0–G2: núcleo instalável e confiável)** | **16 a 22 dias-eng** (~8 a 11 dias úteis com 2–3 agentes) |
| **Fora de escopo *ready-to-go* da linguagem** | Tese semântica/validador (`entidade`, `relacao`, `regra`, `#sem: puro`), evolução do `evidence_gate`, GuruMatrix algébrica, vertical quântica (`PiRoot-VQE`), tradutor completo Alexandria, GVM/bytecode, LSP/VS Code (ver Seção 4) |

---

# 1. Itens de Trabalho por Camada

Cada item usa o formato padronizado: **Problema (evidência)**, **Correção passo a passo**, **Arquivos afetados**, **Esforço**, **Dependências / Fase**, **Risco** e **Critério de aceite verificável**.

---

## Camada 1 — Empacotamento (`EMP`)

### `EMP-01` — Migrar pacote top-level `src/` para `gurudev/` (eliminação de colisão global)
- **Problema (evidência):** `pyproject.toml:42,46` declara `gurudev = "src.cli:main"` e `include = ["src*", "alexandria*"]`. Instalar via `pip` cria um pacote global chamado `src` em `site-packages`, colidindo com outros projetos Python e impedindo `import gurudev`. 28 arquivos no repositório importam `src.*` diretamente.
- **Correção passo a passo:**
  1. Adotar layout padrão PEP 517 `src/gurudev/` (com `package-dir = {"" = "src"}` ou mover `src/` para `gurudev/` na raiz — recomenda-se `gurudev/` na raiz para manter `alexandria/` simétrico e evitar confusão com o antigo `src/`).
  2. Mover todos os módulos de `src/` (exceto `src/symbol_table.py`, tratado em `EMP-04`) para `gurudev/`, preservando `gurudev/lexer/`.
  3. Atualizar todos os 28 arquivos consumidores (`pyproject.toml`, `gurudev/cli.py`, `gurudev/repl.py`, `tests/test_*.py`, `assistente/executor.py`, `assistente/test_base_conhecimento.py`, `benchmarks/v2/test_v2.py`, `evidence_gate/politica.py`, `examples/run_example.py`, `fuzz/*.py`) de `from src.`/`import src.`/`-m src.cli` para `gurudev`.
  4. Atualizar `[project.scripts]` para `gurudev = "gurudev.cli:main"` e `[tool.setuptools.packages.find]` para `include = ["gurudev*", "alexandria*"]`.
  5. Atualizar `.github/workflows/ci.yml` (`black`/`flake8` de `src/` para `gurudev/`) e `.gitignore` (`gurudev/parsetab.py`).
  6. Opcionalmente, manter shim temporário de deprecação ou anunciar quebra interna pré-1.0 em `CHANGELOG.md` (preferível: sem shim `src` no wheel para nunca poluir `site-packages`).
- **Arquivos afetados:** `pyproject.toml`, `.github/workflows/ci.yml`, `.gitignore`, todos os arquivos em `src/` → `gurudev/`, `tests/test_*.py` (14 arquivos), `assistente/executor.py`, `assistente/test_base_conhecimento.py`, `benchmarks/v2/test_v2.py`, `evidence_gate/politica.py`, `examples/run_example.py`, `fuzz/{baseline,cobertura,executor,gramatica,sementes}.py`.
- **Esforço estimado:** **1,5–2 dias-eng (S/M)**
- **Dependências e ordem:** Depende de `CI-01` (para evitar merge conflict com formatação em massa). **Fase 1 (Caminho Crítico).**
- **Risco:** **Médio** — toca 28 arquivos e paths de importação em `fuzz/` e `evidence_gate/`. *Mitigação:* fazer em PR dedicado e isolado, sem misturar lógica, rodando toda a suíte + build de wheel.
- **Critério de aceite verificável:**
  ```bash
  python -m build
  python -m venv /tmp/v_emp01 && /tmp/v_emp01/bin/pip install dist/gurudev_core-*.whl
  cd /tmp && /tmp/v_emp01/bin/python -c "import gurudev; print(gurudev.__version__)"
  cd /tmp && ! /tmp/v_emp01/bin/python -c "import src"
  cd /tmp && /tmp/v_emp01/bin/gurudev --version
  pytest tests/ assistente/ benchmarks/ -q
  ```

### `EMP-02` — Corrigir metadados de build, `package-data` e dependências opcionais
- **Problema (evidência):** (1) `pyproject.toml:2` exige `setuptools>=83.0.0`, piso desnecessariamente restritivo; (2) não há `package-data` nem `MANIFEST.in` para os 4 JSONs de `alexandria/data/` (`programming_languages.json`, `quantum_languages.json`, `quantum_algorithms.json`, `classical_quantum_pairs.json`), que ficam fora do wheel; (3) `alexandria/cli.py:8` importa `click`, não declarado em `pyproject.toml` nem `requirements.txt`; (4) extra `dev` lista apenas `pytest>=6.2.0` (faltam `black`, `flake8`/`ruff`, `coverage`, `build`, `twine`).
- **Correção passo a passo:**
  1. Ajustar `[build-system] requires = ["setuptools>=68.0", "wheel"]`.
  2. Adicionar `[tool.setuptools.package-data]` com `"alexandria" = ["data/*.json"]` e `include-package-data = true`.
  3. Organizar `[project.optional-dependencies]`:
     - `alexandria = ["click>=8.1"]`
     - `dev = ["pytest>=8.0", "coverage>=7.5", "black>=24.0", "flake8>=7.0", "build>=1.2", "twine>=5.0"]`
     - `all = ["gurudev-core[alexandria,dev]"]`
  4. Avaliar expor `alexandria = "alexandria.cli:cli"` em `[project.scripts]` (ou tratar `alexandria` como extra documentado) e remover `setup.py` se redundante ou mantê-lo mínimo.
  5. Sincronizar `requirements.txt` (ou documentar que `pyproject.toml` é a fonte canônica).
- **Arquivos afetados:** `pyproject.toml`, `requirements.txt`, `setup.py` (opcional).
- **Esforço estimado:** **0,5 dia-eng (XS)**
- **Dependências e ordem:** Pode ser feito junto ou logo após `EMP-01`. **Fase 1.**
- **Risco:** **Baixo** — mudança puramente declarativa e 100% verificável inspecionando o `.whl`.
- **Critério de aceite verificável:**
  ```bash
  python -m build
  python -c "import zipfile, glob; z=zipfile.ZipFile(glob.glob('dist/*.whl')[0]); assert any(n.endswith('alexandria/data/programming_languages.json') for n in z.namelist())"
  /tmp/v_emp01/bin/pip install --force-reinstall dist/gurudev_core-*.whl
  cd /tmp && /tmp/v_emp01/bin/python -c "from alexandria import LanguageAnalyzer; assert len(LanguageAnalyzer().list_languages()) == 23"
  ```

### `EMP-03` — Isolar tabelas LALR do PLY (`parsetab.py`) fora do CWD
- **Problema (evidência):** `src/parser.py:1169-1178` chama `yacc.yacc(start='programa', **kwargs)` sem `outputdir`/`write_tables`, gerando `src/parsetab.py` (86 KB) em tempo de execução. Em instalações via wheel onde `site-packages` é *read-only*, ou quando o usuário roda `gurudev run` em seu próprio diretório, o PLY polui o CWD com `parsetab.py`/`parser.out` ou emite avisos de permissão.
- **Correção passo a passo:**
  1. Em `gurudev/parser.py`, configurar `build_parser()` para: (a) usar cache singleton em memória (`_CACHED_PARSER`) evitando reconstruir a tabela LALR a cada chamada a `parse()` (hoje `parse()` reconstrói lexer e parser do zero a cada invocação!); (b) usar `write_tables=False` por padrão em runtime **ou** gravar tabela em diretório de cache de usuário (`tempfile.gettempdir()` / `platformdirs`) / pré-gerar `gurudev/_parsetab.py` durante o build.
  2. Garantir `debug=False` não cria `parser.out` em nenhum diretório.
  3. Medir tempo de startup antes/depois (caching em memória reduz drasticamente o overhead em REPL e testes).
- **Arquivos afetados:** `gurudev/parser.py`, `tests/test_cli_repl.py` (ou `tests/test_packaging_runtime.py`).
- **Esforço estimado:** **0,5–1 dia-eng (S)**
- **Dependências e ordem:** Depende de `EMP-01`. **Fase 1.**
- **Risco:** **Baixo** — atenção apenas a `build_parser(debug=True)` em testes de depuração e isolamento de estado do lexer entre chamadas a `parse()` (instanciar novo `lexer` ou resetar `lineno=1` a cada `parse()`).
- **Critério de aceite verificável:**
  ```bash
  mkdir -p /tmp/ro_test && chmod 555 /tmp/ro_test
  (cd /tmp/ro_test && gurudev run /caminho/examples/hello.guru)
  test ! -e /tmp/ro_test/parsetab.py && test ! -e /tmp/ro_test/parser.out
  chmod 755 /tmp/ro_test && rmdir /tmp/ro_test
  ```

### `EMP-04` — Limpeza de artefatos legados/órfãos na raiz e atualização do `Makefile`
- **Problema (evidência):** Raiz do repositório contém scripts temporários de diagnóstico (`diag.py`, `full_diag.py`, `full_diag2.py`, `fix_exec_se.txt`), runner legado quebrado (`run_interpreter_test.py` com `ImportError`), código morto (`src/symbol_table.py`, 111 stmts, 0% cobertura, 0 imports), gitlink órfão `site-agencia-laos` (`160000 commit 2b3bd44...` sem `.gitmodules`) e `Makefile` herdado de `alexandria-lang v0.1.0` com alvos quebrados (`docs && make html`, `--cov=alexandria`).
- **Correção passo a passo:**
  1. Remover via `git rm`: `diag.py`, `full_diag.py`, `full_diag2.py`, `fix_exec_se.txt`, `run_interpreter_test.py`, `src/symbol_table.py` (confirmando antes com `git grep` que nenhum teste ou doc os importa) e `git rm --cached site-agencia-laos` + remover diretório vazio.
  2. Reescrever `Makefile` com alvos reais do `gurudev-core`: `install`, `install-dev`, `test`, `cov`, `lint`, `format`, `build`, `clean`, `smoke-wheel` (incluindo alias `setup` citado em `CONTRIBUTING.md`).
- **Arquivos afetados:** `diag.py`, `full_diag.py`, `full_diag2.py`, `fix_exec_se.txt`, `run_interpreter_test.py`, `src/symbol_table.py`, `site-agencia-laos`, `Makefile`.
- **Esforço estimado:** **0,5 dia-eng (XS)**
- **Dependências e ordem:** Depende de `EMP-01`. **Fase 1 (paralelizável).**
- **Risco:** **Baixo** — arquivos confirmados como não utilizados pela suíte de 741 testes.
- **Critério de aceite verificável:**
  ```bash
  git ls-tree HEAD | grep -v "160000" > /dev/null && ! git ls-tree HEAD | grep "^160000"
  make lint && make test
  ```

---

## Camada 2 — Integração Contínua (`CI`)

### `CI-01` — Restaurar job `lint` verde na `main` (desbloquear `build`)
- **Problema (evidência):** Último run em `main` (`41207087063`): `test (3.10/3.11/3.12)` passou, mas `lint` falhou e causou `build: skipped` (`needs: [test, lint]`). Reprodução local: `black --check src/ alexandria/` falha em **19 de 21 arquivos**; `ruff check src/ alexandria/ tests/` reporta 432 itens (incluindo 36 `F401`).
- **Correção passo a passo:**
  1. Adicionar configuração explícita de `black` (`line-length = 88`) e `flake8` (ou substituir `black`+`flake8` por `ruff check` + `ruff format --check` em `.github/workflows/ci.yml`, ou adicionar `.flake8` compatível com `black`: `max-line-length = 88`, `extend-ignore = E203,W503` e `per-file-ignores` se necessário).
  2. Rodar `black` sobre `src/` e `alexandria/` em commit puramente cosmético dedicado.
  3. Limpar os imports não utilizados (`F401`), variáveis não usadas (`F841`) e erros `E`/`F`/`W` reportados pelo `flake8` em `src/`, `alexandria/` e `tests/`.
  4. Validar que `black --check` e `flake8` retornam `0` localmente e que os 3 jobs (`test`, `lint`, `build`) ficam verdes no PR.
- **Arquivos afetados:** `.github/workflows/ci.yml`, `pyproject.toml` (e/ou `.flake8`), 19 arquivos em `src/` e `alexandria/`, imports em `tests/`.
- **Esforço estimado:** **0,5–1 dia-eng (S)**
- **Dependências e ordem:** **Nenhuma — deve ser o PRIMEIRO PR (Fase 0, Caminho Crítico)** para que todos os PRs seguintes rodem em CI verde e sem conflitos de formatação.
- **Risco:** **Baixo** — commit puramente de formatação/limpeza de imports, validado pela suíte completa de testes.
- **Critério de aceite verificável:**
  ```bash
  black --check src/ alexandria/
  flake8 src/ alexandria/ tests/
  # No GitHub Actions do PR: jobs test (3.10, 3.11, 3.12), lint e build todos com conclusion == "success"
  ```

### `CI-02` — Adicionar smoke test pós-instalação do wheel e `twine check` no CI
- **Problema (evidência):** `.github/workflows/ci.yml:44-54` apenas roda `python -m build` sem validar os artefatos gerados nem instalá-los em ambiente limpo. Por isso `src` como pacote top-level, ausência de `alexandria/data/*.json` no wheel e quebras de `gurudev repl`/`test` não foram detectados pelo CI.
- **Correção passo a passo:**
  1. No job `build` de `.github/workflows/ci.yml`, instalar `build` e `twine` e rodar `python -m twine check dist/*`.
  2. Criar um venv limpo em `/tmp/smoke-venv`, instalar `dist/gurudev_core-*.whl` fora do diretório do repo (`cd /tmp`).
  3. Executar no venv limpo:
     - `gurudev --version`
     - `gurudev run $GITHUB_WORKSPACE/examples/hello.guru`
     - `printf 'Int x = 2;\nescrever(x + 3);\nsair\n' | gurudev repl`
     - `python -c "import gurudev; from alexandria import LanguageAnalyzer; assert len(LanguageAnalyzer().list_languages()) > 0"`
     - Validar que `python -c "import src"` falha (`ModuleNotFoundError`).
- **Arquivos afetados:** `.github/workflows/ci.yml`.
- **Esforço estimado:** **0,5 dia-eng (XS)**
- **Dependências e ordem:** Depende de `EMP-01` e `EMP-02`. **Fase 1.**
- **Risco:** **Baixo** — apenas fortalece a verificação do CI.
- **Critério de aceite verificável:**
  - Job `build` no GitHub Actions executa `twine check dist/*` e todos os comandos de smoke test em `/tmp` com exit `0`.

### `CI-03` — Cobertura mínima no CI, matriz multi-OS + Python 3.13 e Dependabot completo
- **Problema (evidência):** CI não mede cobertura (`src/cli.py` e `src/repl.py` ficaram em 0%), testa apenas `ubuntu-latest` e Python `3.10–3.12` (sem 3.13, sem Windows/macOS), e `.github/dependabot.yml` só monitora `pip` (não `github-actions`).
- **Correção passo a passo:**
  1. Adicionar passo `coverage run --source=gurudev -m pytest tests/ assistente/ benchmarks/` e `coverage report --fail-under=85` (começando com piso `75` na Fase 1 e subindo para `85` após `TST-03`).
  2. Adicionar job ou matriz para `windows-latest` e `macos-latest` em Python 3.12 (lembrando que `tests/test_fuzz_regressoes.py` já tem `skipif(os.name != "posix")` na linha 25), e incluir `"3.13"` na matriz Linux.
  3. Adicionar entrada `package-ecosystem: "github-actions"` em `.github/dependabot.yml`.
  4. Adicionar passo de validação dos exemplos da documentação (integrado a `DOC-01`).
- **Arquivos afetados:** `.github/workflows/ci.yml`, `.github/dependabot.yml`, `pyproject.toml` (`[tool.coverage.*]`).
- **Esforço estimado:** **1 dia-eng (S)**
- **Dependências e ordem:** Passo básico na **Fase 1**; elevação do piso para 85% e doc-check na **Fase 4** (após `TST-03` e `DOC-01`).
- **Risco:** **Médio** — testes em Windows podem expor diferenças de encoding (`utf-8` em `open()`) ou separador de caminhos (`/` vs `\`). *Mitigação:* corrigir chamadas a `open()` sem `encoding="utf-8"` e usar `pathlib.Path`.
- **Critério de aceite verificável:**
  - Workflow CI verde em Linux (Python 3.10, 3.11, 3.12, 3.13), macOS e Windows, com `coverage report --fail-under=85` aprovado.

---

## Camada 3 — Linguagem (Semântica e Interpretador) (`LING`)

### `LING-01` — Curto-circuito em `&&`/`||` e separação estrita de `Bool` vs `Int`
- **Problema (evidência):** (1) Em `src/interpreter.py:733-752`, `_x_OperacaoBinaria` avalia `left = self._e(n.esquerda)` e `right = self._e(n.direita)` **antes** de verificar o operador: `falso && (1 / 0 == 0)` gera `ZeroDivisionError`; (2) `verdadeiro + 1` imprime `2` porque em Python `isinstance(True, int)` é `True`.
- **Correção passo a passo:**
  1. Em `_x_OperacaoBinaria`, tratar `op == "&&"` e `op == "||"` **antes** de avaliar `n.direita`:
     - `&&`: avaliar `left`; se `not left`, retornar `False` (ou `bool(left)`); senão avaliar `right` e retornar `bool(right)`.
     - `||`: avaliar `left`; se `left`, retornar `True`; senão avaliar `right` e retornar `bool(right)`.
  2. Definir helper `_eh_numero(v) -> bool` (`isinstance(v, (int, float)) and not isinstance(v, bool)`) e usá-lo em todas as operações aritméticas/comparações ordenadas, recusando `bool` com `GuruDevError`.
- **Arquivos afetados:** `gurudev/interpreter.py`, `tests/test_interpreter.py` (ou `tests/test_operadores.py`).
- **Esforço estimado:** **0,5 dia-eng (XS)**
- **Dependências e ordem:** Depende de `EMP-01`. Pode ser combinado com `LING-02` no mesmo PR. **Fase 2 (Caminho Crítico).**
- **Risco:** **Baixo** — conferir se algum teste ou caso de `conformidade.json` do fuzzing usava `bool` em soma (ajustar somente se for bug conhecido; rodar `test_fuzz_regressoes.py`).
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_operadores.py -v
  # Casos obrigatórios:
  # - falso && (1 / 0 == 0) -> False sem erro
  # - verdadeiro || (1 / 0 == 0) -> True sem erro
  # - verdadeiro + 1 -> GuruDevError
  ```

### `LING-02` — Validação de tipos em operadores binários/unários, divisão por zero e limite de `String * Int` (F5, F6, F10)
- **Problema (evidência):** `fuzz/analise-falhas.md` e `tests/test_fuzz_regressoes.py` registram **13 casos `XFAIL`**: 9 `TypeError` em `_x_OperacaoBinaria` (F5), 2 `ZeroDivisionError` em `/` e `%` (F5), 1 `TypeError` em `_x_OperacaoUnaria` (F6: `-"ABC"`), e 1 estouro de memória em `"ção🙂" * 2147483648` (F10).
- **Correção passo a passo:**
  1. Definir tabela explícita de tipos permitidos por operador em `_x_OperacaoBinaria`:
     - `+`: número+número → soma; string+qualquer (ou string+string) → concatenação (preservar compatibilidade com `examples/` que fazem `"x = " + 10` ou explicitar regra); lista+lista → concatenação (opcional, documentado); qualquer outro par → `GuruDevError` com linha e tipos.
     - `-`, `*`, `/`, `%`: exigir `_eh_numero(left)` e `_eh_numero(right)`; se `/` ou `%` e `right == 0`, levantar `GuruDevError("divisao por zero", lineno=n.lineno)`.
     - Decisão explícita para `F10` (`String * Int`): proibir `String * Int` no operador `*` (já existe o método explícito `texto.repetir(n)`, que receberá limite máximo de tamanho ex.: `MAX_STRING_LEN = 1_000_000` em `STD-01`) **ou** impor o mesmo teto `MAX_STRING_LEN` em `*`. Recomenda-se proibir `String * Int` para evitar herança acidental do Python e manter semântica clara.
     - `<`, `<=`, `>`, `>=`: permitir número+número ou string+string; outros pares → `GuruDevError`.
     - `==`, `!=`: tratar `True == 1` como `False` (evitando igualdade implícita `bool`/`int` do Python).
  2. Em `_x_OperacaoUnaria`: `-` exige `_eh_numero(val)` (senão `GuruDevError`); `!` retorna `not val`.
  3. Remover as entradas F5, F6 e F10 do bloco `xfail` em `fuzz/analise-falhas.md` e em `tests/fuzz_regressoes/casos.json`.
- **Arquivos afetados:** `gurudev/interpreter.py`, `fuzz/analise-falhas.md`, `tests/fuzz_regressoes/casos.json`, `tests/test_operadores.py`.
- **Esforço estimado:** **1–1,5 dias-eng (S)**
- **Dependências e ordem:** Depende de `EMP-01` e `LING-01`. **Fase 2 (Caminho Crítico).**
- **Risco:** **Médio** — algum programa de `conformidade.json` pode usar `"a" * 3` ou `1 == verdadeiro`; rodar `tests/test_fuzz_regressoes.py` imediatamente para validar.
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_fuzz_regressoes.py -k "OperacaoBinaria or OperacaoUnaria or MEMORIA" -v
  # 13 passed, 0 xfailed, 0 failed
  ```

### `LING-03` — Semântica de escopos, `Ambiente.set()` na cadeia de pais e `ACU` consistente
- **Problema (evidência):** (1) `src/interpreter.py:105-110`: `Ambiente.set()` escreve sempre em `self.vars[nome]` sem consultar `self.pai`, permitindo atribuir a variável nunca declarada (`nao_declarada = 42;` passa) e fazendo shadowing silencioso em vez de atualizar variável externa ou respeitar `ACU` do escopo pai (`ACU.Int x = 1; funcao f() { x = 2; }` imprime `dentro: 2 | fora: 1`); (2) `_x_Se`, `_x_Enquanto`, `_x_Para` e `_x_ParaCada` não criam escopo de bloco, vazando variáveis locais (`Int i` de `for`) para fora do laço.
- **Correção passo a passo:**
  1. Em `Ambiente.set(nome, valor, freeze=False)`: percorrer a cadeia `atual = self` → `atual.pai` procurando onde `nome in atual.vars`:
     - Se encontrado: verificar `if nome in atual.frozen: raise GuruDevError(...)`; atualizar `atual.vars[nome] = valor`; se `freeze`, adicionar em `atual.frozen`.
     - Se não encontrado em nenhum escopo: levantar `GuruDevError(f"variavel '{nome}' nao declarada")`.
  2. Em `Ambiente.decl(nome, valor, tipo=None, freeze=False)`: declarar no escopo atual (mantendo o `tipo` declarado na entrada da variável para validação futura em `set()`!).
  3. Criar escopo filho `Ambiente(pai=self.env)` com `try/finally` ao entrar nos corpos de `_x_Se`, `_x_Enquanto`, `_x_Para` (englobando a variável de inicialização `Int i = 0`) e `_x_ParaCada`.
  4. Verificar compatibilidade com todos os exemplos (`examples/*.guru`, `evidence_gate/politica.guru`, `benchmarks/v2/`) — `evidence_gate/politica.guru` declara `veredito`/`motivo` fora do `if` e atribui dentro do `if`, que passará a funcionar de forma limpa via busca na cadeia `pai`!
- **Arquivos afetados:** `gurudev/interpreter.py`, `tests/test_fluxo.py`, `tests/test_interpreter.py`, `tests/test_escopo.py` (novo).
- **Esforço estimado:** **1,5–2 dias-eng (M)**
- **Dependências e ordem:** Depende de `LING-02`. **Fase 2 (Caminho Crítico).**
- **Risco:** **Alto** — pode quebrar testes antigos ou casos de `conformidade.json` que faziam atribuição sem declaração prévia (ex.: `x = 1;` sem `Int x`). *Mitigação:* rodar toda a suíte (`tests/`, `assistente/`, `benchmarks/`) e auditar cada eventual ajuste de teste antes de consolidar.
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_escopo.py tests/test_fluxo.py tests/test_evidence_gate.py tests/test_examples.py -v
  # Casos obrigatórios:
  # - nao_declarada = 42; -> GuruDevError
  # - ACU.Int x = 1; funcao f() { x = 2; } f(); -> GuruDevError
  # - para (Int i = 0; i < 3; i = i + 1) {} escrever(i); -> GuruDevError (i fora do escopo)
  ```

### `LING-04` — Contrato de tipos completo, checagem de aridade e limite de recursão (F9)
- **Problema (evidência):** (1) `_x_DeclaracaoVariavel` (`src/interpreter.py:365`) ignora `n.tipo` (`Int x = "texto";` executa sem erro); (2) `_ligar_parametros` e `_x_ChamadaFuncao` ignoram tipos de parâmetro/retorno (`funcao f(Int a) -> Int { return "oi"; } f("x")` passa) e ignoram aridade (`f()` em função de 2 obrigatórios passa `None`, argumentos extras são descartados — F9); (3) `_verificar_tipo` só checa 5 primitivos em atributos de classe, ignorando tipos de usuário (`Pessoa p = Carro()`); (4) recursão infinita vaza `RecursionError` (PR #27 aberto para parte 1).
- **Correção passo a passo:**
  1. Integrar/alinhar com o PR #27 (`correcoes/f9-recursao`): adicionar contador `self._profundidade_chamada` com teto configurável (`MAX_RECURSAO = 200` ou `500`), levantando `GuruDevError("profundidade maxima de recursao atingida")` em `_x_ChamadaFuncao` e `_chamar_metodo`.
  2. Em `_ligar_parametros(fn, args, call_env)`:
     - Calcular `min_args` (parâmetros sem `valor_padrao`) e `max_args = len(fn.parametros)`.
     - Se `len(args) < min_args` ou `len(args) > max_args`, levantar `GuruDevError` com nome da função, esperado e recebido.
     - Validar o tipo de cada argumento (inclusive padrão) contra `p.tipo`.
  3. Expandir `_verificar_tipo(tipo, valor, contexto)` para:
     - Suportar `String`, `Int`, `Float`, `Bool`, `Array`, `Object` (dict), `Void` (somente `None`), e **tipos de classe de usuário** (se `self._buscar_classe(tipo)` existe, exigir `isinstance(valor, Instancia)` compatível com a classe ou superclasse).
     - Para tipos multimodais ainda não implementados (`Formula`, `Temporal`, `Imagem`, `Audio`, `Video`, `Tabela`, `Grafo`), emitir erro claro ou aviso explícito (ver política na Seção 4) em vez de aceitar qualquer coisa silenciosamente.
  4. Aplicar `_verificar_tipo` em: (a) `_x_DeclaracaoVariavel`, (b) `Ambiente.set()` usando o tipo registrado na declaração, (c) `_ligar_parametros`, (d) retorno de `_x_ChamadaFuncao`/`_chamar_metodo` quando `fn.tipo_retorno` for especificado, e (e) `_instanciar` / `_x_PropAtribuicao`.
  5. Remover F9 do bloco `xfail` em `fuzz/analise-falhas.md` e `tests/fuzz_regressoes/casos.json`.
- **Arquivos afetados:** `gurudev/interpreter.py`, `fuzz/analise-falhas.md`, `tests/fuzz_regressoes/casos.json`, `tests/test_classes.py`, `tests/test_funcao.py`, `tests/test_tipos.py` (novo).
- **Esforço estimado:** **2–3 dias-eng (M)**
- **Dependências e ordem:** Depende de `LING-03` e coordenação com PR #27 (se PR #27 for mergeado antes, reaproveitar a implementação de limite de recursão). **Fase 2 (Caminho Crítico).**
- **Risco:** **Alto** — checagem estrita de tipos e aridade pode revelar inconsistências nos próprios exemplos/testes (ex.: `Int x = 10 / 2;` onde `/` em Python retorna `float` `5.0`!). *Mitigação:* definir explicitamente se `Int / Int` retorna `Float` (e exigir `Float` na variável ou ter divisão inteira `//`), testar contra todos os `examples/*.guru` e `tests/` antes do merge.
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_tipos.py tests/test_classes.py tests/test_funcao.py tests/test_fuzz_regressoes.py -k "RECURSAO or tipos or classes or funcao" -v
  # 0 xfail em RECURSAO; Int x = "a" -> GuruDevError; f() sem arg obrigatorio -> GuruDevError; atributo tipado por outra classe validado.
  ```

### `LING-05` — Corrigir `[subescritas]` (`subscritas` → `subescritas`) com opt-in de segurança e compensação real
- **Problema (evidência):** `src/interpreter.py:209` checa `hasattr(bloco, 'subscritas')`, mas `Bloco` (`src/ast_nodes.py:68`) define `subescritas` — nenhuma subescrita em `[bloco]` executa (comprovado em `examples/quantum_demo.guru` e coverage 0 nas linhas 210-211). Adicionalmente, `_x_SubescritaLinguagem` (`src/interpreter.py:674-682`) executa `exec()` com `builtins` completos e engole qualquer exceção em `last_subscrita_result = {"__error__": ...}` sem acionar `$$compensacao$$`.
- **Correção passo a passo:**
  1. Adicionar parâmetro `allow_foreign_exec: bool = False` em `Interpreter.__init__()` (seguro por padrão: `False`).
  2. Corrigir `bloco.subscritas` → `bloco.subescritas` em `_exec_bloco_com_compensacao` (e corrigir o mock em `tests/test_quantum_dispatch.py:48` de `b.subscritas` para `b.subescritas`).
  3. Em `_x_SubescritaLinguagem`:
     - Manter análise estática via Alexandria (`self.semantic_analyzer`) sempre ativa (não executa código).
     - Se `n.linguagem == "python"`: se `not self.allow_foreign_exec`, registrar nota/aviso em `self.last_subscrita_result = {"__skipped__": "allow_foreign_exec=False"}` (ou levantar `GuruDevError` configurável); se `allow_foreign_exec=True`, executar `exec(...)` e, se ocorrer exceção, registrar em `last_subscrita_result` **e relançar** `GuruDevError` para que `$$compensacao$$` (`$$erro]`) seja efetivamente acionado!
     - Para linguagens sem runtime integrado (`rust`, `javascript`, `c++`, `java`, `csharp`, `sql`, `r`, `wasm`), registrar `{"__lang__": n.linguagem, "__executado__": False}` de forma explícita e documentada.
  4. Expor flag `--allow-python-subescrita` em `gurudev run` (`CLI-01`).
  5. Para `paralelo { ... }` e `em <lang> { ... }`: documentar `paralelo` como execução sequencial provisória (ou emitir aviso explícito se desejado) até Fase pós-1.0.
- **Arquivos afetados:** `gurudev/interpreter.py`, `gurudev/cli.py`, `tests/test_quantum_dispatch.py`, `tests/test_seguranca_fronteira_python.py`, `tests/test_subescritas.py` (novo).
- **Esforço estimado:** **1–1,5 dias-eng (S)**
- **Dependências e ordem:** Depende de `EMP-01`. **Fase 2 (paralelizável após `LING-02`, atenção a edits em `interpreter.py`).**
- **Risco:** **Médio** — impacto direto em segurança (`exec()`) e em `tests/fuzz_regressoes/conformidade/` (que contêm blocos `[subescritas]`). *Mitigação:* `allow_foreign_exec=False` como default garante zero execução acidental no fuzzing e na demo do assistente.
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_subescritas.py tests/test_seguranca_fronteira_python.py tests/test_quantum_dispatch.py tests/test_fuzz_regressoes.py -v
  # Com allow_foreign_exec=False: ¿python? nao executa exec().
  # Com allow_foreign_exec=True: ¿python? 1/0 ?/python? dispara bloco $$erro] de $$compensacao$$.
  ```

### `LING-06` — Funções de primeira classe, closures e `Array.mapear()`/`Array.filtrar()` reais
- **Problema (evidência):** Em `src/interpreter.py:92-93`, funções ficam em `env.funcs`, separadas de `env.vars`. Passar função GuruDev como argumento (`a.mapear(dobro)`) falha com `GuruDevError: variavel 'dobro' nao definida`. E `src/nativas.py:451-459` espera um `callable` Python.
- **Correção passo a passo:**
  1. Criar objeto `FuncaoValor(definicao, closure_env)` em `gurudev/instancia.py` (ou `gurudev/valores.py`) que captura o ambiente léxico de definição (`closure_env`) e pode ser armazenado em `env.vars` (mantendo compatibilidade com `env.get_func` ou unificando em `env.vars`).
  2. Permitir que `_x_ChamadaFuncao` invoque qualquer `FuncaoValor` resolvido via escopo (e expressões que retornem `FuncaoValor`), executando o corpo com `Ambiente(pai=fn.closure_env)`.
  3. Criar helper `Interpreter.invocar_chamavel(alvo, args)` que aceita tanto `FuncaoValor` quanto builtin Python, e injetar esse invoker no dispatch de `ArrayMethods.mapear` e `ArrayMethods.filtrar` (em `gurudev/interpreter.py` / `gurudev/nativas.py`).
  4. Opcionalmente suportar atribuição de função a variável (`Funcao f = dobro; f(5);`).
- **Arquivos afetados:** `gurudev/instancia.py` (ou `gurudev/valores.py`), `gurudev/interpreter.py`, `gurudev/nativas.py`, `tests/test_funcao.py`, `tests/test_nativas.py`.
- **Esforço estimado:** **2 dias-eng (M)**
- **Dependências e ordem:** Depende de `LING-03` e `LING-04`. **Fase 3.**
- **Risco:** **Médio** — mudança de escopo de chamada de dinâmico (`pai=self.env`) para léxico (`pai=fn.closure_env`) em closures; confirmar compatibilidade com recursão mútua e `examples/funcoes.guru` / `examples/teoria_geral_funcao.guru`.
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_funcao.py tests/test_nativas.py -v
  # Casos obrigatórios:
  # - funcao dobro(Int x) -> Int { return x * 2; } [1, 2, 3].mapear(dobro) == [2, 4, 6]
  # - [1, 2, 3, 4].filtrar(eh_par) == [2, 4]
  # - closure capturando variável do escopo externo
  ```

### `LING-07` — Sistema de módulos (`importar`), herança (`extends`), interfaces (`implements`) e diagnósticos com linha/coluna/stack
- **Problema (evidência):** (1) `importar "mod.guru";` dá erro sintático — impossível dividir um projeto em múltiplos arquivos; (2) `classe B extends A {}` grava `__super__` no dict da classe (`src/interpreter.py:381`) e nunca o consulta (`b.oi()` → `GuruDevError: metodo 'oi' nao existe na classe 'B'`), e `implements` é ignorado; (3) `GuruDevError` não carrega arquivo, linha, coluna nem *stack trace* GuruDev.
- **Correção passo a passo:**
  1. **Diagnósticos estruturados:** enriquecer `GuruDevError(mensagem, arquivo=None, linha=None, coluna=None, pilha=None)` mantendo pilha de chamadas (`self._call_stack`) no `Interpreter` e formatando traceback legível em `gurudev run`.
  2. **Herança (`extends`) e interfaces (`implements`):**
     - Em `_x_DefinicaoClasse`: resolver `superclasse` via `_buscar_classe(n.superclasse)` (levantar `GuruDevError` se inexistente ou ciclo); herdar `__atributos__` e `__metodos__` (com sobrescrita pelos da subclasse).
     - Para `implements`: verificar que cada interface/classe listada existe e que todos os seus métodos estão presentes na classe implementadora (senão `GuruDevError`).
  3. **Sistema de módulos (`importar`):**
     - Adicionar token `IMPORT_KEYWORD` (`importar` / `import`) no lexer e nó `Importacao(caminho, alias=None)` no parser/AST (`importar "util.guru";` e `importar "util.guru" como util;`).
     - No interpretador, manter `_modulos_carregados` (cache por caminho absoluto) e `_modulos_em_carga` (detecção de ciclo → `GuruDevError`), resolvendo relativo ao arquivo atual (`self.arquivo_atual`).
     - Exportar símbolos públicos do módulo sob namespace `alias` (ou no escopo atual quando sem alias).
- **Arquivos afetados:** `gurudev/lexer/gurudev_lexer.py`, `gurudev/ast_nodes.py`, `gurudev/parser.py`, `gurudev/interpreter.py`, `gurudev/instancia.py`, `tests/test_classes.py`, `tests/test_modulos.py` (novo).
- **Esforço estimado:** **3–4 dias-eng (M/L)**
- **Dependências e ordem:** Depende de `LING-04` e `PAR-03` (para não introduzir novos conflitos na gramática). **Fase 3.**
- **Risco:** **Médio** — resolução de caminhos entre Windows/POSIX e detecção de ciclos em imports. *Mitigação:* usar `pathlib.Path.resolve()` e testar 4 cenários (relativo, aninhado, cache/idempotência, ciclo).
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_classes.py tests/test_modulos.py -v
  # Casos obrigatórios:
  # - subclasse herda método/atributo da superclasse e sobrescreve método
  # - implements sem método obrigatório -> GuruDevError
  # - projeto 2 arquivos (main.guru importa util.guru) executa via gurudev run
  # - import circular -> GuruDevError determinístico
  # - erro em função aninhada exibe arquivo, linha e pilha GuruDev
  ```

---

## Camada 4 — Parser e Gramática (`PAR`)

### `PAR-01` — Erros léxicos bloqueantes, escapes em strings e literal `nulo`/`null`
- **Problema (evidência):** (1) `src/lexer/gurudev_lexer.py:407,486,613,819`: `t_error` apenas dá `print(...)` e `t.lexer.skip(1)`: `Int x = 10 @; escrever(x);` imprime `10` e retorna exit `0`; (2) `t_STRING_LITERAL` (linhas 320, 509, 789) faz `t.value[1:-1]` sem decodificar escapes (`tamanho("a\nb") == 4`); (3) `nulo`/`null` não existem em `reserved` (`String s = nulo;` → `GuruDevError: variavel 'nulo' nao definida`).
- **Correção passo a passo:**
  1. Criar lista `lexer.errors = []` em `build_lexer()` (e rastrear coluna via offset da última quebra de linha). Em todos os `t_*_error`, registrar `(lineno, col, char)` em `t.lexer.errors` (em vez de apenas imprimir e seguir). Em `parse()`, se `lexer.errors` não estiver vazio (ou ocorrer `p_error`), acumular erros sintáticos/léxicos e retornar erro estruturado (ou `None` com erros acessíveis via `parse_com_erros()`), garantindo que `gurudev run` saia com código `!= 0` e **nunca** execute código com erro léxico.
  2. Criar helper `_decodificar_string(raw)` tratando `\n`, `\t`, `\r`, `\"`, `\\`, `\0` (e levantando erro léxico em escape inválido ou string não fechada), aplicando nos 3 estados (`INITIAL`, `gurudevcode`, `compensacao`).
  3. Adicionar `'nulo': 'NULL_LITERAL'` e `'null': 'NULL_LITERAL'` em `reserved` e regra `p_producao_null` produzindo `Literal(valor=None, tipo='null')`.
- **Arquivos afetados:** `gurudev/lexer/gurudev_lexer.py`, `gurudev/parser.py`, `tests/test_lexer_cpp_block.py`, `tests/test_lexer_erros.py` (novo).
- **Esforço estimado:** **1–1,5 dias-eng (S)**
- **Dependências e ordem:** Depende de `EMP-01`. **Fase 2 (Caminho Crítico).**
- **Risco:** **Médio** — strings existentes em testes/exemplos que contenham `\` literal (ex.: caminhos Windows ou regex) podem mudar se não escapadas. *Mitigação:* auditar todas as strings em `examples/` e `tests/` com `git grep '\\' examples/ tests/`.
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_lexer_erros.py tests/test_examples.py -v
  # Casos obrigatórios:
  # - Int x = 10 @; -> erro léxico, parse falha, CLI retorna exit != 0
  # - tamanho("a\nb") == 3 e "a\"b" contém aspas duplas
  # - String s = nulo; escrever(s); -> imprime "nulo"
  ```

### `PAR-02` — Indexação/mutação de arrays (`a[i]`, `a[i] = v`) e literal de objeto/mapa (`{}`)
- **Problema (evidência):** Sondas empíricas: `Array a = [10, 20]; escrever(a[0]);` falha com `token inesperado '['`; `Object o = {};` falha com `token inesperado '{'` (quebrando `examples/demo_interpreter_pendente.guru` na linha 17).
- **Correção passo a passo:**
  1. Adicionar nós da AST em `gurudev/ast_nodes.py`:
     - `ObjetoLiteral(pares: List[Tuple[Node, Node]])`
     - `AcessoIndice(alvo: Node, indice: Node)`
     - `AtribuicaoIndice(alvo: Node, indice: Node, valor: Node)`
  2. Adicionar produções em `gurudev/parser.py`:
     - `objeto_literal : LBRACE pares_opt RBRACE` (suportando `{}` e `{"chave": valor, ...}`)
     - `acesso_indice : producao_de_valor LBRACKET producao_de_valor RBRACKET` (integrado com precedência pós-fixada em `PAR-03`/`PAR-04` ou inicialmente em `ID LBRACKET ...`)
     - `atribuicao_indice : ID LBRACKET producao_de_valor RBRACKET ASSIGN producao_de_valor` como `oracao_de_codigo`.
  3. Implementar `_x_ObjetoLiteral`, `_x_AcessoIndice` (suportando `list` por índice inteiro com checagem de limites → `GuruDevError`, `str` por índice inteiro, e `dict` por chave → `GuruDevError` se ausente) e `_x_AtribuicaoIndice` (para `list` e `dict`, com validação de índice/tipo → `GuruDevError`).
  4. Remover `demo_interpreter_pendente.guru` de `PENDENTES` em `tests/test_examples.py` (ou validar que vira XPASS e concluir em `TST-02`).
- **Arquivos afetados:** `gurudev/ast_nodes.py`, `gurudev/parser.py`, `gurudev/interpreter.py`, `tests/test_colecoes.py` (novo).
- **Esforço estimado:** **1,5–2 dias-eng (M)**
- **Dependências e ordem:** Depende de `PAR-01` e `LING-02`. **Fase 2 (Caminho Crítico).**
- **Risco:** **Médio** — `{` já abre `bloco_corpo`; em posição de expressão (`producao_de_valor`), `{` não conflita com statements, mas exige verificação com `yacc.yacc(debug=True)` para não aumentar conflitos LALR.
- **Critério de aceite verificável:**
  ```bash
  gurudev run examples/demo_interpreter_pendente.guru
  pytest tests/test_colecoes.py -v
  # Exit 0 em demo_interpreter_pendente.guru; a[0], a[1] = 99, a[99] -> GuruDevError, o = {"a": 1}; o["a"] == 1.
  ```

### `PAR-03` — Refatoração da gramática PLY para zerar conflitos LALR (151 S/R e 42 R/R)
- **Problema (evidência):** Regeneração LALR com `PlyLogger` reportou `WARNING: 151 shift/reduce conflicts`, `WARNING: 42 reduce/reduce conflicts` e `WARNING: rejected rule (empty -> <empty>) in state 375` (causado por duas regras concorrentes para `if`: `p_if_elif_statement` + `elif_chain` vs `p_if_statement` + `else_opt`, além de `tipo : ID` competindo com `ID` em statements/expressões).
- **Correção passo a passo:**
  1. Remover as regras redundantes `p_if_elif_statement`, `p_elif_chain_multiple` e `p_elif_chain_single` (`src/parser.py:811-832`), pois `p_if_statement` + `p_else_opt_elif` + `p_else_opt_else` + `p_else_opt_empty` já cobrem todas as cadeias `if` / `elif*` / `else?` de forma recursiva e sem ambiguidade (eliminando imediatamente a regra rejeitada no estado 375).
  2. Separar não-terminais de `tipo_primitivo` vs `tipo_usuario (ID)` e fatorar prefixos comuns em declarações (`caso_opt`, `tipo`, `ID`) e chamadas/acessos (`ID DOT ID ...`) para eliminar os conflitos S/R e R/R gerados por `tipo : ID` vs `atribuicao : ID ...` vs `chamada_funcao : ID ...`.
  3. Desambiguar `tipo_generico` (`tipo LESS_THAN tipo GREATER_THAN`) em contexto de declaração vs operador `<` em expressão.
  4. Adicionar teste automatizado `tests/test_gramatica_lalr.py` que invoca `yacc.yacc(debug=True, write_tables=False)` capturando `PlyLogger` e afirma **`0 reduce/reduce conflicts`**, **`0 rejected rules`** e **`0 shift/reduce conflicts`** (ou no máximo os clássicos explicitamente justificados, meta = 0).
- **Arquivos afetados:** `gurudev/parser.py`, `tests/test_gramatica_lalr.py` (novo), `tests/test_correcoes_parser_controle.py`.
- **Esforço estimado:** **3–4 dias-eng (L)**
- **Dependências e ordem:** Depende de `PAR-02`. **Fase 3 (Caminho Crítico).**
- **Risco:** **Alto** — refatoração de gramática LALR pode introduzir regressões sutis em construções ontológicas ou casos gramaticais. *Mitigação:* rodar `test_fuzz_regressoes.py` (60 casos de conformidade + regressões) e todos os testes existentes a cada subpasso.
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_gramatica_lalr.py tests/test_correcoes_parser_controle.py tests/test_fuzz_regressoes.py -v
  # 0 reduce/reduce conflicts, 0 rejected rules, 0 shift/reduce conflicts inesperados; 100% conformidade preservada.
  ```

### `PAR-04` — Expressões pós-fixadas gerais e encadeamento de métodos/acessos (`a.b().c()`, `a.b.c`)
- **Problema (evidência):** `examples/hello_pendente.guru:24` (`texto.trim().maiusculo()`) falha com `Erro sintático: token inesperado '.'`. `p_chamada_metodo` (`src/parser.py:946`) só aceita `ID DOT ID LPAREN ...` (um nível de profundidade).
- **Correção passo a passo:**
  1. Introduzir hierarquia de expressão `expressao_primaria` → `expressao_posfixa` na gramática limpa (`PAR-03`):
     - `expressao_posfixa : expressao_primaria`
     - `| expressao_posfixa DOT ID LPAREN argumentos_opt RPAREN` (`ChamadaMetodo(objeto=p[1], metodo=p[3], argumentos=p[5])`)
     - `| expressao_posfixa DOT ID` (`AcessoPropriedade(objeto=p[1], propriedade=p[3])`)
     - `| expressao_posfixa LBRACKET producao_de_valor RBRACKET` (`AcessoIndice(alvo=p[1], indice=p[3])`)
     - `| expressao_posfixa LPAREN argumentos_opt RPAREN` (chamada de função retornada por expressão, alinhando com `LING-06`).
  2. Garantir que `Interpreter._x_ChamadaMetodo` e `_x_AcessoPropriedade` (que já possuem `if isinstance(n.objeto, Node): obj = self._e(n.objeto)`) e `_x_PropAtribuicao` suportem receptores encadeados (`a.b.c = 1`).
  3. Manter suporte às formas com caso gramatical (`VOC.obj.metodo()`, `GEN.obj.prop`, `ACU.obj.prop = v`).
- **Arquivos afetados:** `gurudev/parser.py`, `gurudev/ast_nodes.py`, `gurudev/interpreter.py`, `tests/test_encadeamento.py` (novo).
- **Esforço estimado:** **1,5–2 dias-eng (M)**
- **Dependências e ordem:** Depende de `PAR-03`. **Fase 3 (Caminho Crítico).**
- **Risco:** **Médio** — interação entre `caso_gramatical DOT ...` e `expressao_posfixa DOT ...`. *Mitigação:* testes de gramática LALR (`PAR-03`) garantem ausência de ambiguidade.
- **Critério de aceite verificável:**
  ```bash
  gurudev run examples/hello_pendente.guru
  pytest tests/test_encadeamento.py tests/test_gramatica_lalr.py -v
  # Exit 0 em hello_pendente.guru; texto.trim().maiusculo() == "GURUDEV"; obj.a.b().c[0] funcional.
  ```

---

## Camada 5 — Testes e Fuzzing (`TST`)

### `TST-01` — Zerar os 56 `xfail` de regressão do fuzzing e rodar nova campanha pós-correção
- **Problema (evidência):** `tests/test_fuzz_regressoes.py` tem **56 `XFAIL` ativos** (42 F7, 11 F5, 1 F6, 1 F9, 1 F10). A campanha anterior foi no commit `2d1bb1d` (11/10/2026) antes de todas as correções planejadas.
- **Correção passo a passo:**
  1. Conforme `LING-02` (F5/F6/F10), `STD-01` (F7) e `LING-04` (F9) forem entregues, limpar integralmente o bloco `xfail` de `fuzz/analise-falhas.md` e remover `"xfail"` de todos os itens de `tests/fuzz_regressoes/casos.json`.
  2. Após concluir Fase 3 (`PAR-03`, `PAR-04`, `LING-06`, `LING-07`), atualizar `fuzz/gramatica.py` para gerar também indexação (`a[i]`), `{}` e encadeamento (`a.b().c()`).
  3. Rodar nova campanha determinística de fuzzing (≥ 30 min, semente fixa) e triar qualquer assinatura nova — exigindo **0 crashes Python não tratados** antes do release.
- **Arquivos afetados:** `fuzz/analise-falhas.md`, `fuzz/gramatica.py`, `tests/fuzz_regressoes/casos.json`, `tests/fuzz_regressoes/casos/*` (se houver novos casos).
- **Esforço estimado:** **1–1,5 dias-eng (S)**
- **Dependências e ordem:** Parte 1 (zerar 56 xfails) fecha ao final da **Fase 2** (após `LING-02`, `LING-04`, `STD-01`); Parte 2 (nova rodada de fuzzing) na **Fase 4**.
- **Risco:** **Baixo** — o mecanismo `xfail(strict=True)` já obriga a sincronização.
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_fuzz_regressoes.py -v
  # 123 passed (ou mais), 0 xfailed, 0 failed
  ```

### `TST-02` — Promover `examples/*_pendente.guru` e corrigir `examples/quantum_demo.guru`
- **Problema (evidência):** `tests/test_examples.py:20-25` mantém 2 exemplos em `PENDENTES` (`demo_interpreter_pendente.guru` e `hello_pendente.guru`); `examples/quantum_demo.guru` não aciona R⁶ nem `QuantumResult` porque omite `[$$paradigma="quantico"$$]`.
- **Correção passo a passo:**
  1. Após `PAR-02` e `PAR-04`, validar que `demo_interpreter_pendente.guru` e `hello_pendente.guru` passam, incorporar/substituir os conteúdos nos exemplos principais (ou renomear/remover sufixo `_pendente` e zerar `PENDENTES = {}` em `tests/test_examples.py`).
  2. Ajustar `examples/quantum_demo.guru` para declarar paradigma quântico válido (ou documentar claramente sua saída) de modo que o exemplo demonstre o que promete.
  3. Em `tests/test_examples.py`, validar também o código de saída e saída esperada não vazia de cada exemplo.
- **Arquivos afetados:** `examples/demo_interpreter_pendente.guru`, `examples/hello_pendente.guru`, `examples/quantum_demo.guru`, `tests/test_examples.py`.
- **Esforço estimado:** **0,5 dia-eng (XS)**
- **Dependências e ordem:** Depende de `PAR-02` e `PAR-04`. **Fase 3.**
- **Risco:** **Baixo** — validar se algum texto do `README.md` referencia os nomes `hello.guru` / `demo_interpreter.guru` (preservar os nomes principais!).
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_examples.py -v
  # 100% passed, 0 xfailed, 0 arquivos *_pendente.guru no diretório examples/
  ```

### `TST-03` — Elevar cobertura do núcleo para ≥ 85% e corrigir lacunas de testes em Alexandria
- **Problema (evidência):** Cobertura real medida pós-PR #32: `src/lexer/gurudev_lexer.py` **63%**, `src/nativas.py` **66%**, `src/cli.py` **69%**, `src/repl.py` **77%**, `src/parser.py` **81%**, total `src/*` **75%**; em `alexandria/`: `cli.py` **0%**, `translator.py` **21%** (e gera JS inválido em `examples/basic_usage.py`), `bridge.py` **35%**.
- **Correção passo a passo:**
  1. Escrever testes unitários direcionados para os ramos descobertos de:
     - `gurudev/lexer/gurudev_lexer.py` (todos os estados de subescrita, comentários multilinha, erros léxicos, escapes, atributos de sobrescrita) → meta ≥ 85%.
     - `gurudev/nativas.py` (todas as 25 nativas + 17 métodos String + 18 métodos Array + novas funções I/O/Object, casos válidos e inválidos) → meta ≥ 90%.
     - `gurudev/cli.py` e `gurudev/repl.py` (todas as novas flags `argparse`, stderr, stdin, multiline com strings) → meta ≥ 85%.
  2. Separar claramente os testes do núcleo dos testes de pesquisa (via markers pytest `core`, `alexandria`, `quantum`, `demos` em `pyproject.toml`).
  3. Em `alexandria/cli.py`, adicionar testes básicos (condicionados ao extra `click`) para que o CLI de Alexandria não permaneça em 0%.
- **Arquivos afetados:** `pyproject.toml`, `tests/test_lexer_completo.py` (novo), `tests/test_nativas.py`, `tests/test_cli_repl.py`, `tests/test_alexandria_cli.py` (novo).
- **Esforço estimado:** **2–2,5 dias-eng (M)**
- **Dependências e ordem:** Depende de `STD-01..03` e `CLI-01..02`. **Fase 4 (paralelizável por módulo).**
- **Risco:** **Baixo** — somente adição de testes e markers.
- **Critério de aceite verificável:**
  ```bash
  coverage run --source=gurudev -m pytest tests/ assistente/ benchmarks/ -q
  coverage report --fail-under=85 -m
  ```

---

## Camada 6 — Biblioteca Padrão (`STD`)

### `STD-01` — Camada unificada de validação de argumentos em `nativas.py` (resolve F7 — 42 casos)
- **Problema (evidência):** Família F7 (`fuzz/analise-falhas.md:115-136`): **42 assinaturas** de falha em 28 funções/métodos de `src/nativas.py` vazam `TypeError` (27), `ValueError` (5), `RuntimeError` (4), `OverflowError` (3), `ZeroDivisionError` (2) e `JSONDecodeError` (1). Até erros intencionais usam classes erradas (`tamanho` levanta `TypeError`; `pop`/`primeiro`/`ultimo` levantam `RuntimeError`).
- **Correção passo a passo:**
  1. Criar decorador/validador único em `gurudev/nativas.py` (ex.: `_validar(min_args, max_args, tipos=..., faixa=...)`) que valida quantidade de argumentos, tipos GuruDev (distinguindo `Bool` de `Int`!) e domínios matemáticos (`logaritmo(x<=0)`, `raiz(x<0, par)`, `raiz(x, 0)`, `potencia` overflow, `de_json` inválido, `randint(a>b)`, `repetir(n<0 ou n>MAX)`).
  2. Converter todas as exceções levantadas por `Builtins`, `StringMethods` e `ArrayMethods` para `GuruDevError` com mensagem clara em português citando nome da função e motivo.
  3. Impor limite de memória seguro em `String.repetir(n)` (ex.: resultado ≤ 1.000.000 chars) para prevenir DoS equivalente a F10.
  4. Remover F7 do bloco `xfail` em `fuzz/analise-falhas.md` e `tests/fuzz_regressoes/casos.json`.
- **Arquivos afetados:** `gurudev/nativas.py`, `gurudev/interpreter.py` (se importar `GuruDevError` de módulo comum `gurudev/erros.py` para evitar import circular), `fuzz/analise-falhas.md`, `tests/fuzz_regressoes/casos.json`, `tests/test_nativas.py`.
- **Esforço estimado:** **1,5–2 dias-eng (M)**
- **Dependências e ordem:** Depende de `EMP-01`. **Fase 2 (paralelizável com `LING-02` e `PAR-01`!).**
- **Risco:** **Baixo** — criar `gurudev/erros.py` com `GuruDevError` evita import circular entre `interpreter.py` e `nativas.py`; verificar testes existentes que esperavam `TypeError` ou `RuntimeError` diretamente em `nativas.py`.
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_fuzz_regressoes.py -k "Nativas" -v
  pytest tests/test_nativas.py tests/test_contratos_biblioteca.py -v
  # 42/42 casos F7 em PASS (0 xfail); zero exceções Python cruas escapando de nativas.
  ```

### `STD-02` — Corrigir lacunas da stdlib atual (`para_json` com `Instancia`, métodos de `Object`, `teto`/`piso`, `escrever`/`imprimir`)
- **Problema (evidência):** (1) `Builtins._to_json_serializable` (`src/nativas.py:145-150`) falha em `Instancia`; (2) com `PAR-02` adicionando literal `{}`, `Object`/`dict` não possui `ObjectMethods` (`chaves`, `valores`, `tem_chave`, `remover_chave`, `tamanho`, `vazio`); (3) `docs/BIBLIOTECA_PADRAO.md` lista `ceil`/`floor` sem equivalente no runtime; (4) `escrever` e `imprimir` são idênticos.
- **Correção passo a passo:**
  1. Atualizar `Builtins._to_json_serializable` para serializar `Instancia` como `{"__classe__": v.classe, **atributos_serializados}` (com detecção de ciclo via `seen` → `GuruDevError`).
  2. Criar dispatcher `ObjectMethods` (análogo a `StringMethods`/`ArrayMethods`) em `gurudev/nativas.py` e plugar em `Interpreter._x_ChamadaMetodo` para `isinstance(obj, dict)`: `chaves()`, `valores()`, `itens()`, `tem_chave(k)`, `obter(k, padrao)`, `remover(k)`, `tamanho()`, `vazio()`, `limpar()`, `copiar()`.
  3. Adicionar `teto(x)` (`math.ceil`) e `piso(x)` (`math.floor`) em `Builtins.registro()` com validação `STD-01`.
  4. Documentar/decidir `escrever` vs `imprimir` (manter ambos com newline por retrocompatibilidade com todos os exemplos/testes existentes e registrar explicitamente no contrato).
- **Arquivos afetados:** `gurudev/nativas.py`, `gurudev/interpreter.py`, `tests/test_nativas.py`, `tests/test_contratos_biblioteca.py`.
- **Esforço estimado:** **1–1,5 dias-eng (S)**
- **Dependências e ordem:** Depende de `STD-01` e `PAR-02`. **Fase 3.**
- **Risco:** **Baixo** — `ObjectMethods` em `dict` não deve conflitar com namespaces internos de classe (que podem ser encapsulados em objeto `ClasseDefinicao` distinto de `dict` para maior limpeza!).
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_nativas.py tests/test_contratos_biblioteca.py -v
  # Casos obrigatórios: para_json(Pessoa(...)) retorna JSON válido; {"a": 1}.chaves() == ["a"]; teto(2.1) == 3; piso(2.9) == 2.
  ```

### `STD-03` — Biblioteca padrão mínima para programas reais (I/O de arquivos, CLI args, env, exit, tempo)
- **Problema (evidência):** Hoje um programa GuruDev não consegue ler/gravar um arquivo em disco, ler argumentos passados na linha de comando, consultar variável de ambiente, encerrar com código de saída específico nem obter timestamp. Isso restringe a linguagem a scripts de brinquedo.
- **Correção passo a passo:**
  1. Adicionar funções nativas (ou namespace stdlib) validadas por `STD-01`:
     - Arquivos: `ler_arquivo(caminho)` (UTF-8), `escrever_arquivo(caminho, conteudo)`, `anexar_arquivo(caminho, conteudo)`, `arquivo_existe(caminho)` — todos convertendo `OSError`/`UnicodeDecodeError` em `GuruDevError`.
     - Processo/Ambiente: `argumentos()` (lista `Array` de `String` passada via CLI), `variavel_ambiente(nome, padrao="")`, `sair(codigo=0)` (levanta `ExitSignal(codigo)` tratado limpo na CLI).
     - Tempo: `agora_timestamp()` (epoch float) e `agora_iso()` (ISO-8601 UTC).
  2. Adicionar flag `allow_io: bool = True` no `Interpreter` (permitindo que `assistente/executor.py` e `evidence_gate/politica.py` desabilitem I/O facilmente com `allow_io=False`, garantindo que a adição de I/O não enfraqueça a segurança das demos!).
- **Arquivos afetados:** `gurudev/nativas.py`, `gurudev/interpreter.py`, `gurudev/cli.py`, `assistente/executor.py`, `evidence_gate/politica.py`, `tests/test_stdlib_io.py` (novo).
- **Esforço estimado:** **1,5–2 dias-eng (M)**
- **Dependências e ordem:** Depende de `STD-01` e `CLI-01` (para repasse de `argumentos()`). **Fase 3 (paralelizável com `PAR-03`/`PAR-04`).**
- **Risco:** **Médio** — I/O de arquivos em interpretador usado pelo `assistente` público exige `allow_io=False` obrigatório no `assistente/executor.py` e `evidence_gate/politica.py`! *Mitigação:* teste de segurança explícito em `tests/test_seguranca_fronteira_python.py` e `tests/test_evidence_gate.py`.
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_stdlib_io.py tests/test_evidence_gate.py assistente/test_assistente.py -v
  # Script .guru grava e lê arquivo temporário, lê argumentos() e sai com sair(3) -> exit code 3.
  # Com allow_io=False: ler_arquivo() levanta GuruDevError.
  ```

---

## Camada 7 — CLI e REPL (`CLI`)

### `CLI-01` — CLI profissional com `argparse`, `stderr`, novos subcomandos e repasse de argumentos
- **Problema (evidência):** `src/cli.py` faz parse manual de `sys.argv`: falha se `--debug` vier antes do arquivo (`gurudev run --debug a.guru`), imprime erros no `stdout` em vez de `stderr`, exige extensão `.guru`, não aceita `-c "codigo"` nem `stdin` (`-`), não possui `gurudev check` (validação sem executar) nem `gurudev ast`, e não repassa argumentos ao programa `.guru`.
- **Correção passo a passo:**
  1. Reescrever `gurudev/cli.py` com `argparse` (stdlib Python, zero novas dependências), suportando:
     - `gurudev run <arquivo|-> [--debug] [--allow-python-subescrita] [-- args...]`
     - `gurudev -c "<codigo>"` (execução inline)
     - `gurudev check <arquivo>` (lex + parse sem executar; exit `0` se válido, `2` se erro léxico/sintático)
     - `gurudev ast <arquivo>` (imprime AST formatada)
     - `gurudev repl [--debug]`
     - `gurudev test [pytest-args...]`
     - `gurudev --version` / `-V`
  2. Enviar todas as mensagens de erro (`gurudev: ...`, erros léxicos/sintáticos/runtime) para `sys.stderr`, padronizando códigos de saída (`0` OK, `1` erro runtime, `2` erro CLI/léxico/sintático, `N` de `sair(N)`).
  3. Manter compatibilidade com atalho `gurudev arquivo.guru` (verificando se o 1º arg não é subcomando conhecido e termina com `.guru`).
- **Arquivos afetados:** `gurudev/cli.py`, `tests/test_cli_repl.py`, `tests/test_examples.py` (verificar captura de `stderr`).
- **Esforço estimado:** **1–1,5 dias-eng (S)**
- **Dependências e ordem:** Depende de `EMP-01` e `PAR-01` (para `check` detectar erros léxicos). **Fase 3 (paralelizável).**
- **Risco:** **Baixo** — `tests/test_examples.py` já combina `stdout + stderr`; conferir `assistente/executor.py` caso invoque `cli.py`.
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_cli_repl.py tests/test_examples.py -v
  gurudev -c 'escrever(2 + 2);'          # stdout: 4, exit 0
  gurudev check examples/hello.guru      # exit 0, sem executar efeitos
  gurudev check <(echo 'Int x = @;')     # stderr com erro, exit 2
  ```

### `CLI-02` — REPL ergonômico (`readline`, auto-print de expressões e multiline seguro)
- **Problema (evidência):** `src/repl.py`: (1) não usa `readline` (sem histórico nem edição com setas); (2) não imprime valor de expressões digitadas diretamente (ex.: `1 + 2` não imprime nada, exige `escrever(1 + 2)`); (3) `_needs_more()` (`src/repl.py:97-107`) conta `{`, `(`, `[` de forma ingênua inclusive dentro de strings literais (ex.: `String s = "{";` trava o REPL esperando `}`).
- **Correção passo a passo:**
  1. Carregar `readline` opcionalmente (`try: import readline`) com arquivo de histórico em `~/.gurudev_history` (ignorado silenciosamente em Windows/ambientes sem `readline`).
  2. Reescrever `_needs_more(buffer)` usando o próprio lexer (ou varredor que ignora conteúdo dentro de `"..."` e comentários `//`, `/*...*/`) contando saldo total do buffer acumulado (e não apenas da última linha!).
  3. Permitir avaliação direta de expressões no REPL (quando o comando não for statement, tentar parsear/avaliar expressão e imprimir `Builtins._repr(val)` se `val is not None`).
  4. Suportar comandos `:ajuda` / `ajuda`, `:limpar` / `limpar`, `:sair` / `sair` (mantendo retrocompatibilidade com `limpar`/`sair` sem `:`).
- **Arquivos afetados:** `gurudev/repl.py`, `tests/test_cli_repl.py`.
- **Esforço estimado:** **1 dia-eng (S)**
- **Dependências e ordem:** Depende de `EMP-01` e `PAR-01`. **Fase 3 (paralelizável com `CLI-01`).**
- **Risco:** **Baixo** — totalmente isolado em `gurudev/repl.py`.
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_cli_repl.py -v
  # Casos obrigatórios:
  # - String s = "{"; não fica preso em multiline
  # - bloco if (...) {\n  escrever(1);\n} executa ao fechar a chave
  # - expressão 2 + 2 imprime 4 (ou resultado formatado)
  ```

---

## Camada 8 — Documentação de Uso (`DOC`)

### `DOC-01` — Guia `GETTING_STARTED.md` e `REFERENCIA_LINGUAGEM.md` verificados pelo CI
- **Problema (evidência):** Não existe tutorial de primeiros passos nem referência fiel ao runtime atual; `docs/` contém sobretudo whitepapers teóricos e especificações aspiracionais (GVM, GuruByte, Compiler Spec) que não correspondem ao que executa hoje.
- **Correção passo a passo:**
  1. Criar `docs/GETTING_STARTED.md`: instalação (`pip install gurudev-core`), primeiro programa, uso da CLI (`run`, `check`, `repl`, `-c`), exemplos progressivos (variáveis, tipos, fluxo, funções, classes, coleções, módulos, I/O, blocos ontológicos).
  2. Criar `docs/REFERENCIA_LINGUAGEM.md`: referência concisa e 100% fiel ao runtime v1.0 (tabela de tipos, operadores e precedência, escopo, herança, módulos, stdlib completa com assinaturas e erros, casos gramaticais suportados, e limites explícitos).
  3. Criar script `tests/test_docs_snippets.py` que extrai blocos ```` ```gurudev ```` de `docs/GETTING_STARTED.md` e `docs/REFERENCIA_LINGUAGEM.md` (exceto blocos marcados `gurudev-erro` / `gurudev-snippet`) e os executa automaticamente no `pytest` para impedir deriva futura entre doc e código!
- **Arquivos afetados:** `docs/GETTING_STARTED.md` (novo), `docs/REFERENCIA_LINGUAGEM.md` (novo), `tests/test_docs_snippets.py` (novo).
- **Esforço estimado:** **2–2,5 dias-eng (M)**
- **Dependências e ordem:** Depende de `PAR-02`, `PAR-04`, `LING-07`, `STD-03`, `CLI-01` (documentar a interface final estabilizada). **Fase 4.**
- **Risco:** **Baixo** — o teste `test_docs_snippets.py` garante veracidade contínua.
- **Critério de aceite verificável:**
  ```bash
  pytest tests/test_docs_snippets.py -v
  # 100% dos blocos executáveis da documentação passam sem erro.
  ```

### `DOC-02` — Corrigir defeitos objetivos em docs auxiliares e links quebrados
- **Problema (evidência):** (1) `docs/BIBLIOTECA_PADRAO.md:64-122` contém shell heredocs (`cat <<'EOF' > ...`) vazados dentro do Markdown; (2) `docs/SINTAXE.md` lista `VOC.ler()`, `Math.abs()`, `Texto.tamanho()`, `func`, `var` como sintaxe da linguagem; (3) `BILINGUAL_INDEX.md` e `docs/README_EN.md` apontam para link quebrado `docs/README.md (Da Gramática EBNF da Guruev)`; (4) `CONTRIBUTING.md` orienta `make setup` e estrutura `tests/unit/`, `tests/integration/` inexistentes.
- **Correção passo a passo:**
  1. Limpar `docs/BIBLIOTECA_PADRAO.md` (remover linhas 64–122 vazadas e alinhar tabela ao `STD-01..03`).
  2. Atualizar `docs/SINTAXE.md` (e `docs/SINTAXE_EN.md`) para refletir a sintaxe real executável (e marcar claramente o que é especificação futura).
  3. Corrigir link quebrado em `BILINGUAL_INDEX.md` e `docs/README_EN.md` para apontar para `docs/GRAMATICA_EBNF_GURUDEV.md`.
  4. Atualizar `CONTRIBUTING.md` (e `CONTRIBUTING_EN.md`) com comandos reais (`pip install -e ".[dev]"`, `pytest`, `black`, `flake8`, estrutura real de `tests/`).
  5. Adicionar teste/script de verificação de links internos Markdown (`tests/test_docs_links.py`) para garantir 0 links internos quebrados.
  6. *(Nota)*: Não tocar em `README.md` / `LICENSE` / whitepapers de tese sem aprovação editorial específica (as pequenas divergências numéricas do `README.md` — 23 vs 25 linguagens, 31 vs 99 testes, diretório `grammar/` — ficam listadas para revisão editorial do fundador na Fase 5).
- **Arquivos afetados:** `docs/BIBLIOTECA_PADRAO.md`, `docs/SINTAXE.md`, `docs/SINTAXE_EN.md`, `BILINGUAL_INDEX.md`, `docs/README_EN.md`, `CONTRIBUTING.md`, `CONTRIBUTING_EN.md`, `tests/test_docs_links.py` (novo).
- **Esforço estimado:** **1–1,5 dias-eng (S)**
- **Dependências e ordem:** Depende de `EMP-04` (para refletir `Makefile` e layout novo). **Fase 4 (paralelizável com `DOC-01` e `TST-03`).**
- **Risco:** **Baixo** — respeita estritamente a regra de não alterar documentos de tese/fundamentação nem `README.md`.
- **Critério de aceite verificável:**
  ```bash
  ! rg "cat <<'EOF'" docs/
  pytest tests/test_docs_links.py -v
  # 0 links relativos quebrados nos docs de uso e índices.
  ```

### `DOC-03` — Documentação explícita do modelo de segurança e limites de runtime
- **Problema (evidência):** O interpretador executa em processo Python e suporta subescritas `¿python?` (opt-in após `LING-05`) e I/O de arquivos (`STD-03`). Terceiros avaliando a linguagem precisam saber claramente o que é proteção de fronteira (`_`, `tipos_interop`, `allow_foreign_exec`, `allow_io`) vs o que exige isolamento de SO (container/seccomp).
- **Correção passo a passo:**
  1. Criar `docs/SEGURANCA_RUNTIME.md` consolidando a fronteira Python (`docs/seguranca/S1-regressao-combinada.md`), o opt-in de subescritas (`--allow-python-subescrita`), o controle `allow_io`, os limites de recursão/memória (F9/F10) e recomendações de isolamento para execução de código de terceiros.
  2. Referenciar `docs/SEGURANCA_RUNTIME.md` a partir de `SECURITY.md` (`GOV-02`) e `docs/GETTING_STARTED.md`.
- **Arquivos afetados:** `docs/SEGURANCA_RUNTIME.md` (novo).
- **Esforço estimado:** **0,5 dia-eng (XS)**
- **Dependências e ordem:** Depende de `LING-05`, `STD-03` e `GOV-02`. **Fase 4 (paralelizável).**
- **Risco:** **Baixo** — puramente documental.
- **Critério de aceite verificável:**
  - `docs/SEGURANCA_RUNTIME.md` existe, sem links quebrados em `test_docs_links.py`, e cobre explicitamente `allow_foreign_exec`, `allow_io`, `tipos_interop`, `MAX_RECURSAO` e isolamento de SO.

---

## Camada 9 — Licença e Governança (`GOV`)

### `GOV-01` — Saneamento do conflito de cabeçalhos `MIT` vs `LICENSE` (BSL 1.1)
- **Problema (evidência):** `LICENSE` e `pyproject.toml:10` declaram **Business Source License 1.1** (uso comercial restrito até `2029-05-07`), porém `src/quantum_result.py:13`, `alexandria/__init__.py:6`, `experiments/__init__.py:8`, `experiments/piroot_vqe/__init__.py:12`, `experiments/piroot_vqe/piroot_vqe.py:33`, `experiments/piroot_vqe/barren_plateau_test.py:31` e `experiments/piroot_vqe/README.md:151` declaram `Licenca: MIT`. Isso cria insegurança jurídica para qualquer terceiro.
- **Correção passo a passo:**
  1. **Decisão obrigatória do licenciador (fundador):** escolher entre (Opção A) todo o repositório sob BSL 1.1 (atualizando os 7 cabeçalhos `MIT` → `BSL 1.1` com referência a `LICENSE`), ou (Opção B) licenciamento explícito por diretório (ex.: `gurudev/` sob BSL 1.1 e `alexandria/`/`experiments/` sob MIT com `LICENSE-MIT` dedicado e nota em `NOTICE`/`pyproject.toml`).
  2. Aplicar a decisão aprovada nos cabeçalhos dos arquivos (sem alterar `LICENSE` salvo revisão jurídica formal do licenciador).
  3. Adicionar verificação automatizada em teste/lint para impedir novos cabeçalhos de licença divergentes.
- **Arquivos afetados:** `gurudev/quantum_result.py`, `alexandria/__init__.py`, `experiments/__init__.py`, `experiments/piroot_vqe/{__init__,piroot_vqe,barren_plateau_test}.py`, `experiments/piroot_vqe/README.md` (e `NOTICE` se Opção B).
- **Esforço estimado:** **0,5 dia-eng (XS)** *(após decisão humana do licenciador)*
- **Dependências e ordem:** Depende de decisão do fundador (pode ser colhida já na Fase 0). Execução na **Fase 1 ou Fase 4 (paralelizável)**.
- **Risco:** **Alto (jurídico)** se alterado sem aprovação do titular da PI. *Mitigação:* **nunca** executar sem aprovação explícita por escrito do licenciador no PR/issue.
- **Critério de aceite verificável:**
  ```bash
  # Se Opção A (BSL 1.1 unificada):
  ! rg -i "Licen[cç]a:\s*MIT" gurudev/ alexandria/ experiments/
  # Se Opção B (multi-licença): NOTICE + LICENSE-MIT presentes e coerentes com cada diretório.
  ```

### `GOV-02` — Criar arquivos padrão de governança e templates GitHub
- **Problema (evidência):** Estão ausentes no repositório: `SECURITY.md`, `CODE_OF_CONDUCT.md`, `CHANGELOG.md`, `.github/CODEOWNERS`, `.github/PULL_REQUEST_TEMPLATE.md` e `.github/ISSUE_TEMPLATE/`.
- **Correção passo a passo:**
  1. Criar `SECURITY.md` com canal de reporte responsável (ex.: e-mail oficial da Hubstry-DeepTech), SLA indicativo, versões suportadas e link para `docs/SEGURANCA_RUNTIME.md`.
  2. Criar `CODE_OF_CONDUCT.md` (Contributor Covenant ou Dodecálogo com regras claras de conduta e canal de denúncia).
  3. Criar `CHANGELOG.md` no formato [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) começando com `[Unreleased]`.
  4. Criar `.github/PULL_REQUEST_TEMPLATE.md` (checklist de testes, lint, docs, compatibilidade, regra de merge manual) e `.github/ISSUE_TEMPLATE/{bug_report.yml,feature_request.yml}`.
  5. Criar `.github/CODEOWNERS` protegendo `LICENSE`, `README.md`, `docs/WHITEPAPER*.md`, `docs/FORMALIZACAO_MATEMATICA*.md` e `.github/workflows/`.
- **Arquivos afetados:** `SECURITY.md`, `CODE_OF_CONDUCT.md`, `CHANGELOG.md`, `.github/CODEOWNERS`, `.github/PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/bug_report.yml`, `.github/ISSUE_TEMPLATE/feature_request.yml`.
- **Esforço estimado:** **0,5–1 dia-eng (S)**
- **Dependências e ordem:** Nenhuma dependência técnica. **Fase 1 (100% paralelizável — zero sobreposição de arquivos com `EMP-*`!).**
- **Risco:** **Baixo** — apenas arquivos novos de governança.
- **Critério de aceite verificável:**
  ```bash
  for f in SECURITY.md CODE_OF_CONDUCT.md CHANGELOG.md .github/CODEOWNERS .github/PULL_REQUEST_TEMPLATE.md .github/ISSUE_TEMPLATE/bug_report.yml .github/ISSUE_TEMPLATE/feature_request.yml; do
    test -s "$f" || exit 1
  done
  ```

---

## Camada 10 — Versionamento e Release (`REL`)

### `REL-01` — Fonte única de versão SemVer e preparação do `CHANGELOG.md`
- **Problema (evidência):** 7 versões divergentes coexistem no repositório (`1.2.0a0`, `v1.2.0-alpha`, `v1.1.0-alpha`, `v1.0.0-alpha`, `0.3.0`, `v0.2.0`, `v0.1.0-alpha`), zero tags git, e `pyproject.toml` declara `1.2.0a0` com `Development Status :: 2 - Pre-Alpha`.
- **Correção passo a passo:**
  1. Definir política SemVer única em `pyproject.toml` (`version`) lida em runtime via `gurudev.__version__` (`importlib.metadata`), removendo números de versão hardcoded em docstrings/banners de `gurudev/*.py` e `examples/run_example.py`.
  2. Definir numeração clara de lançamento: como `1.2.0a0` já está no `pyproject.toml`, escolher entre (a) `0.9.0b1` → `1.0.0` (se nunca publicado no PyPI, recomendado para alinhar SemVer) ou (b) `1.2.0b1` → `1.2.0` (se já houver reserva/referência externa a `1.2.x`), atualizando `classifiers` (`Development Status :: 4 - Beta` no beta, `5 - Production/Stable` na v1.0).
  3. Preencher `CHANGELOG.md` com todas as mudanças consolidadas até o marco de beta/release.
- **Arquivos afetados:** `pyproject.toml`, `gurudev/{__init__,parser,interpreter,ast_nodes,semantic_analyzer,quantum_result}.py`, `gurudev/lexer/gurudev_lexer.py`, `examples/run_example.py`, `CHANGELOG.md`.
- **Esforço estimado:** **0,5 dia-eng (XS)**
- **Dependências e ordem:** Depende de `GOV-02` e conclusão das Fases 1–4. **Fase 5.**
- **Risco:** **Baixo** — validar com teste que `gurudev.__version__ == pyproject.toml["project"]["version"]`.
- **Critério de aceite verificável:**
  ```bash
  python -c "import tomllib, gurudev; v=tomllib.load(open('pyproject.toml','rb'))['project']['version']; assert gurudev.__version__ == v, (gurudev.__version__, v)"
  ```

### `REL-02` — Workflow automatizado de release (TestPyPI → PyPI + GitHub Release)
- **Problema (evidência):** `git tag -l` e `gh release list` estão vazios; não existe `.github/workflows/release.yml` nem processo repetível de publicação no PyPI.
- **Correção passo a passo:**
  1. Criar `.github/workflows/release.yml` disparado por tag `v*.*.*` (com `environment: testpypi` para pré-releases `a`/`b`/`rc` e `environment: pypi` com aprovação manual para stable).
  2. Etapas do workflow: (a) conferir que a tag `vX.Y.Z` bate com `pyproject.toml` `version`; (b) rodar suíte completa + lint; (c) `python -m build` + `twine check dist/*`; (d) publicar via Trusted Publisher (OIDC, sem API token estático) no TestPyPI e validar `pip install` + `gurudev run` em runner limpo; (e) publicar no PyPI (apenas com aprovação manual do maintainer) e criar GitHub Release com notas extraídas do `CHANGELOG.md`.
  3. Executar ensaio completo com tag `v0.9.0b1` (ou `v1.2.0b1`) no TestPyPI antes da tag final `v1.0.0`.
- **Arquivos afetados:** `.github/workflows/release.yml` (novo).
- **Esforço estimado:** **1 dia-eng (S)**
- **Dependências e ordem:** Depende de `CI-02`, `CI-03`, `REL-01`, `GOV-01` e configuração manual única de Trusted Publisher no TestPyPI/PyPI pelo maintainer. **Fase 5 (Gate final G5).**
- **Risco:** **Médio** — publicação no PyPI é irreversível por número de versão. *Mitigação:* sempre validar no TestPyPI primeiro e exigir `environment` com aprovação manual no GitHub antes do upload ao PyPI de produção.
- **Critério de aceite verificável:**
  ```bash
  # Após tag de ensaio no TestPyPI:
  python -m venv /tmp/v_testpypi
  /tmp/v_testpypi/bin/pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ gurudev-core
  cd /tmp && /tmp/v_testpypi/bin/gurudev --version
  cd /tmp && /tmp/v_testpypi/bin/gurudev -c 'escrever("pronto para terceiros");'
  ```

---

# 2. Sequência de Execução em Fases, Caminho Crítico e Paralelização

## 2.1. Diagrama do Caminho Crítico e Faixas Paralelas

```mermaid
flowchart TD
    F0["FASE 0 — Destravar CI<br/>CI-01 (Caminho Crítico)"]
    G0(["Gate G0: CI 100% verde na main"])

    F1A["EMP-01: src/ -> gurudev/<br/>(Caminho Crítico)"]
    F1B["EMP-02 + EMP-03 + CI-02<br/>(Wheel, PLY cache, smoke test)"]
    F1C["Paralelo: GOV-02 + EMP-04 + GOV-01*<br/>(Governança, limpeza raiz, licença)"]
    G1(["Gate G1: Pacote instalável em venv limpo"])

    F2A["Trilha Runtime: LING-01 -> LING-02 -> LING-03 -> LING-04<br/>(Curto-circuito, F5/F6/F10, escopo, tipos/aridade/F9)"]
    F2B["Paralelo 1: STD-01<br/>(Validação F7 em nativas.py)"]
    F2C["Paralelo 2: PAR-01 -> PAR-02<br/>(Erros léxicos, escapes, nulo, a[i], {})"]
    F2D["Paralelo 3: LING-05<br/>(subescritas opt-in + compensação)"]
    G2(["Gate G2: 0 xfail em fuzz + núcleo confiável"])

    F3A["Trilha Gramática: PAR-03 -> PAR-04 -> TST-02<br/>(0 conflitos LALR, encadeamento, 0 exemplos pendentes)"]
    F3B["Paralelo 1: LING-06 -> LING-07<br/>(Closures/mapear, módulos, herança, stack trace)"]
    F3C["Paralelo 2: STD-02 -> STD-03<br/>(ObjectMethods, para_json, I/O, args, env)"]
    F3D["Paralelo 3: CLI-01 + CLI-02<br/>(argparse, check/ast/-c, REPL readline)"]
    G3(["Gate G3: Feature-complete v1.0"])

    F4A["TST-01 (fuzzing 2ª rodada) + TST-03 (cov >= 85%) + CI-03"]
    F4B["Paralelo: DOC-01 + DOC-02 + DOC-03<br/>(Getting Started, Referência testada, Segurança)"]
    G4(["Gate G4: Qualidade, cobertura >= 85% e docs verificadas"])

    F5["FASE 5 — Release<br/>REL-01 -> REL-02 (TestPyPI -> PyPI + GitHub Release)"]
    G5(["Gate G5: GuruDev v1.0 Ready-to-Go"])

    F0 --> G0
    G0 --> F1A --> F1B --> G1
    G0 --> F1C --> G1
    G1 --> F2A --> G2
    G1 --> F2B --> G2
    G1 --> F2C --> G2
    G1 --> F2D --> G2
    G2 --> F3A --> G3
    G2 --> F3B --> G3
    G2 --> F3C --> G3
    G2 --> F3D --> G3
    G3 --> F4A --> G4
    G3 --> F4B --> G4
    G4 --> F5 --> G5
```

> **Caminho Crítico (determina a duração mínima do projeto):**
> `CI-01` → `EMP-01` → `EMP-02`/`CI-02` → `LING-01` → `LING-02` → `LING-03` → `LING-04` → `PAR-03` → `PAR-04` → `LING-07` → `TST-01`/`TST-03` → `REL-01` → `REL-02`.

## 2.2. Matriz de Fases, Paralelização entre Agentes e Marcos (Gates)

Regra de ouro para paralelização sem conflitos de merge: **nunca colocar dois agentes editando `interpreter.py` ou `parser.py` ao mesmo tempo na mesma subonda**. A tabela abaixo agrupa os itens por *ownership* disjunto de arquivos:

| Fase | Objetivo | Agente A (Caminho Crítico) | Agente B (Paralelo) | Agente C (Paralelo) | Marco de Saída (Gate) |
|---|---|---|---|---|---|
| **Fase 0** *(0,5–1 dia)* | Destravar CI na `main` | `CI-01` (lint + black + flake8) | *(Aguardar `CI-01` para evitar conflito de formatação)* | Solicitar decisão humana de `GOV-01` | **G0:** CI `test` + `lint` + `build` 100% verdes na `main` |
| **Fase 1** *(2–3 dias)* | Empacotamento limpo e governança | `EMP-01` (`src/` → `gurudev/`) → `EMP-02` + `EMP-03` → `CI-02` | `GOV-02` (arquivos novos em raiz e `.github/`) | Após `EMP-01`: `EMP-04` (limpeza raiz/`Makefile`) + `GOV-01` *(se aprovado)* | **G1:** `pip install dist/*.whl` funciona em `/tmp` *read-only*, `import gurudev` OK, sem `src` no wheel |
| **Fase 2** *(5–7 dias)* | Confiabilidade de runtime e fechamento de todos os 56 `xfail` | `LING-01` → `LING-02` → `LING-03` → `LING-04` (sequencial em `interpreter.py`) | `STD-01` (isolado em `nativas.py` + `erros.py`) → `TST-01` (parte 1: zerar xfails) | `PAR-01` (`lexer`) → após `LING-04`: `PAR-02` + `LING-05` | **G2:** `0 xfailed` em `test_fuzz_regressoes.py`; tipos/escopo/aridade/curto-circuito/escapes/indexação/`{}`/`subescritas` opt-in verdes |
| **Fase 3** *(6–8 dias)* | Completude de linguagem, stdlib e ergonomia CLI/REPL | `PAR-03` (0 conflitos LALR) → `PAR-04` (encadeamento) → `TST-02` | `STD-02` → `STD-03` (`nativas.py` + I/O) | `CLI-01` + `CLI-02` (`cli.py` + `repl.py`); após `PAR-03`: `LING-06` → `LING-07` | **G3:** `0` conflitos LALR, `0` exemplos pendentes, módulos multi-arquivo, herança, closures, I/O e CLI `argparse` verdes |
| **Fase 4** *(3–4 dias)* | Cobertura ≥ 85%, fuzzing final e documentação verificada | `TST-01` (rodada fuzzing pós-mudanças) + `TST-03` (cov ≥ 85%) + `CI-03` (multi-OS + Py 3.13) | `DOC-01` (`GETTING_STARTED.md` + `REFERENCIA_LINGUAGEM.md` + `test_docs_snippets.py`) | `DOC-02` (limpeza docs/links) + `DOC-03` (`SEGURANCA_RUNTIME.md`) | **G4:** Cobertura núcleo ≥ 85%, 0 crashes no fuzzing novo, CI multi-OS verde, 100% snippets/links da doc verdes |
| **Fase 5** *(1,5–2 dias)* | Versionamento e publicação | `REL-01` (SemVer único + `CHANGELOG.md`) → `REL-02` (workflow + TestPyPI → PyPI) | Revisão editorial opcional do `README.md` pelo fundador (PR separado) | — | **G5:** `pip install gurudev-core` via PyPI funciona em máquina limpa + GitHub Release publicada |

---

# 3. Estimativa Total de Esforço

## 3.1. Resumo por Camada

| Camada | Itens | Esforço Min (dias-eng) | Esforço Max (dias-eng) | Prioridade Dominante |
|---|---:|---:|---:|---|
| 1. Empacotamento (`EMP-01..04`) | 4 | 3,0 | 4,0 | P0 |
| 2. CI (`CI-01..03`) | 3 | 2,0 | 2,5 | P0 / P1 |
| 3. Linguagem (`LING-01..07`) | 7 | 11,5 | 15,5 | P0 / P1 |
| 4. Parser / Gramática (`PAR-01..04`) | 4 | 7,0 | 9,5 | P0 / P1 |
| 5. Testes / Fuzz (`TST-01..03`) | 3 | 3,5 | 4,5 | P0 / P1 |
| 6. Biblioteca Padrão (`STD-01..03`) | 3 | 4,0 | 5,5 | P0 / P1 |
| 7. CLI / REPL (`CLI-01..02`) | 2 | 2,0 | 2,5 | P1 |
| 8. Documentação (`DOC-01..03`) | 3 | 3,5 | 4,5 | P1 |
| 9. Licença / Governança (`GOV-01..02`) | 2 | 1,0 | 1,5 | P0 / P1 |
| 10. Release (`REL-01..02`) | 2 | 1,5 | 1,5 | P1 |
| **TOTAL (30 itens)** | **30** | **39,0** | **51,5** | — |

*(Nota: se `STD-01` + `LING-02` compartilharem utilitário `gurudev/erros.py` e `CI-01` já limpar parte de `tests/`, há ~1,5 dia de sinergia → faixa realista total de **37,5 a 51,5 dias-eng**).*

## 3.2. Resumo por Fase (Sequencial vs Paralelizado)

| Fase | Esforço Sequencial (dias-eng) | Calendário com 2–3 Agentes (dias úteis) | Acumulado (Agentes) |
|---|---:|---:|---:|
| Fase 0 — Destravar CI (`G0`) | 0,5 – 1,0 | 0,5 – 1,0 | 0,5 – 1,0 d |
| Fase 1 — Empacotamento & Governança (`G1`) | 4,5 – 6,0 | 2,5 – 3,5 | 3,0 – 4,5 d |
| Fase 2 — Runtime Confiável & 0 xfails (`G2`) | 10,0 – 14,0 | 5,5 – 7,5 | 8,5 – 12,0 d |
| Fase 3 — Completude de Linguagem, Stdlib & CLI (`G3`) | 13,5 – 18,0 | 6,0 – 8,0 | 14,5 – 20,0 d |
| Fase 4 — Cobertura, Fuzzing Final & Docs (`G4`) | 7,5 – 10,0 | 3,0 – 4,0 | 17,5 – 24,0 d |
| Fase 5 — Versionamento & Release PyPI (`G5`) | 1,5 – 2,5 | 1,0 – 2,0 | **18,5 – 26,0 d** |
| **TOTAL** | **37,5 – 51,5 dias-eng** | **18,5 – 26,0 dias úteis** | **~3,5 – 5 semanas** |

> **Ponto de verificação intermediário (Beta fechado no Gate G2):** com **~16 a 22 dias-eng** (8,5–12 dias úteis com 2–3 agentes), a GuruDev já terá CI 100% verde, pacote `gurudev` instalável limpo via wheel, `0` falhas de fuzzing, tipos/escopo/aridade/curto-circuito/indexação/`{}`/escapes/`nulo` corrigidos e subescritas seguras — suficiente para um **Beta 0.9** controlado antes mesmo de finalizar módulos/herança/release final.

---

# 4. O Que Fica Deliberadamente FORA do Escopo *Ready-to-Go* da Linguagem

Os itens abaixo pertencem à **Trilha B** de [`ROADMAP_READY_TO_GO.md`](ROADMAP_READY_TO_GO.md) ou a evoluções pós-v1.0. **Não devem bloquear a liberação v1.0 da linguagem**, pois possuem ciclo de pesquisa/produto independente e exigem justamente o núcleo sólido entregue pelas Fases 0–5:

1. **Tese Semântica e Validador Determinístico (`entidade`, `relacao`, `regra`, tri-estado `VALIDO`/`VIOLACAO`/`INDETERMINADO`):**
   - *Por que fica fora:* a própria documentação do repositório (`README.md`) declara maturidade distinta por camada (núcleo TRL 4 vs tese semântica TRL 3). Transformar regras declarativas e validação com evidência rastreável em construtos nativos exige desenho de linguagem próprio sobre o sistema de tipos (`LING-04`) e sobre pureza verificável.
2. **Verificação estática/runtime de `#sem: puro` (Bühler — Organon):**
   - *Por que fica fora:* hoje `AnotacaoSemantica` é apenas aceita sintaticamente. Enforçar pureza real (análise de efeitos colaterais transitivos, I/O, mutação de heap) pertence ao marco de regras verificáveis da Trilha B (`B-P0-1`), não ao pré-requisito mínimo de uma linguagem imperativa/OO geral.
3. **Evolução do `evidence_gate` MVP para motor regulatório completo:**
   - *Por que fica fora:* `evidence_gate` já opera como aplicação demonstrativa com 86 testes verdes sobre o núcleo atual; sua evolução para domínio regulatório com regras declarativas depende do validador semântico (`B-P0-2`/`B-P1-1`).
4. **Arquitetura Semiótica (signo, contexto, operadores entre semioses) e evolução matemática da GuruMatrix (R⁵/R⁶):**
   - *Por que fica fora:* camada declarada como TRL 2 (conceito formulado); substituir `_categorical_hash` por álgebra semântica verificável é agenda de P&D (`B-P2-1`).
5. **Vertical Quântica (`PiRoot-VQE`, `QuantumComparator`, `QuantumResult`) e correção completa do `CodeTranslator` em `alexandria/`:**
   - *Por que fica fora:* são verticais de pesquisa e biblioteca auxiliar; no plano *ready-to-go* apenas garantimos empacotamento íntegro (`EMP-02` com `alexandria/data/*.json` e extra `[alexandria]`) e separação de markers de teste (`TST-03`), sem bloquear v1.0 na reescrita do tradutor multi-linguagem.
6. **Tipos multimodais nativos (`Formula`, `Temporal`, `Imagem`, `Audio`, `Video`, `Tabela`, `Grafo`):**
   - *Por que fica fora:* implementar 7 runtimes multimodais completos é um ecossistema inteiro; para v1.0 basta documentar explicitamente seu status reservado em `DOC-01` e evitar comportamento silencioso enganoso.
7. **Execução paralela real (`paralelo { ... }`) e execução nativa de subescritas em 8 linguagens estrangeiras (`rust`, `javascript`, `c++`, `java`, `csharp`, `sql`, `r`, `wasm`):**
   - *Por que fica fora:* exige toolchains externos (rustc, node, gcc, javac, etc.) e modelo formal de concorrência/memória compartilhada — escopo pós-v1.0 (`A-P2-5`).
8. **VM de bytecode (`GVM` / `GuruByte`), compilador AOT e extensão VS Code / servidor LSP:**
   - *Por que fica fora:* otimizações de performance e ecossistema IDE (`A-P2-2`, `A-P2-3`) fazem sentido após congelar gramática, semântica e stdlib na v1.0.
9. **Alterações em `LICENSE`, `README.md` e documentos de tese/fundamentação (`docs/WHITEPAPER*.md`, `docs/FORMALIZACAO_MATEMATICA*.md`):**
   - *Por que fica fora:* governados por decisão editorial e jurídica exclusiva do criador/licenciador.
