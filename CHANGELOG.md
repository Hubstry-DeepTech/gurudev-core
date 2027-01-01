# Lista de mudanças

A versão é definida em `pyproject.toml`.

## 1.2.0

A GVM v0.1 e o formato GuruByte (`.gurub`) continuam com numeração própria.

### Atenção: o que muda em programas existentes

- Programas que funcionam continuam com o mesmo resultado. `tentar`, `capturar` e `erro` seguem válidos como nomes de variável e de função: `tentar` e `capturar` só têm papel especial na instrução `tentar { ... } capturar (nome) { ... }`.
- Os pares `+=`, `-=`, `*=` e `/=` passam a ser um símbolo só. Nenhum programa válido os continha fora de texto e de comentário.
- Em programa com erro de sintaxe do tipo `nome { ... }`, a mensagem pode apontar outro símbolo. O programa continua recusado.
- **Nomes de função novos:** `div_inteira`, `escrever_erro`, `ler_entrada_toda`, `formatar_numero` e `eh_numero` passam a ser funções nativas. Função ou variável do programa com um desses nomes continua valendo, com o mesmo resultado. Só muda o programa que chamava um desses nomes sem defini-lo, que antes terminava em erro.

### Novidades

- **`tentar { ... } capturar (erro) { ... }`** trata erros dentro do programa. A variável do `capturar` é um `Object` com `mensagem`, `linha` e `arquivo`. Captura só erro da linguagem: não captura `sair()`, `retorna`, `quebra`, `continua`, estouro de recursão nem defeito interno do interpretador. Capturar não desfaz o que já foi alterado antes do erro. O `tentar` mais interno trata primeiro; erro dentro do `capturar` sobe para o `tentar` de fora e, depois, para a compensação do bloco, que não mudou.
- **`mapear()` e `filtrar()`:** defeito interno do interpretador dentro da função recebida deixa de ser apresentado como `argumento invalido` ou `valor grande demais`, e `capturar` não o captura. Erro da linguagem dentro dela continua igual.
- **Atribuição composta:** `+=`, `-=`, `*=` e `/=` em variável, item de lista, chave de objeto e atributo (`total += 1; notas[i] += 1; conta.saldo -= 5; this.total *= 2;`). O alvo é avaliado uma só vez. Em variável, equivale exatamente a `x = x + valor`. Como `/` devolve `Float`, `x /= 2` com `x` declarado `Int` é erro de tipo.
- **GVM:** a atribuição composta é compilada com as instruções que já existiam, sem opcode novo e sem mudança no formato `.gurub`. `tentar`/`capturar` não é executado pela GVM v0.1: `gurudev compilar` recusa e informa a linha.
- **`div_inteira(a, b)`:** divisão inteira de dois `Int`, arredondada para baixo (`div_inteira(-7, 3)` é `-3`). A conta não passa por `Float` e é exata para qualquer tamanho: `div_inteira(90071992547409930, 10)` é `9007199254740993`, onde `piso(a / b)` dá `9007199254740992`. Recusa `Float` e `Bool`; divisão por zero é erro.
- **`formatar_numero(n, casas)`:** texto com casas decimais fixas, de 0 a 20. `Float` segue o arredondamento do `.2f` do Python (`2.675` vira `"2.67"`), e por isso a função não serve para cálculo contábil. `Int` é escrito exato.
- **`eh_numero(texto)`:** teste de texto numérico. Aceita sinal opcional, algarismos de 0 a 9 e ponto com algarismos dos dois lados. Tudo o que aceita é aceito por `converter_float`. Não aceita espaços, vírgula decimal nem notação com expoente.
- **`escrever_erro(...)`:** escreve na saída de erro, com a mesma formatação de `escrever`. Quando as duas saídas vão para o mesmo destino, a ordem do programa é mantida.
- **`ler_entrada_toda()`:** devolve o que resta da entrada padrão. No fim da entrada, devolve texto vazio. O limite é de 64 MiB; acima disso, ou com byte inválido na codificação da entrada, erro da linguagem.
- As cinco funções dão o mesmo resultado no interpretador e na GVM. Os erros delas são erros da linguagem, capturáveis por `tentar`/`capturar`; defeito interno dentro delas não é capturado.

### Licença

- Esta versão é disponibilizada sob a **Licença GuruDev 1.0** (`LICENSE`, com tradução informativa em `LICENSE_EN`), que se aplica às cópias e versões oferecidas sob seus termos. O uso não comercial continua permitido, e o comercial depende de contrato escrito. Não há conversão automática para outra licença.
- As versões anteriores, e o material publicado no repositório antes da nova licença, seguem as licenças com que foram publicados. Nenhum direito já concedido é revogado.

### Pacote

- A versão em `pyproject.toml` passa a `1.2.0`. O classificador continua `Development Status :: 4 - Beta`.
- A licença é declarada no formato novo: `license = "LicenseRef-Hubstry-GuruDev"` (licença própria; vale o texto de `LICENSE`) e `license-files = ["LICENSE", "LICENSE_EN"]`, com `setuptools>=77.0.3`. Os dois arquivos entram no wheel e no pacote de código-fonte. O aviso de formato antigo do setuptools deixa de aparecer.

### Documentação

- `docs/SINTAXE.md` e `docs/SINTAXE_EN.md` foram reescritos a partir do que o código faz. Saíram `VOC.ler()`, `Math.abs()`, `Texto.tamanho()`, `func` e `var`, que não existem, e a afirmação de que `escrever` e `Math` são nomes reservados. Os exemplos novos são executados por `tests/test_documentos.py`.
- A referência ganhou a seção [Limites de segurança](docs/REFERENCIA_LINGUAGEM.md#limites-de-segurança), conferida no código: o interpretador não isola o programa do computador; que arquivos o programa alcança em cada forma de execução; o que a subescrita Python permite; e os limites de tamanho.
- `#sem:` está descrito como é: só anotação, sem verificação e sem garantia de pureza.
- A referência, o guia, o README e o documento da GVM dizem que o interpretador é o runtime completo e que a GVM executa um subconjunto, com a lista do que o compilador recusa.
- Os documentos deixam de chamar a versão de candidata.
- `README.md`, `README_EN.md` e os dois READMEs da Alexandria separam o que a versão faz do que é objetivo do projeto, com os números conferidos no repositório. A licença passa a ser identificada como própria da Hubstry.
- `README.md` e `README_EN.md` ganharam a seção sobre a origem da GuruDev e a tradição brasileira de linguagens de programação, com fontes oficiais.
- A referência precisa quatro limites: o tamanho em `ler_arquivo()` é verificado antes da abertura; o de algarismos é do Python e configurável; há também 500000 instruções por bloco na GVM; e o limite por linha do `.gurub` é em caracteres.

### Exemplos

- Em `examples/uso_geral/`: `piso(a / b)` deu lugar a `div_inteira`; os formatadores `dinheiro` e `reais` passaram a usar `formatar_numero`, mantendo o arredondamento para centavos que já faziam; e 30 atribuições do tipo `x = x + valor` viraram atribuição composta. A saída é a mesma, byte a byte. As funções de teste de dígitos dos exemplos não mudaram.

### Testes

- `tests/test_tentar_capturar.py`, `tests/test_atribuicao_composta.py` e `tests/test_gramatica.py`. O último fixa o teto de conflitos da gramática (157 shift/reduce e 43 reduce/reduce), que não aumentou.
- O teste diferencial e os testes dos documentos aceitam `tentar/capturar` como motivo conhecido de recusa pela GVM.
- `tests/test_biblioteca_1_2_0.py` roda cada caso das cinco funções no interpretador e na GVM e exige o mesmo resultado. `tests/test_contratos_biblioteca.py` ganhou um contrato por função.
- O comparador diferencial (`diferencial/comparar.py`) passou a comparar também a saída de erro e aceita texto de entrada padrão por caso.
- Nos testes dos documentos, os comandos de console aceitam `< arquivo` e `2> arquivo`, e rodam sem entrada padrão quando não há `<`.
- No Assistente, testes novos conferem que a saída de erro tem os mesmos limites da saída padrão e que `ler_entrada_toda()` não deixa o programa esperando.
- `tests/test_documentos.py` passa a executar também os exemplos de `docs/SINTAXE.md` e de `docs/SINTAXE_EN.md`, e confere que a versão em inglês traz os mesmos programas e comandos.

## 1.2.0rc1 — candidata a lançamento

Ainda não publicada em repositório de pacotes. A GVM v0.1 e o formato GuruByte (`.gurub`) têm numeração própria: mudar a versão da linguagem não muda a deles.

### Atenção: o que muda em programas existentes

- **Opções antes do arquivo.** `gurudev run arquivo.guru --allow-python-subescrita` não liga mais a opção; escreva `gurudev run --allow-python-subescrita arquivo.guru`. O que vem depois do arquivo chega ao programa por `args()`.
- **"Quantum Results" saiu da saída padrão.** Só aparece com `--significancia`.
- **Valor fora dos eixos da GuruMatrix é erro.** `nivel="basico"` deixa de ser aceito; use `nivel="literal"`.
- **Nomes de função novos:** `args`, `sair`, `ler_arquivo`, `escrever_arquivo`, `anexar_arquivo`, `arquivo_existe`, `teto` e `piso` passam a ser funções nativas.
- **Classe mãe, interface ou tipo inexistente é erro.** Antes, o nome era ignorado.
- **Atributo herdado não pode ser redeclarado com outro tipo.**
- **`verdadeiro`, `falso` e `nulo` aparecem em português dentro de listas, objetos e instâncias.** Com isso, `hash()` e `converter_string()` desses valores mudam.
- **`contem()`, `indice()` e `remover()` seguem a igualdade da linguagem:** `1` não é igual a `verdadeiro`.
- **`para_json()` recusa infinito e indefinido; `de_json()` recusa `Infinity` e `NaN`.**
- **Uso embutido:** com `Interpreter()`, o programa só lê, grava ou importa arquivos com `Permissoes` explícitas.
- **Compilação que falha remove o `.gurub` antigo** do destino, para que ele não passe por atual, mesmo quando o fonte não existe. Se não for possível remover, há aviso de que o arquivo está desatualizado.
- **Servidor do Assistente não executa código por padrão** (POL-04). Quem dependia disso em desenvolvimento usa `GURU_EXECUTAR_CODIGO=1`, aceito só em endereço local.

### Segurança e robustez

- O executor do Assistente aplica os limites num processo auxiliar, sem `preexec_fn`, que pode travar um servidor com várias threads. Se um limite obrigatório de memória, CPU, arquivo ou processos não puder ser aplicado e conferido, o programa não começa.
- A saída é limitada enquanto o programa roda. Quem passa do limite é encerrado, e o excedente não ocupa a memória do servidor.
- A gravação do `.gurub` é atômica, e só é gravado o que o carregador aceita. O compilador recusa programa que geraria linha ou arquivo acima dos limites do carregador.
- O carregador acompanha os iteradores da pilha em todos os caminhos: recusa `FOR_NEXT` sem iterador, iterador usado como valor e caminhos que se encontram em desacordo.
- Os limites do Assistente não equivalem a isolamento no nível do sistema operacional.

### Novidades

- Importação: `importar "caminho.guru" como nome;`. O caminho parte do arquivo que importa, cada módulo é carregado uma vez, os nomes ficam isolados (`nome.funcao()`, `nome.Classe()`, `nome.variavel`) e ciclo ou arquivo ausente é erro. `importar` e `como` só têm papel especial nessa oração.
- Classe de módulo vale como tipo (`geo.Ponto p = ...`), como mãe (`extends geo.Forma`) e como interface.
- Arquivos em UTF-8: `ler_arquivo(caminho)`, `escrever_arquivo(caminho, texto)`, `anexar_arquivo(caminho, texto)` e `arquivo_existe(caminho)`. As quebras de linha não são traduzidas.
- Argumentos e saída: `args()` devolve só os argumentos do usuário, como `String`, sem o nome do programa (`gurudev run programa.guru a b`), e `sair(codigo)` encerra o programa na hora com o código de saída, de 0 a 255. `Bool` e `String` em `sair()` são erro, e a compensação não captura a saída.
- As opções do `gurudev` vêm antes do arquivo (`gurudev run --sem-arquivos programa.guru -n 5`). Tudo o que vem depois do arquivo pertence ao programa, inclusive o que começa com `-`. Opção desconhecida antes do arquivo é erro. **Mudança de uso:** `gurudev run arquivo.guru --allow-python-subescrita` deixa de ligar a opção; escreva `gurudev run --allow-python-subescrita arquivo.guru`.
- A saída de `gurudev run` contém só o que o programa escreveu. O bloco "Quantum Results" aparece apenas com `--significancia` e avisa que os valores vêm de hash dos rótulos e não medem significado.
- Caminhos de `ler_arquivo()` e das demais funções de arquivo partem da pasta onde o comando foi executado; só `importar` parte do arquivo `.guru`. `arquivo_existe()` devolve falso para pasta.
- Nomes de um módulo importado podem ser lidos, mas não alterados por quem importa.
- No terminal, `gurudev run` pode acessar arquivos (`--sem-arquivos` e `--raiz-arquivos=PASTA` restringem). No uso embutido (`Interpreter()`), o programa só lê, grava ou importa com `Permissoes` explícitas.
- Erros de execução trazem arquivo e linha: `GuruDevError.linha`, `.arquivo` e `.localizado()`. A linha de comando mostra `em arquivo.guru, linha N` abaixo da mensagem, que não mudou.
- `gurudev check arquivo.guru` confere a sintaxe e as importações sem executar nada.
- Recursão: `gurudev run` garante 1000 chamadas aninhadas (`--max-recursao=N` muda o valor). Se a pilha do sistema não comportar o pedido, como no Windows com Python 3.10 acima de cerca de 1600, o limite é reduzido com aviso na saída de erro. O uso embutido alcança o limite declarado de 100; antes parava em 98.
- `para (Tipo item : expressão)` aceita qualquer expressão, como `texto.dividir(",")` ou `objeto.chaves()`. Percorrer o que não é lista, texto ou objeto é erro da linguagem.
- `para_json()` recusa número infinito ou indefinido, e `de_json()` recusa `Infinity` e `NaN`, que não são JSON.
- Na sobrescrita, `$$tempo="..."$$` (ou `[tempo="..."]`) declara o eixo t, com `compilacao`, `interpretacao`, `execucao_linear`, `execucao_paralela` e `visualizacao`. Sem declaração, o tempo fica ausente. `[paradigma="..."]` passa a valer também com colchetes. Acentos e maiúsculas são equivalentes em todos os eixos.
- `basico` não é nível hermenêutico: `examples/ontologico.guru` e a cópia no corpus de conformidade passam a declarar `nivel="literal"`.
- GuruMatrix em módulo próprio (`gurudev.gurumatrix`): eixos i (10), j (10), k (7), t (5) e l (lista aberta), conversão de rótulo para índice a partir de 1, matriz esparsa e consulta por célula e por plano. `espiritual` equivale a Tradição Espiritual, `geral` é sem campo definido e os níveis 8 a 13 valem como anotação, fora da matriz. Coordenada ausente fica ausente.
- `gurudev matriz arquivo.guru` mostra a classificação em tabela ou em JSON (`--json`), com `--celula=i,j,k,t,l` e `--plano=eixo=valor,...`.
- Valor fora dos eixos (`clave="banana"`) é erro com a linha em `gurudev run`, `gurudev check`, `gurudev matriz` e `gurudev compilar`.
- O Assistente executa o código gerado sem acesso a arquivos.
- Compilador e máquina virtual (GVM v0.1): `gurudev compilar programa.guru` grava `programa.gurub` ao lado do fonte e `gurudev executar programa.gurub a b` roda o arquivo, com argumentos. Suporta literais, variáveis, operadores, `se`, `enquanto`, `para`, para-cada, `break`, `continue`, funções, `retorna`, listas, objetos, métodos nativos, blocos `[bloco]` e `serie`. Descrição em [docs/GVM_IMPLEMENTACAO_v0.1.md](docs/GVM_IMPLEMENTACAO_v0.1.md).
- O compilador recusa, com a linha, o que a GVM não executa: classes, `super`, `importar`, compensação (`COMPENSATE` reservado), `paralelo` (`PARALLELIZE` reservado), subescritas e coordenada fora dos eixos.
- Arquivo `.gurub` em texto UTF-8: cada instrução guarda a linha do fonte e a coordenada da GuruMatrix, com índices a partir de 1 e `-` para eixo ausente. O rodapé traz `Authorship` e `SHA-256`. O SHA-256 confere integridade, não autoria.
- O carregador trata o `.gurub` como entrada não confiável: valida cabeçalho, constantes, opcodes, operandos, saltos e pilha antes de executar; não usa `pickle`, `eval` nem `exec`.
- Opcodes: `LOAD`, `JUMP`, `CALL`, `RETURN` e `TAG` vêm da especificação; os demais 41 são acréscimos documentados. Os outros opcodes da especificação ficam reservados.
- Teste diferencial (`python diferencial/comparar.py`): exemplos e corpus de testes rodam no interpretador e na GVM; compara saída, erro, linha e código de saída. `python diferencial/medir_tempo.py` mede o tempo dos dois nos mesmos programas.
- Corrigido: `lista[i] = valor` em que calcular o valor encolhia a lista deixava escapar um erro interno do Python; agora é erro da linguagem, com a linha.
- Documentos: [guia de início](docs/GUIA_INICIO.md) e [referência da linguagem](docs/REFERENCIA_LINGUAGEM.md). Todos os programas e comandos dos dois são executados por `tests/test_documentos.py`, que também confere se a referência cita cada função, método, valor de eixo e opção da linha de comando.
- [Tabela de rastreabilidade](docs/RASTREABILIDADE.md): cada conceito do WHITEPAPER e da GuruMatrix como implementado (com arquivo, linha e teste), parcial ou só documentado. O teste confere as linhas e os testes citados.
- Corrigido: `break`, `continue` e `retorna` fora do lugar agora informam o arquivo e a linha da própria instrução, no interpretador e na GVM. Antes, no nível do arquivo, o erro vinha sem linha.
- Corrigido: erro dentro de função chamada com `INS` agora informa o arquivo, além da linha.
- Cinco programas de uso geral em `examples/uso_geral/`, com testes: utilitário de texto, processador de CSV, transformador de JSON, projeto com classes em quatro arquivos e algoritmos clássicos.

- Métodos de objetos: `chaves()`, `valores()`, `itens()`, `tem_chave()`, `obter()`, `remover()`, `tamanho()`, `vazio()`, `limpar()` e `copiar()`.
- Funções `teto()` e `piso()`.
- `para_json()` aceita instâncias; o nome da classe vai na chave `__classe__`. Ao ler esse texto com `de_json()`, o resultado é um `Object`, não uma instância.
- `escrever()` e `imprimir()` continuam iguais: as duas quebram a linha no fim.
- Herança: `extends` traz atributos e métodos da mãe, e `super.metodo()` chama a versão dela.
- Interfaces: `implements` exige os métodos da classe indicada.
- Classe mãe ou interface não declarada antes é erro. Até aqui, o nome era ignorado.
- Atributo herdado não pode ser redeclarado com outro tipo.
- Funções podem ser guardadas em variável, passadas, devolvidas e usadas em `mapear()` e `filtrar()`. O tipo se chama `Funcao`.
- O nome de uma função usado sem parênteses, inclusive o de uma nativa, vale a própria função. Antes, era erro de variável não definida.
- Dentro de listas, objetos e instâncias, `verdadeiro`, `falso` e `nulo` aparecem em português. Com isso, `hash()` e `converter_string()` desses valores mudam.
- `contem()`, `indice()` e `remover()` seguem a igualdade da linguagem: `1` não é igual a `verdadeiro`.
- Dar valor a variável, parâmetro ou atributo cujo tipo não existe é erro.
- Classes de mesmo nome declaradas em lugares diferentes são tipos diferentes.

## 1.2.0b1 — beta fechado

Primeira versão marcada do repositório.

### Atenção: o que muda em programas existentes

- **`ACU` não protege mais a variável; apenas atribui.** Para proteger, use `constante Int x = 1;`.
- Função e método enxergam o lugar onde foram definidos, não as variáveis de quem os chama.
- Tipos são conferidos em variáveis, parâmetros e retornos. `Int x = 10 / 2;` dá erro, porque `/` sempre gera `Float`.
- Atribuir a variável não declarada dá erro, e variável criada dentro de um bloco não existe fora dele.
- `verdadeiro` e `falso` não valem como número, e texto não pode ser multiplicado (`"a" * 3`); use `repetir()`.
- Subescrita Python só executa com `--allow-python-subescrita`.
- Erro de escrita no código impede a execução.
- O pacote Python se chama `gurudev` (antes, `src`).

### Novidades

- Índices e objetos: `a[0]`, `a[0] = 5`, `{"nome": "Ana"}`, `o["nome"]`, `t[0]`.
- Encadeamento: `t.trim().maiusculo()`, `a[0].nome = "Ana"`.
- Palavra `constante`, literal `nulo`, escapes em texto (`\n`, `\t`) e constantes `pi` e `euler`.
- `&&` e `||` param assim que o resultado está definido.

### Correções

- A biblioteca padrão confere os argumentos e responde com erro da linguagem.
- O modo interativo (`gurudev repl`) e `gurudev test` voltam a funcionar.
- `[subescritas]` e blocos de compensação executam como documentado.
- As 58 falhas conhecidas da suíte foram resolvidas.

### Projeto

- Todos os arquivos passam a indicar a licença do repositório, a Business Source License 1.1. Alguns indicavam MIT.
- Testes automáticos em Linux, Windows e macOS, do Python 3.10 ao 3.13.
