# Guia de início da GuruDev

Este guia leva do primeiro programa até os recursos da versão 1.2.0: funções, listas, objetos, classes, módulos, arquivos, argumentos, código de saída, GuruMatrix e a máquina virtual.

Todos os programas e comandos deste guia são executados por `tests/test_documentos.py`. A saída mostrada é a saída real. O que não é executado pelo teste aparece em texto corrido, não em bloco de código.

## Instalação

A GuruDev roda em Python 3.10 a 3.13 e depende só do PLY. Na pasta do repositório, o comando `pip install .` instala o pacote e o comando `gurudev`. Essa instalação é conferida pelo alvo `make smoke-wheel`, não pelo teste deste guia.

## Primeiro programa

Grave o arquivo `ola.guru`:

```guru arquivo=ola.guru
escrever("Olá, mundo!");
```

Execute com `gurudev run`:

```console
$ gurudev run ola.guru
Olá, mundo!
```

`gurudev check` confere o programa sem executá-lo:

```console
$ gurudev check ola.guru
gurudev check: ola.guru: sem erros (1 arquivo(s) conferido(s)).
```

## Variáveis e tipos

Cada variável é declarada com o tipo. Toda instrução termina com ponto e vírgula.

```guru
String nome = "Ana";
Int idade = 30;
Float altura = 1.68;
Bool ativa = verdadeiro;
escrever(nome + " tem " + idade + " anos e " + altura + " m");
idade = idade + 1;
escrever(idade);
escrever(ativa);
```

```saida
Ana tem 30 anos e 1.68 m
31
verdadeiro
```

O tipo é conferido. Atribuir um texto a uma variável `Int` é erro, e a mensagem traz a linha:

```guru
Int idade = 30;
idade = "trinta";
```

```erro
tipo incompativel: variavel 'idade' e Int, recebeu String
linha 2
```

`constante` impede que o nome receba outro valor:

```guru
constante Float TAXA = 0.1;
TAXA = 0.2;
```

```erro
'TAXA' e constante e nao pode mudar
linha 2
```

## Decisões e laços

```guru
Int nota = 7;
se (nota >= 9) {
    escrever("ótimo");
} senao_se (nota >= 6) {
    escrever("aprovado");
} senao {
    escrever("reprovado");
}

Int i = 0;
enquanto (i < 3) {
    escrever("volta " + i);
    i = i + 1;
}

para (Int j = 0; j < 5; j = j + 1) {
    se (j == 1) { continue; }
    se (j == 4) { break; }
    escrever(j);
}
```

```saida
aprovado
volta 0
volta 1
volta 2
0
2
3
```

## Funções

```guru
funcao media(Float a, Float b) -> Float {
    retorna (a + b) / 2;
}

funcao saudacao(String nome, String cumprimento = "Olá") -> String {
    retorna cumprimento + ", " + nome + "!";
}

escrever(media(7.0, 9.0));
escrever(saudacao("Ana"));
escrever(saudacao("Rui", "Bom dia"));
```

```saida
8
Olá, Ana!
Bom dia, Rui!
```

Uma função pode ser guardada em variável e passada a outra função:

```guru
funcao dobro(Int x) -> Int { retorna x * 2; }
funcao par(Int x) -> Bool { retorna x % 2 == 0; }

Array numeros = [1, 2, 3, 4];
escrever(numeros.mapear(dobro));
escrever(numeros.filtrar(par));

Funcao f = dobro;
escrever(f(21));
```

```saida
[2, 4, 6, 8]
[2, 4]
42
```

## Listas, textos e objetos

```guru
Array frutas = ["uva", "caju"];
frutas.adicionar("manga");
escrever(frutas);
escrever(frutas[0]);
escrever(frutas.tamanho());

para (String fruta : frutas) {
    escrever(fruta.maiusculo());
}

Object pessoa = {"nome": "Ana", "idade": 30};
pessoa.cidade = "Rio";
pessoa["idade"] = 31;
escrever(pessoa.nome + " mora em " + pessoa.cidade);
escrever(pessoa.chaves());

para (String palavra : "um dois tres".dividir(" ")) {
    escrever(palavra);
}
```

```saida
['uva', 'caju', 'manga']
uva
3
UVA
CAJU
MANGA
Ana mora em Rio
['nome', 'idade', 'cidade']
um
dois
tres
```

## Classes

```guru
classe Conta {
    String titular = "";
    Float saldo = 0.0;

    funcao iniciar(String titular) {
        this.titular = titular;
    }

    funcao depositar(Float valor) {
        this.saldo = this.saldo + valor;
    }

    funcao resumo() -> String {
        retorna this.titular + ": " + this.saldo;
    }
}

classe Poupanca extends Conta {
    funcao render() {
        this.saldo = this.saldo * 1.01;
    }

    funcao resumo() -> String {
        retorna "Poupança de " + super.resumo();
    }
}

Poupanca p = Poupanca("Ana");
p.depositar(100.0);
p.render();
escrever(p.resumo());
```

```saida
Poupança de Ana: 101
```

## Programas em vários arquivos

`importar` carrega outro arquivo `.guru`. O caminho é relativo ao arquivo que importa, e os nomes do módulo ficam atrás do nome escolhido.

```guru arquivo=geometria.guru
constante Float PI_APROX = 3.14;

funcao area_circulo(Float raio) -> Float {
    retorna PI_APROX * raio * raio;
}

classe Retangulo {
    Float largura = 0.0;
    Float altura = 0.0;

    funcao iniciar(Float largura, Float altura) {
        this.largura = largura;
        this.altura = altura;
    }

    funcao area() -> Float {
        retorna this.largura * this.altura;
    }
}
```

```guru arquivo=areas.guru
importar "geometria.guru" como geo;

escrever(geo.area_circulo(2.0));
geo.Retangulo r = geo.Retangulo(3.0, 4.0);
escrever(r.area());
escrever(geo.PI_APROX);
```

```console
$ gurudev run areas.guru
12.56
12
3.14
```

Quem importa lê os nomes do módulo, mas não os altera:

```guru arquivo=altera.guru
importar "geometria.guru" como geo;
geo.PI_APROX = 3.0;
```

```console
$ gurudev run altera.guru
gurudev: erro em runtime — GuruDevError: 'geo' e constante e nao pode mudar (linha 2)
  em altera.guru, linha 2
[codigo de saida: 1]
```

## Arquivos, argumentos e código de saída

As funções de arquivo trabalham em UTF-8. Os caminhos partem da pasta em que o comando foi executado.

| Função | O que faz |
|---|---|
| `ler_arquivo(caminho)` | Devolve o conteúdo do arquivo |
| `escrever_arquivo(caminho, texto)` | Cria ou substitui o arquivo |
| `anexar_arquivo(caminho, texto)` | Escreve no fim do arquivo |
| `arquivo_existe(caminho)` | Verdadeiro se o caminho é um arquivo; falso para pasta |
| `args()` | Lista dos argumentos do usuário, como `String` |
| `sair(codigo)` | Encerra o programa com o código de saída, de 0 a 255 |

```texto arquivo=notas.txt
Ana;8
Rui;5
Lia;9
```

```guru arquivo=notas.guru
Array argumentos = args();
se (argumentos.tamanho() < 2) {
    escrever("uso: gurudev run notas.guru <entrada> <saida>");
    sair(2);
}
String entrada = argumentos[0];
se (!arquivo_existe(entrada)) {
    escrever("arquivo nao encontrado: " + entrada);
    sair(1);
}

Int aprovados = 0;
String relatorio = "";
para (String linha : ler_arquivo(entrada).trim().dividir("\n")) {
    Array campos = linha.dividir(";");
    Int nota = converter_int(campos[1]);
    se (nota >= 6) {
        aprovados = aprovados + 1;
        relatorio = relatorio + campos[0] + "\n";
    }
}
escrever_arquivo(argumentos[1], relatorio);
anexar_arquivo(argumentos[1], "total: " + aprovados + "\n");
escrever("aprovados: " + aprovados);
```

Os argumentos do programa vêm depois do arquivo. As opções do `gurudev` vêm antes dele.

```console
$ gurudev run notas.guru notas.txt aprovados.txt
aprovados: 2
$ cat aprovados.txt
Ana
Lia
total: 2
$ gurudev run notas.guru
uso: gurudev run notas.guru <entrada> <saida>
[codigo de saida: 2]
$ gurudev run notas.guru nao_existe.txt saida.txt
arquivo nao encontrado: nao_existe.txt
[codigo de saida: 1]
$ gurudev run --sem-arquivos notas.guru notas.txt aprovados.txt
gurudev: erro em runtime — GuruDevError: arquivo_existe(): acesso a arquivos nao permitido. Quem executa o programa precisa conceder permissao de leitura
  em notas.guru, linha 7
[codigo de saida: 1]
```

## Erros com arquivo e linha

```guru arquivo=divide.guru
funcao dividir(Int a, Int b) -> Float {
    retorna a / b;
}

escrever(dividir(10, 4));
escrever(dividir(1, 0));
```

```console
$ gurudev run divide.guru
2.5
gurudev: erro em runtime — GuruDevError: divisao por zero (linha 2)
  em divide.guru, linha 2
[codigo de saida: 1]
```

## GuruMatrix

Um `[bloco]` pode declarar onde o código fica na GuruMatrix: categoria (`ont`), clave, nível, tempo e paradigma. Nesta versão, a GuruMatrix classifica, consulta e rastreia; ela nunca muda o resultado do programa.

```guru arquivo=energia.guru
[bloco]
[sobrescrita]
[nivel="ontologico"]
[clave="ciencia"]
[ont="relacao"]
[tempo="execucao_linear"]
[paradigma="funcional"]
[/sobrescrita]
¡codigo!
funcao energia(Float massa) -> Float {
    retorna massa * 9.0;
}
escrever(energia(2.0));
!/codigo!
[/bloco]
```

```console
$ gurudev run energia.guru
18
$ gurudev matriz energia.guru
GuruMatrix[i][j][k][t][l] — energia.guru

linha  tipo    nome     i          j          k             t                  l            anotacoes
-----  ------  -------  ---------  ---------  ------------  -----------------  -----------  ---------
1      bloco   -        4 relacao  2 ciencia  7 ontologico  3 execucao_linear  2 funcional  -
10     funcao  energia  4 relacao  2 ciencia  7 ontologico  3 execucao_linear  2 funcional  -

Entradas: 2 | celulas ocupadas: 1 | sem coordenadas (fora da matriz): 0
Indices a partir de 1; '-' e coordenada ausente.
$ gurudev matriz --plano=k=ontologico energia.guru
GuruMatrix[i][j][k][t][l] — energia.guru
Consulta: plano k=ontologico

linha  tipo    nome     i          j          k             t                  l            anotacoes
-----  ------  -------  ---------  ---------  ------------  -----------------  -----------  ---------
1      bloco   -        4 relacao  2 ciencia  7 ontologico  3 execucao_linear  2 funcional  -
10     funcao  energia  4 relacao  2 ciencia  7 ontologico  3 execucao_linear  2 funcional  -

Entradas: 2 | celulas ocupadas: 1 | sem coordenadas (fora da matriz): 0
Indices a partir de 1; '-' e coordenada ausente.
```

Os índices contam a partir de 1 e eixo não declarado fica ausente (`-`). Com `--json`, a mesma consulta sai em JSON; a referência traz um exemplo. Valor fora dos eixos é erro, com a linha:

```guru arquivo=banana.guru
[bloco]
[sobrescrita]
[clave="banana"]
[/sobrescrita]
¡codigo!
escrever(1);
!/codigo!
[/bloco]
```

```console
$ gurudev check banana.guru
banana.guru:3: erro: clave="banana" esta fora do eixo j da GuruMatrix (campo do saber ou relacao semantica) (linha 3). Valores aceitos: arte, ciencia, filosofia, tradicao_espiritual, similitude, homologia, equivalencia, simetria, equilibrio, compensacao; ou geral (sem campo definido)
gurudev check: 1 problema(s) em 1 arquivo(s).
[codigo de saida: 1]
```

## Compilar e executar na máquina virtual

`gurudev compilar` grava o arquivo `.gurub` ao lado do fonte. `gurudev executar` roda esse arquivo na máquina virtual (GVM v0.1) e aceita argumentos como `gurudev run`.

```guru arquivo=fatorial.guru
funcao fatorial(Int n) -> Int {
    se (n <= 1) { retorna 1; }
    retorna n * fatorial(n - 1);
}

para (String texto : args()) {
    Int n = converter_int(texto);
    escrever(texto + "! = " + fatorial(n));
}
```

```console
$ gurudev compilar fatorial.guru
gurudev compilar: fatorial.gurub (2 bloco(s), 43 instrucao(oes), 10 constante(s), 1930 bytes)
$ gurudev executar fatorial.gurub 5 10
5! = 120
10! = 3628800
$ gurudev run fatorial.guru 5 10
5! = 120
10! = 3628800
$ gurudev compilar energia.guru
gurudev compilar: energia.gurub (2 bloco(s), 15 instrucao(oes), 7 constante(s), 1275 bytes)
$ gurudev executar --rastro energia.gurub
18

Rastro da GuruMatrix (indices a partir de 1; '-' e ausente):
  C0001 GuruMatrix[4][2][7][3][2] linha 1: 1 visita(s)
```

O interpretador (`gurudev run`) executa a linguagem inteira. A GVM v0.1 executa um subconjunto: não executa classes, `importar`, `tentar`/`capturar`, compensação, `paralelo` nem subescritas. A lista completa está na [referência](REFERENCIA_LINGUAGEM.md#máquina-virtual-gvm-v01). O compilador recusa esses programas com a linha, em vez de gerar algo de resultado diferente:

```console
$ gurudev compilar areas.guru
gurudev compilar: erro: areas.guru: importar nao e suportado pela maquina virtual v0.1 (linha 1)
gurudev compilar: nada foi gravado.
[codigo de saida: 1]
```

## Uso embutido em outro sistema

Dentro de um programa Python, a GuruDev não acessa arquivos sem permissão explícita.

```python
from gurudev import GuruDevError, Permissoes, interpretar

interpretar('escrever("soma: " + (2 + 3));')

try:
    interpretar('escrever_arquivo("saida.txt", "x");')
except GuruDevError as erro:
    print("negado:", str(erro).split(".")[0])

interpretar(
    'escrever_arquivo("saida.txt", "x"); escrever(ler_arquivo("saida.txt"));',
    permissoes=Permissoes.todas(),
)
maquina = interpretar("sair(3);")
print("codigo de saida:", maquina.codigo_saida)
```

```saida
soma: 5
negado: escrever_arquivo(): acesso a arquivos nao permitido
x
codigo de saida: 3
```

## Próximo passo

A [referência da linguagem](REFERENCIA_LINGUAGEM.md) descreve cada construção, função e método, os eixos da GuruMatrix, os comandos e os limites conhecidos.
