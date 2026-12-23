# Lista de mudanças

A versão é definida em `pyproject.toml`.

## Não lançado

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
