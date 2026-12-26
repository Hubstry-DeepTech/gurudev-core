# Backlog

Itens anotados e **não iniciados**. Nada daqui começa sem decisão do autor. Os códigos remetem ao [plano de trabalho](docs/planejamento/PLANO_DE_TRABALHO.md).

## Rumo à versão 1.0

Feitos na 1.0 candidata (ver [lista de mudanças](CHANGELOG.md)): programas em vários arquivos (LING-07) e arquivos, argumentos e código de saída (STD-03).

1. Guia de uso conferido pelos testes (DOC-01), documentos e links desatualizados (DOC-02), limites de segurança (DOC-03)
2. Arquivos de governança (GOV-02) e publicação no PyPI (REL-02)

## Defeitos conhecidos

- Tipos compostos, como `Int[]` e `Array<Int>`, são aceitos sem verificação.
- `constante` protege o nome: outro nome para a mesma lista ainda a altera. Atributo de classe não aceita `constante`.
- Método de uma instância não pode ser usado como valor (`a.mapear(c.metodo)`), nem classe (`a.mapear(Classe)`). Chamar direto o resultado de uma chamada (`f()()`) não é aceito pela gramática.
- No uso embutido, a recursão vai até o limite do Python do hospedeiro (100 por padrão). Só `gurudev run` e `gurudev.pilha.executar_com_pilha` reservam pilha para mais.
- Tipo de função sem palavra de caso (`Int f(Int a) { }`) não é aceito pela gramática; com `NOM` ou com `funcao ... -> Int`, sim.
- Lista de classe de módulo como tipo (`geo.Ponto[] lista`) não é aceita.
- Não há tratamento de erro no programa (tentar/capturar), saída de erro separada (`stderr`) nem leitura da entrada até o fim.
- Faltas contornadas nos programas de `examples/uso_geral/`: divisão inteira (`piso(a / b)`), atribuição composta (`+=`), formatação de número com casas fixas e teste de texto numérico.
- No modo interativo, `senao` em linha separada, comentário `/*` em várias linhas e blocos `[bloco]` não funcionam.
- `examples/quantum_demo.guru` não declara o paradigma quântico e, por isso, não aciona a parte quântica (TST-02).
- Nove programas saíram de `tests/fuzz_regressoes/conformidade.json` e podem voltar como testes de erro esperado.

- `examples/ontologico.guru` e o caso `4a23a461057da314` do corpus de conformidade declaram `nivel="basico"`, que não pertence ao eixo k. `gurudev check` aponta; `gurudev run` só avisa.
- A AST ainda preenche `gm_tempo="compilacao"` e `gm_paradigma="imperativo"` quando a sobrescrita não os declara (testes antigos fixam isso). A GuruMatrix ignora esses padrões e lê só o que foi declarado.

## Com prazo

- **Até 18/02/2027:** trocar o formato do campo `license` em `pyproject.toml`. O setuptools avisa que deixará de aceitar o formato atual, e a geração do pacote falharia.

## Decisões do autor

- Operador próprio para divisão inteira.

## Sem prioridade

- Ambiguidades da gramática (PAR-03), comandos extras da CLI (CLI-01), conforto do modo interativo (CLI-02), testes da Alexandria (TST-03) e desempenho.
- O roteiro R07 do benchmark V1 mede a falta do encadeamento, que agora existe.
- Trilha semântica: entidade, relação, regra e validador (Trilha B do [roadmap](docs/planejamento/ROADMAP_READY_TO_GO.md)).
