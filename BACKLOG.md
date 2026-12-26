# Backlog

Itens anotados e **não iniciados**. Nada daqui começa sem decisão do autor. Os códigos remetem ao [plano de trabalho](docs/planejamento/PLANO_DE_TRABALHO.md).

## Rumo à versão 1.0

Feitos na 1.0 candidata (ver [lista de mudanças](CHANGELOG.md)): programas em vários arquivos (LING-07); arquivos, argumentos e código de saída (STD-03); guia de início e referência da linguagem conferidos pelos testes (DOC-01); GuruMatrix em módulo próprio; compilador, `.gurub` e GVM v0.1; teste diferencial; suíte em Linux, macOS e Windows; versão `1.2.0rc1`; README atualizado.

O que falta para a 1.0 final:

1. Trocar o formato do campo `license` em `pyproject.toml` (prazo em "Com prazo"). Esforço: 1 h.
2. Limites de segurança documentados num só lugar (DOC-03) e revisão dos demais documentos antigos (DOC-02): `docs/SINTAXE.md`, gramáticas e roadmap. Esforço: 10 h.
3. Isolamento no nível do sistema operacional para o Assistente (contêiner sem rede, usuário sem privilégio ou equivalente). Até lá, o serviço público não executa código. Esforço: a estimar.
4. Arquivos de governança (GOV-02) e publicação no PyPI (REL-02).
5. Defeitos conhecidos, abaixo, que o autor julgar impeditivos. Os de maior efeito no uso real: tratamento de erro no programa, saída de erro separada, divisão inteira e atribuição composta.

## Conceitos do WHITEPAPER fora desta versão

A [tabela de rastreabilidade](docs/RASTREABILIDADE.md) traz a situação de cada conceito, com arquivo, linha e teste. O que ficou parcial ou só documentado:

| Item | Situação hoje | Esforço |
|---|---|---|
| R1. Relações semânticas operacionais | Só rótulos do eixo j | 40 h + 40 h |
| R2. Casos NOM, GEN e LOC | Aceitos, sem efeito | 16 h |
| R3. `paralelo` de verdade | Executa em série | 60 h |
| R4. Compensação na GVM e tratamento de erro na linguagem | Só no interpretador; `COMPENSATE` reservado | 24 h + 30 h |
| R5. Interoperabilidade com outras linguagens | Só Python, com opção explícita | 40 h por linguagem |
| R6. Uso do eixo t | Só classificação | 24 h |
| R7. Tipos multimodais | Só documentados; o nome é recusado com erro | 24 h por tipo; 16 h para mídia |
| R8. Signo como entidade (axiomas de Peirce) | Só documentado | 80 h |
| R9. Vetor de significância | Hash dos rótulos; não mede significado | 8 h |
| R10. GVM além da v0.1 | Sem classes e sem `importar` | 40 h + 24 h |

As propostas estão no mesmo documento. As horas são estimativas sem medição anterior.

## Defeitos conhecidos

- Tipos compostos, como `Int[]` e `Array<Int>`, são aceitos sem verificação.
- `constante` protege o nome: outro nome para a mesma lista ainda a altera. Atributo de classe não aceita `constante`.
- `indice()` de lista dá erro quando o valor não está nela, enquanto `indice()` de texto devolve -1.
- Método de uma instância não pode ser usado como valor (`a.mapear(c.metodo)`), nem classe (`a.mapear(Classe)`). Chamar direto o resultado de uma chamada (`f()()`) não é aceito pela gramática.
- No uso embutido, a recursão vai até o limite do Python do hospedeiro (100 por padrão). Só `gurudev run` e `gurudev.pilha.executar_com_pilha` reservam pilha para mais.
- Tipo de função sem palavra de caso (`Int f(Int a) { }`) não é aceito pela gramática; com `NOM` ou com `funcao ... -> Int`, sim.
- Lista de classe de módulo como tipo (`geo.Ponto[] lista`) não é aceita.
- Não há tratamento de erro no programa (tentar/capturar), saída de erro separada (`stderr`) nem leitura da entrada até o fim.
- Faltas contornadas nos programas de `examples/uso_geral/`: divisão inteira (`piso(a / b)`), atribuição composta (`+=`), formatação de número com casas fixas e teste de texto numérico.
- No modo interativo, `senao` em linha separada, comentário `/*` em várias linhas e blocos `[bloco]` não funcionam.
- `examples/quantum_demo.guru` não declara o paradigma quântico e, por isso, não aciona a parte quântica (TST-02).
- Nove programas saíram de `tests/fuzz_regressoes/conformidade.json` e podem voltar como testes de erro esperado.

- Valor de módulo alcançado por outro nome (`Array l = m.lista; l.adicionar(1);`) ainda é alterado: a proteção é do nome do módulo, como em `constante`.
- `importar` dentro de função que nunca é chamada só é acusado por `gurudev check`; em `gurudev run`, o erro aparece quando a linha é executada.
- GVM v0.1 não executa classes, `super`, `importar`, compensação, `paralelo`, subescritas, `em`, bloco plástico nem modulação: o compilador recusa. O projeto em vários arquivos de `examples/uso_geral/estoque/` só roda no interpretador.
- `gurudev executar` não calcula o vetor de significância nem o registro hermenêutico (`gurudev run --significancia`).
- No Windows, dois testes continuam pulados por serem próprios de POSIX: permissão de pasta e comparação com o executor de fork. As regressões de fuzzing rodam lá por `fuzz/executor_portatil.py`. O fuzzing em massa ainda exige Linux ou macOS.
- O `SHA-256` do `.gurub` não é assinatura: não há chave nem verificação de autoria.
- A AST ainda preenche `gm_tempo="compilacao"` e `gm_paradigma="imperativo"` quando a sobrescrita não os declara (testes antigos fixam isso). A GuruMatrix ignora esses padrões e lê só o que foi declarado.

## Com prazo

- **Até 18/02/2027:** trocar o formato do campo `license` em `pyproject.toml`. O setuptools avisa que deixará de aceitar o formato atual, e a geração do pacote falharia.

## Decisões do autor

- Operador próprio para divisão inteira.

## Sem prioridade

- Ambiguidades da gramática (PAR-03), comandos extras da CLI (CLI-01), conforto do modo interativo (CLI-02), testes da Alexandria (TST-03) e desempenho.
- O roteiro R07 do benchmark V1 mede a falta do encadeamento, que agora existe.
- Trilha semântica: entidade, relação, regra e validador (Trilha B do [roadmap](docs/planejamento/ROADMAP_READY_TO_GO.md)).
