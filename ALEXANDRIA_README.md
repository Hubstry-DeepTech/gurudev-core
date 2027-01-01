# Alexandria: Biblioteca de Interoperabilidade e Programação Comparada

> 🌐 **Language / Idioma**: **Português** | [English](ALEXANDRIA_README_EN.md) | [Índice Bilíngue](BILINGUAL_INDEX.md)

[![Licença: Hubstry](https://img.shields.io/badge/Licen%C3%A7a-Hubstry-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

## 🏛️ Sobre o Projeto

**Alexandria** é uma biblioteca pioneira que implementa os princípios da **Programação Comparada**, uma nova área acadêmica que estuda a interoperabilidade entre linguagens de programação através de análise comparativa sistemática.

### 🎯 Objetivos

- **Análise Comparativa**: Comparação sistemática entre linguagens de programação
- **Tradução Automática**: Conversão de código entre diferentes linguagens (hoje, experimental)
- **Mapeamento de Tipos**: Mapeamento de tipos entre linguagens
- **Ponte Linguística**: Criação de bridges para interoperabilidade (hoje, um protótipo com conexão simulada)
- **Educação**: Ferramentas para ensino de programação comparada

## 👨‍💻 Autoria e Desenvolvimento

**Idealizador e Criador Principal:**
- **Guilherme Gonçalves Machado** - Idealizador do conceito de Programação Comparada
- **Hubstry-DeepTech** - Empresa desenvolvedora

**Desenvolvimento:**
- Criado com auxílio de Inteligência Artificial (Claude AI)
- Implementação em Python 3.10+
- Arquitetura modular e extensível

## 🚀 Instalação

A Alexandria faz parte do repositório da GuruDev e não está publicada no PyPI.

```bash
git clone https://github.com/Hubstry-DeepTech/gurudev-core.git
cd gurudev-core
pip install -e ".[alexandria]"
```

## 📖 Uso Básico

```python
from alexandria import LanguageAnalyzer, CodeTranslator, TypeMapper

# Análise comparativa
analyzer = LanguageAnalyzer()
comparison = analyzer.compare("Python", "Rust")
print(f"Similaridade: {comparison.similarity_score:.2f}")

# Tradução de código
translator = CodeTranslator()
result = translator.translate("def hello(): print('Hello')", "python", "javascript")

# Mapeamento de tipos
mapper = TypeMapper()
mappings = mapper.map_types("python", "rust")
```

## 🛠️ Funcionalidades

### 1. Análise Comparativa
- Comparação de paradigmas
- Análise de similaridade sintática
- Score de interoperabilidade
- Análise de famílias linguísticas

### 2. Tradução Automática
- Experimental: substitui padrões de texto, e o resultado pode não ser código válido
- Python para JavaScript, JavaScript para Python e Python para Rust
- Índice de confiança e notas de revisão

### 3. Mapeamento de Tipos
- Python para JavaScript, Python para Rust e JavaScript para Python
- Tipo equivalente, alternativas e notas

### 4. Linha de comando
```bash
python -m alexandria.cli compare -s Python -t Rust
python -m alexandria.cli translate -s python -t javascript -f code.py
python -m alexandria.cli map-types -s python -t rust
```

## 📊 Linguagens na Análise Comparativa

São 23 linguagens descritas em `alexandria/data/programming_languages.json`:

- **Imperativas**: C, C++, C#, Java, Go, Rust
- **Funcionais**: Haskell, Lisp
- **Scripting**: Python, JavaScript, Ruby, Perl, Lua
- **Históricas**: COBOL, Fortran, Pascal, Delphi, Clipper, Assembly
- **Emergentes**: Zig, Jai, Carbon, Bend

## 🎓 Programação Comparada

Este projeto implementa os princípios da **Programação Comparada**, uma nova disciplina que:

- **Estuda** as relações entre linguagens de programação
- **Desenvolve** metodologias de interoperabilidade
- **Cria** ferramentas para análise comparativa
- **Educa** sobre diversidade linguística computacional

### Dodecálogo Gurudev (Princípios)

1. **Universalidade**: Todas as linguagens são válidas
2. **Interoperabilidade**: Comunicação entre paradigmas
3. **Educação**: Aprendizado através da comparação
4. **Inovação**: Evolução através da diversidade
5. **Acessibilidade**: Democratização do conhecimento
6. **Precisão**: Análise sistemática e rigorosa
7. **Flexibilidade**: Adaptação a diferentes contextos
8. **Colaboração**: Trabalho conjunto entre comunidades
9. **Sustentabilidade**: Desenvolvimento responsável
10. **Futuro**: Preparação para tecnologias emergentes
11. **Inclusão**: Acolhimento de todas as abordagens
12. **Excelência**: Busca pela qualidade técnica

## 🔧 Desenvolvimento

### Instalação para Desenvolvimento

```bash
git clone https://github.com/Hubstry-DeepTech/gurudev-core.git
cd gurudev-core
pip install -e .
pip install -r requirements.txt
```

### Testes

```bash
pytest tests/
make test
```

### Linting e Formatação

```bash
make lint
make format
```

## 📚 Documentação

- [Programação Comparada](research/programacao_comparada.md)
- [Exemplos](examples/)

## 🤝 Contribuição

Contribuições são bem-vindas! Por favor, leia o [CONTRIBUTING.md](CONTRIBUTING.md) antes de contribuir.

### Como Contribuir

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

## 📄 Licença

Licença GuruDev 1.0, própria da Hubstry. Uso não comercial permitido nas condições estabelecidas no arquivo [LICENSE](LICENSE). Uso comercial sujeito a contrato escrito com o titular.

## 🙏 Agradecimentos

- **Claude AI (Anthropic)** - Auxílio no desenvolvimento
- **Cursor (Anysphere)** - Auxílio no desenvolvimento e automação
- **Comunidade Python** - Ferramentas e bibliotecas
- **Academia** - Inspiração para Programação Comparada
- **Hubstry-DeepTech** - Suporte e infraestrutura

## 📞 Contato

- **Autor**: Guilherme Gonçalves Machado
- **Empresa**: Hubstry-DeepTech
- **Email**: guilhermemachado.ceo@hubstry.dev
- **GitHub**: [@Hubstry-DeepTech](https://github.com/Hubstry-DeepTech)

## 🌟 Roadmap

- [ ] Suporte a mais linguagens
- [ ] Interface gráfica
- [ ] Integração com IDEs
- [ ] Análise de performance
- [ ] Machine Learning para tradução
- [ ] API REST
- [ ] Cloud deployment

---

**Alexandria** - Conectando linguagens, unindo paradigmas, educando o futuro.

© 2025 Guilherme Gonçalves Machado & Hubstry-DeepTech. Todos os direitos reservados.