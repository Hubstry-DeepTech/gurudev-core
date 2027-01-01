# Backlog

Itens anotados e **não iniciados**. Nada daqui começa sem decisão do autor. Os códigos remetem ao [plano de trabalho](docs/planejamento/PLANO_DE_TRABALHO.md).

## Depois da 1.2.0

Feitos até a 1.2.0 (ver [lista de mudanças](CHANGELOG.md)): programas em vários arquivos (LING-07); arquivos, argumentos e código de saída (STD-03); guia de início e referência da linguagem conferidos pelos testes (DOC-01); GuruMatrix em módulo próprio; compilador, `.gurub` e GVM v0.1; teste diferencial; suíte em Linux, macOS e Windows; campo `license` no formato novo; limites de segurança reunidos na referência (DOC-03); `docs/SINTAXE.md` conferido por teste; versão `1.2.0`; README atualizado.

O que fica para depois:

1. Revisão dos demais documentos antigos (DOC-02): gramáticas, `docs/BIBLIOTECA_PADRAO.md`, `docs/EXEMPLOS_VALIDACAO.md`, `docs/ARQUITETURA_NAMESPACES.md` e roadmap. Esforço: a reestimar; as 10 h anteriores incluíam o que foi feito na 1.2.0.
2. Isolamento no nível do sistema operacional para o Assistente (contêiner sem rede, usuário sem privilégio ou equivalente). Até lá, o serviço público não executa código. Esforço: a estimar.
3. Arquivos de governança (GOV-02) e publicação no PyPI (REL-02).
4. Defeitos conhecidos, abaixo, que o autor julgar impeditivos. Os que mais pesavam no uso real entraram na 1.2.0: tratamento de erro no programa (`tentar`/`capturar`), atribuição composta (`+=`, `-=`, `*=`, `/=`), divisão inteira (`div_inteira`), saída de erro (`escrever_erro`), leitura da entrada até o fim (`ler_entrada_toda`), número com casas fixas (`formatar_numero`) e teste de texto numérico (`eh_numero`).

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
- `ler_entrada()` aceita byte inválido em UTF-8 sem acusar erro, quando o Python abre a entrada com `surrogateescape` (o comum em Linux); `ler_entrada_toda()` recusa.
- Não há leitura da entrada em bytes nem escolha de codificação: `ler_entrada_toda()` usa a codificação da entrada padrão do Python e, no Windows, recebe `\r\n` como `\n`.
- `formatar_numero` não tem separador de milhar nem vírgula decimal, e `eh_numero` não informa se o texto é inteiro ou decimal.
- Os programas de `examples/` fora de `uso_geral/` não usam as construções e funções da 1.2.0.
- No modo interativo, `senao` e `capturar` em linha separada, comentário `/*` em várias linhas e blocos `[bloco]` não funcionam.
- `examples/quantum_demo.guru` não declara o paradigma quântico e, por isso, não aciona a parte quântica (TST-02).
- Nove programas saíram de `tests/fuzz_regressoes/conformidade.json` e podem voltar como testes de erro esperado.

- Valor de módulo alcançado por outro nome (`Array l = m.lista; l.adicionar(1);`) ainda é alterado: a proteção é do nome do módulo, como em `constante`.
- `importar` dentro de função que nunca é chamada só é acusado por `gurudev check`; em `gurudev run`, o erro aparece quando a linha é executada.
- GVM v0.1 não executa classes, `super`, `importar`, `tentar`/`capturar`, compensação, `paralelo`, subescritas nem `em`: o compilador recusa. O projeto em vários arquivos de `examples/uso_geral/estoque/` só roda no interpretador.
- Bloco plástico e modulação existem na árvore (`ast_nodes.py`), no interpretador e na recusa do compilador, mas a gramática não tem sintaxe para eles: é código que nenhum programa alcança.
- O compilador recusa sem a linha o programa grande demais para o formato: mais de 20000 blocos, mais de 100000 constantes, mais de 2000000 de instruções no programa ou de 500000 num bloco, mais de 256 para-cada aninhados, expressão aninhada demais ou `.gurub` acima de 16 MiB. As demais recusas trazem a linha.
- Número inteiro com mais de cerca de 4300 algarismos escrito no código do programa derruba `gurudev run`, `gurudev check` e `gurudev compilar` com rastro do Python (`ValueError` no analisador léxico), em vez de erro da linguagem.
- `em python { ... }` executa o corpo como código GuruDev, e não como Python; `em` com outra linguagem é erro.
- Subescrita Python sem `--allow-python-subescrita` é ignorada sem erro e sem aviso; o programa segue e pode falhar adiante, por variável que a subescrita criaria.
- `gurudev run` não tem limite de tempo, de memória nem de passos; só `gurudev executar` tem `--max-passos`. `--sem-arquivos` não impede `importar`, e `--raiz-arquivos` confere a pasta antes de abrir o arquivo, em dois passos separados. O limite de 64 MiB de `ler_arquivo()` também é conferido antes da abertura, e não durante a leitura.
- `gurudev executar` não calcula o vetor de significância nem o registro hermenêutico (`gurudev run --significancia`).
- No Windows, dois testes continuam pulados por serem próprios de POSIX: permissão de pasta e comparação com o executor de fork. As regressões de fuzzing rodam lá por `fuzz/executor_portatil.py`. O fuzzing em massa ainda exige Linux ou macOS.
- O `SHA-256` do `.gurub` não é assinatura: não há chave nem verificação de autoria.
- O gerador de programas do fuzzing (`fuzz/gramatica.py`) não gera `tentar`/`capturar` nem atribuição composta.
- Os documentos antigos de gramática (`docs/GRAMMAR_V1_0_0_ALPHA.md`, `docs/GRAMATICA_EBNF_GURUDEV.md`) não descrevem `tentar`/`capturar` nem a atribuição composta. As fontes conferidas por teste são `docs/REFERENCIA_LINGUAGEM.md`, `docs/GUIA_INICIO.md` e `docs/SINTAXE.md`.
- `docs/BIBLIOTECA_PADRAO.md`, `docs/EXEMPLOS_VALIDACAO.md` e `docs/ARQUITETURA_NAMESPACES.md` (e as versões em inglês) ainda mostram `VOC.ler()`, `NOM.versao()`, `Math` e `Texto`, que não existem, e dizem que nomes como `escrever` são reservados. `docs/BIBLIOTECA_PADRAO.md` traz ainda comandos de shell colados por engano, com uma cópia do texto antigo de `docs/SINTAXE.md`. Os três entram na base do Assistente.
- A Licença GuruDev 1.0 ainda não teve revisão jurídica. O contrato comercial que ela menciona também não está escrito.
- Falta um acordo de contribuição (CLA, Contributor License Agreement, autorização escrita do contribuidor). A cláusula 6 da licença exige essa autorização. Ele deve tratar de exploração comercial, sublicenciamento, relicenciamento e legitimidade do contribuinte para conceder esses direitos. Até ele existir, nenhuma contribuição externa de código deve ser incorporada sem autorização escrita própria.
- Falta interpretação jurídica definitiva sobre o material publicado sob a licença anterior, que previa conversão em 2029, e sobre a transição para a Licença GuruDev 1.0. A cláusula 11 declara que a licença nova é autônoma, mas isso não decide o alcance das cláusulas 7 e 8 da licença anterior.
- O pacote de código-fonte (sdist) não leva `examples/` nem `docs/`.
- A AST ainda preenche `gm_tempo="compilacao"` e `gm_paradigma="imperativo"` quando a sobrescrita não os declara (testes antigos fixam isso). A GuruMatrix ignora esses padrões e lê só o que foi declarado.

## Com prazo

Nenhum item com prazo no momento.

## Sem prioridade

- Ambiguidades da gramática (PAR-03), comandos extras da CLI (CLI-01), conforto do modo interativo (CLI-02), testes da Alexandria (TST-03) e desempenho.
- O roteiro R07 do benchmark V1 mede a falta do encadeamento, que agora existe.
- Trilha semântica: entidade, relação, regra e validador (Trilha B do [roadmap](docs/planejamento/ROADMAP_READY_TO_GO.md)).
