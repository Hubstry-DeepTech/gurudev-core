# Backlog

Itens anotados e **não iniciados**. Nada daqui começa sem decisão do autor. Os códigos remetem ao [plano de trabalho](docs/planejamento/PLANO_DE_TRABALHO.md).

## Rumo à versão 1.0

1. Herança e interfaces: `extends`, `implements` (LING-07)
2. Programas em vários arquivos (LING-07) e funções como valor em `mapear()` e `filtrar()` (LING-06)
3. Ler e gravar arquivos, argumentos e código de saída (STD-03); `para_json()` de instâncias, `teto` e `piso` (STD-02)
4. Guia de uso conferido pelos testes (DOC-01), documentos e links desatualizados (DOC-02), limites de segurança (DOC-03)
5. Arquivos de governança (GOV-02) e publicação no PyPI (REL-02)

## Defeitos conhecidos

- `escrever([verdadeiro, nulo])` mostra `[True, None]`.
- `[1].contem(verdadeiro)` responde `verdadeiro`.
- A checagem de tipo procura a classe no lugar de quem chama; só afeta classe declarada dentro de função ou com nome repetido.
- Tipo de classe inexistente é aceito: `Fantasma f = 5;`.
- `constante` protege o nome: outro nome para a mesma lista ainda a altera. Atributo de classe não aceita `constante`.
- A recursão para em 98 níveis. Aumentar exige reduzir o uso de pilha do interpretador.
- No modo interativo, `senao` em linha separada, comentário `/*` em várias linhas e blocos `[bloco]` não funcionam.
- `examples/quantum_demo.guru` não declara o paradigma quântico e, por isso, não aciona a parte quântica (TST-02).
- Nove programas saíram de `tests/fuzz_regressoes/conformidade.json` e podem voltar como testes de erro esperado.

## Com prazo

- **Até 18/02/2027:** trocar o formato do campo `license` em `pyproject.toml`. O setuptools avisa que deixará de aceitar o formato atual, e a geração do pacote falharia.

## Decisões do autor

- Operador próprio para divisão inteira.

## Sem prioridade

- Ambiguidades da gramática (PAR-03), comandos extras da CLI (CLI-01), conforto do modo interativo (CLI-02), testes da Alexandria (TST-03) e desempenho.
- O roteiro R07 do benchmark V1 mede a falta do encadeamento, que agora existe.
- Trilha semântica: entidade, relação, regra e validador (Trilha B do [roadmap](docs/planejamento/ROADMAP_READY_TO_GO.md)).
