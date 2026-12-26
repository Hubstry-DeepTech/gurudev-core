# Programas de uso geral

Cinco programas escritos só em GuruDev, conferidos por `tests/test_uso_geral.py`.

| Programa | O que faz | Como rodar |
| --- | --- | --- |
| `contar.guru` | Utilitário de texto: conta linhas, palavras e caracteres e lista as palavras mais frequentes | `gurudev run contar.guru --top 3 dados/poema.txt` |
| `csv_vendas.guru` | Processador de CSV: valida, agrupa por coluna e grava os totais | `gurudev run csv_vendas.guru dados/vendas.csv totais.csv produto` |
| `json_pedidos.guru` | Transformador de JSON: filtra pedidos, calcula totais e resume por cliente | `gurudev run json_pedidos.guru dados/pedidos.json resumo.json` |
| `estoque/principal.guru` | Projeto com classes em quatro arquivos (herança, interface, módulos) | `gurudev run estoque/principal.guru` |
| `algoritmos.guru` | Ordenação rápida, busca binária e N rainhas | `gurudev run algoritmos.guru 5 3 9 1` |

Os argumentos vêm depois do arquivo e chegam ao programa por `args()`. Cada programa documenta, no início, os códigos de saída que usa.
