# Política de segurança do Assistente

O runtime atual da GuruDev **aceita** subescritas em outras linguagens (`¿python? ... ?/python?` e equivalentes) e executa as subescritas Python via `exec()` (`gurudev/interpreter.py`), só com a opção `--allow-python-subescrita`. Essa capacidade faz parte da linguagem e **não é alterada**.

A restrição abaixo pertence ao **Assistente GuruDev** da demo pública, não à linguagem:

- **POL-01:** programa que contenha qualquer bloco de subescrita (`[subescritas]`, `$$subescritas$$` ou marcadores `¿<linguagem>? ... ?/<linguagem>?`) **não é executado**. O Assistente pode exibir e explicar o código, mas recusa a execução.
- **POL-02:** a verificação de POL-01 é feita por regra no código da aplicação, antes de qualquer execução, e não por instrução ao modelo.
- **POL-03:** execuções permitidas rodam com limite de tempo e de tamanho de entrada e saída. O programa que passa do limite é encerrado, e o excedente nunca é guardado na memória do servidor.
- **POL-04:** o servidor não executa código por padrão. A execução só pode ser ligada em endereço local, para desenvolvimento, e só acontece quando os limites obrigatórios de memória, CPU e arquivo (ou processos, no Windows) foram aplicados e conferidos. No macOS, que não permite limitar a memória, a execução é recusada, salvo com `GURU_SEM_LIMITE_DE_MEMORIA=1`.

Esses limites não equivalem a um sandbox. Um serviço público só deve executar código quando houver isolamento no nível do sistema operacional.
