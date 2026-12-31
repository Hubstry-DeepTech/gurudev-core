# Backlog

Itens anotados e **não iniciados**. Nada daqui começa sem decisão do autor. Os códigos remetem ao [plano de trabalho](docs/planejamento/PLANO_DE_TRABALHO.md).

## Rumo à versão 1.0

Feitos na 1.0 candidata (ver [lista de mudanças](CHANGELOG.md)): programas em vários arquivos (LING-07); arquivos, argumentos e código de saída (STD-03); guia de início e referência da linguagem conferidos pelos testes (DOC-01); GuruMatrix em módulo próprio; compilador, `.gurub` e GVM v0.1; teste diferencial; suíte em Linux, macOS e Windows; versão `1.2.0rc1`; README atualizado.

O que falta para a 1.0 final:

1. Trocar o formato do campo `license` em `pyproject.toml` (prazo em "Com prazo"). Esforço: 1 h.
2. Limites de segurança documentados num só lugar (DOC-03) e revisão dos demais documentos antigos (DOC-02): `docs/SINTAXE.md`, gramáticas e roadmap. Esforço: 10 h.
3. Isolamento no nível do sistema operacional para o Assistente (contêiner sem rede, usuário sem privilégio ou equivalente). Até lá, o serviço público não executa código. Esforço: a estimar.
4. Arquivos de governança (GOV-02) e publicação no PyPI (REL-02).
5. Defeitos conhecidos, abaixo, que o autor julgar impeditivos. Os que mais pesavam no uso real entraram na 1.2.0: tratamento de erro no programa (`tentar`/`capturar`), atribuição composta (`+=`, `-=`, `*=`, `/=`), divisão inteira (`div_inteira`), saída de erro (`escrever_erro`), leitura da entrada até o fim (`ler_entrada_toda`), número com casas fixas (`formatar_numero`) e teste de texto numérico (`eh_numero`).

## Conceitos do WHITEPAPER fora desta versão

A [tabela de rastreabilidade](docs/RASTREABILIDADE.md) traz a situação de cada conceito, com arquivo, linha e teste. O que ficou parcial ou só documentado:

| Item | Situação hoje | Esforço |
|---|---|---|
| R1. Relações semânticas operacionais | Só rótulos do eixo j | 40 h + 40 h |
| R2. Casos NOM, GEN e LOC | Aceitos, sem efeito | 16 h |
| R3. `paralelo` de verdade | Executa em série | 60 h |
| R4. Compensação e `tentar` na GVM | Só no interpretador; `COMPENSATE` reservado | 24 h; `tentar` sem estimativa |
| R5. Interoperabilidade com outras linguagens | Só Python, com opção explícita | 40 h por linguagem |
| R6. Uso do eixo t | Só classificação | 24 h |
| R7. Tipos multimodais | Só documentados; o nome é recusado com erro | 24 h por tipo; 16 h para mídia |
| R8. Signo como entidade (axiomas de Peirce) | Só documentado | 80 h |
| R9. Vetor de significância | Hash dos rótulos; não mede significado | 8 h |
| R10. GVM além da v0.1 | Sem classes, sem `importar` e sem `tentar` | 40 h + 24 h |

As propostas estão no mesmo documento. As horas são estimativas sem medição anterior.

## Defeitos conhecidos

- Tipos compostos, como `Int[]` e `Array<Int>`, são aceitos sem verificação.
- `constante` protege o nome: outro nome para a mesma lista ainda a altera. Atributo de classe não aceita `constante`.
- `indice()` de lista dá erro quando o valor não está nela, enquanto `indice()` de texto devolve -1.
- Método de uma instância não pode ser usado como valor (`a.mapear(c.metodo)`), nem classe (`a.mapear(Classe)`). Chamar direto o resultado de uma chamada (`f()()`) não é aceito pela gramática.
- No uso embutido, a recursão vai até o limite do Python do hospedeiro (100 por padrão). Só `gurudev run` e `gurudev.pilha.executar_com_pilha` reservam pilha para mais.
- Tipo de função sem palavra de caso (`Int f(Int a) { }`) não é aceito pela gramática; com `NOM` ou com `funcao ... -> Int`, sim.
- Lista de classe de módulo como tipo (`geo.Ponto[] lista`) não é aceita.
- `tentar`/`capturar` não tem `finalmente`, e o programa não cria erro próprio. O estouro de recursão não é capturável. Capturar não desfaz o que já foi alterado.
- A compensação de bloco captura qualquer exceção do Python, inclusive defeito interno do interpretador e pilha esgotada; `tentar` captura só erro da linguagem. As duas regras deveriam ser a mesma.
- Conta com número inteiro gigante (acima de cerca de 300 algarismos) misturada a `/` ou a `Float`, e juntar texto a inteiro com mais de 4300 algarismos, dão "erro interno do interpretador" em vez de erro da linguagem; por isso, `capturar` não os captura.
- Dentro dos blocos de compensação, o analisador léxico não reconhece `==`, `!=`, `<`, `>`, `<=`, `>=`, `&&`, `||`, `%`, `!`, `->` nem comentário `/* */`.
- Parte das mensagens de erro traz `(linha N)` no texto e parte não. `erro.mensagem`, em `capturar`, herda a diferença; `erro.linha` é sempre o número.
- A linha de comando escreve o erro de execução na saída padrão, não na saída de erro.
- Erro de sintaxe em `nome { ... }` (palavra errada antes de chave, ou `tentar` sem `capturar`) aponta o símbolo que vem depois do bloco, e não a palavra.
- Atribuição composta: não existem `%=` nem `++`; não aceita prefixo de caso (`ACU.x += 1`); no terceiro campo do `para` só vale para variável simples, como `=`.
- As funções nativas anteriores à 1.2.0 ainda apresentam falha interna do Python (`TypeError`, `ValueError`) como `argumento invalido`, que `capturar` captura. Só `div_inteira`, `formatar_numero`, `eh_numero`, `escrever_erro` e `ler_entrada_toda` deixam o defeito interno passar sem captura.
- Na GVM, defeito interno numa função nativa vira o erro da linguagem `falha interna da maquina virtual`; no interpretador, segue como exceção do Python.
- `ler_entrada()` sem entrada padrão no processo dá erro interno, e não erro da linguagem; `ler_entrada_toda()` devolve texto vazio.
- A ordem entre a saída padrão e a saída de erro não é garantida quando as duas vão para o mesmo destino: `escrever_erro` não esvazia a saída padrão antes de escrever.
- Não há leitura da entrada em bytes nem escolha de codificação: `ler_entrada_toda()` usa a codificação da entrada padrão do Python e, no Windows, recebe `\r\n` como `\n`.
- `formatar_numero` não tem separador de milhar nem vírgula decimal, e `eh_numero` não informa se o texto é inteiro ou decimal.
- Os programas de `examples/` fora de `uso_geral/` não usam as construções e funções da 1.2.0.
- No modo interativo, `senao` e `capturar` em linha separada, comentário `/*` em várias linhas e blocos `[bloco]` não funcionam.
- `examples/quantum_demo.guru` não declara o paradigma quântico e, por isso, não aciona a parte quântica (TST-02).
- Nove programas saíram de `tests/fuzz_regressoes/conformidade.json` e podem voltar como testes de erro esperado.

- Valor de módulo alcançado por outro nome (`Array l = m.lista; l.adicionar(1);`) ainda é alterado: a proteção é do nome do módulo, como em `constante`.
- `importar` dentro de função que nunca é chamada só é acusado por `gurudev check`; em `gurudev run`, o erro aparece quando a linha é executada.
- GVM v0.1 não executa classes, `super`, `importar`, `tentar`/`capturar`, compensação, `paralelo`, subescritas, `em`, bloco plástico nem modulação: o compilador recusa. O projeto em vários arquivos de `examples/uso_geral/estoque/` só roda no interpretador.
- `gurudev executar` não calcula o vetor de significância nem o registro hermenêutico (`gurudev run --significancia`).
- No Windows, dois testes continuam pulados por serem próprios de POSIX: permissão de pasta e comparação com o executor de fork. As regressões de fuzzing rodam lá por `fuzz/executor_portatil.py`. O fuzzing em massa ainda exige Linux ou macOS.
- O `SHA-256` do `.gurub` não é assinatura: não há chave nem verificação de autoria.
- O gerador de programas do fuzzing (`fuzz/gramatica.py`) não gera `tentar`/`capturar` nem atribuição composta.
- Os documentos antigos de gramática e sintaxe (`docs/SINTAXE.md`, `docs/GRAMMAR_V1_0_0_ALPHA.md`, `docs/GRAMATICA_EBNF_GURUDEV.md`) não descrevem `tentar`/`capturar` nem a atribuição composta. A fonte conferida por teste é `docs/REFERENCIA_LINGUAGEM.md`.
- O pacote de código-fonte (sdist) não leva `examples/` nem `docs/`.
- A AST ainda preenche `gm_tempo="compilacao"` e `gm_paradigma="imperativo"` quando a sobrescrita não os declara (testes antigos fixam isso). A GuruMatrix ignora esses padrões e lê só o que foi declarado.

## Com prazo

- **Até 18/02/2027:** trocar o formato do campo `license` em `pyproject.toml`. O setuptools avisa que deixará de aceitar o formato atual, e a geração do pacote falharia.

## Sem prioridade

- Ambiguidades da gramática (PAR-03), comandos extras da CLI (CLI-01), conforto do modo interativo (CLI-02), testes da Alexandria (TST-03) e desempenho.
- O roteiro R07 do benchmark V1 mede a falta do encadeamento, que agora existe.
- Trilha semântica: entidade, relação, regra e validador (Trilha B do [roadmap](docs/planejamento/ROADMAP_READY_TO_GO.md)).
