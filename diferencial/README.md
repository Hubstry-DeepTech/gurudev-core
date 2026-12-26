# diferencial/ — interpretador e GVM lado a lado

O interpretador é o gabarito da linguagem. A máquina virtual (GVM v0.1) tem de dar a mesma saída, o mesmo erro (mensagem e linha) e o mesmo código de saída.

| Arquivo | Função |
|---|---|
| `comparar.py` | Roda cada programa do corpus nos dois e classifica: igual, divergente, não suportado ou sem veredito |
| `medir_tempo.py` | Mede o tempo de execução dos dois nos mesmos programas |

```bash
python diferencial/comparar.py                # resumo com números
python diferencial/comparar.py --divergentes  # detalhe das diferenças
python diferencial/comparar.py --json r.json  # resultado de cada programa
python diferencial/medir_tempo.py 5           # mediana de 5 rodadas
```

## Corpus

- `examples/*.guru`;
- `examples/uso_geral/`, com os argumentos e os dados de cada execução;
- `tests/fuzz_regressoes/casos` e `tests/fuzz_regressoes/conformidade`;
- textos de programa escritos dentro de `tests/*.py`.

Texto que não passa na análise sintática não é programa e fica fora da conta. Programa que o compilador recusa conta como não suportado, com o motivo.

## Como cada programa roda

Cada execução acontece numa pasta temporária própria, com entrada vazia, limite de tempo e limite de saída. Na GVM, o programa passa pelo caminho inteiro: compilar, gravar o `.gurub` em bytes, carregar com validação e executar.

`tests/test_diferencial.py` roda a comparação na suíte e falha se houver qualquer divergência.
