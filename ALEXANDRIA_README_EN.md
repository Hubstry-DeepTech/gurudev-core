# Alexandria: Interoperability and Comparative Programming Library

> 🌐 **Language / Idioma**: [Português](ALEXANDRIA_README.md) | **English** | [Bilingual Index](BILINGUAL_INDEX.md)

[![License: Hubstry](https://img.shields.io/badge/License-Hubstry-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

## 🏛️ About the Project

**Alexandria** is a pioneering library that implements the principles of **Comparative Programming**, a new academic field that studies interoperability between programming languages through systematic comparative analysis.

### 🎯 Objectives

- **Comparative Analysis**: Systematic comparison between programming languages
- **Automatic Translation**: Code conversion between different languages (today, experimental)
- **Type Mapping**: Type mapping between languages
- **Linguistic Bridge**: Creating bridges for interoperability (today, a prototype with a simulated connection)
- **Education**: Tools for teaching comparative programming

## 👨‍💻 Authorship and Development

**Idealizer and Main Creator:**
- **Guilherme Gonçalves Machado** - Idealizer of the Comparative Programming concept
- **Hubstry-DeepTech** - Development company

**Development:**
- Created with the assistance of Artificial Intelligence (Claude AI)
- Implementation in Python 3.10+
- Modular and extensible architecture

## 🚀 Installation

Alexandria is part of the GuruDev repository and is not published on PyPI.

```bash
git clone https://github.com/Hubstry-DeepTech/gurudev-core.git
cd gurudev-core
pip install -e ".[alexandria]"
```

## 📖 Basic Usage

```python
from alexandria import LanguageAnalyzer, CodeTranslator, TypeMapper

# Comparative analysis
analyzer = LanguageAnalyzer()
comparison = analyzer.compare("Python", "Rust")
print(f"Similarity: {comparison.similarity_score:.2f}")

# Code translation
translator = CodeTranslator()
result = translator.translate("def hello(): print('Hello')", "python", "javascript")

# Type mapping
mapper = TypeMapper()
mappings = mapper.map_types("python", "rust")
```

## 🛠️ Features

### 1. Comparative Analysis
- Paradigm comparison
- Syntactic similarity analysis
- Interoperability score
- Linguistic family analysis

### 2. Automatic Translation
- Experimental: it replaces text patterns, and the result may not be valid code
- Python to JavaScript, JavaScript to Python and Python to Rust
- Confidence score and review notes

### 3. Type Mapping
- Python to JavaScript, Python to Rust and JavaScript to Python
- Equivalent type, alternatives and notes

### 4. Command line
```bash
python -m alexandria.cli compare -s Python -t Rust
python -m alexandria.cli translate -s python -t javascript -f code.py
python -m alexandria.cli map-types -s python -t rust
```

## 📊 Languages in the Comparative Analysis

There are 23 languages described in `alexandria/data/programming_languages.json`:

- **Imperative**: C, C++, C#, Java, Go, Rust
- **Functional**: Haskell, Lisp
- **Scripting**: Python, JavaScript, Ruby, Perl, Lua
- **Historical**: COBOL, Fortran, Pascal, Delphi, Clipper, Assembly
- **Emerging**: Zig, Jai, Carbon, Bend

## 🎓 Comparative Programming

This project implements the principles of **Comparative Programming**, a new discipline that:

- **Studies** the relationships between programming languages
- **Develops** interoperability methodologies
- **Creates** tools for comparative analysis
- **Educates** about computational linguistic diversity

### GuruDev Dodecalogue (Principles)

1. **Universality**: All languages are valid
2. **Interoperability**: Communication between paradigms
3. **Education**: Learning through comparison
4. **Innovation**: Evolution through diversity
5. **Accessibility**: Democratization of knowledge
6. **Precision**: Systematic and rigorous analysis
7. **Flexibility**: Adaptation to different contexts
8. **Collaboration**: Joint work between communities
9. **Sustainability**: Responsible development
10. **Future**: Preparation for emerging technologies
11. **Inclusion**: Welcoming all approaches
12. **Excellence**: Pursuit of technical quality

## 🔧 Development

### Development Installation

```bash
git clone https://github.com/Hubstry-DeepTech/gurudev-core.git
cd gurudev-core
pip install -e .
pip install -r requirements.txt
```

### Testing

```bash
pytest tests/
make test
```

### Linting and Formatting

```bash
make lint
make format
```

## 📚 Documentation

- [Comparative Programming](research/programacao_comparada.md)
- [Examples](examples/)

## 🤝 Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before contributing.

### How to Contribute

1. Fork the project
2. Create a branch for your feature (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

GuruDev License 1.0, Hubstry's own license. Non-commercial use is permitted under the conditions set out in the [LICENSE](LICENSE) file ([English translation](LICENSE_EN), for information only). Commercial use is subject to a written agreement with the rights holder.

## 🙏 Acknowledgments

- **Claude AI (Anthropic)** - Development assistance
- **Cursor (Anysphere)** - Development and automation assistance
- **Python Community** - Tools and libraries
- **Academia** - Inspiration for Comparative Programming
- **Hubstry-DeepTech** - Support and infrastructure

## 📞 Contact

- **Author**: Guilherme Gonçalves Machado
- **Company**: Hubstry-DeepTech
- **Email**: guilhermemachado.ceo@hubstry.dev
- **GitHub**: [@Hubstry-DeepTech](https://github.com/Hubstry-DeepTech)

## 🌟 Roadmap

- [ ] Support for more languages
- [ ] Graphical interface
- [ ] IDE integration
- [ ] Performance analysis
- [ ] Machine Learning for translation
- [ ] REST API
- [ ] Cloud deployment

---

**Alexandria** - Connecting languages, uniting paradigms, educating the future.

© 2025 Guilherme Gonçalves Machado & Hubstry-DeepTech. All rights reserved.