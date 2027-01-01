# GuruDev Core - Powered by Hubstry-DeepTech

> Ontological and holistic programming language

**GuruDev** is a holistic and ontological programming language, created entirely by **Guilherme Gonçalves Machado**, from its theoretical conception to its full architecture, including the **GuruMatrix**. It is developed under the deep tech company **Hubstry-DeepTech**.
This repository contains the language core, including its grammar, interpreter, and conceptual architecture.

---

## In one sentence

**GuruDev is a programming language in Portuguese, ontological in conception, created by Guilherme Gonçalves Machado. It has an interpreter, a compiler, a virtual machine and its own system for the semantic classification of code, the GuruMatrix.**

## Origins and the Brazilian Programming Language Tradition

Brazil has a tradition of contributing to the development of programming languages with international reach. Three examples:

| Language | Started | Authors | Where it began | Contribution |
|---|---|---|---|---|
| [Lua](https://www.lua.org/about.html) | 1993 | [Roberto Ierusalimschy, Luiz Henrique de Figueiredo and Waldemar Celes](https://www.lua.org/authors.html) | Brazil, at Tecgraf, PUC-Rio | Extensible language, made to be embedded in applications |
| [Elixir](https://elixir-lang.org/) | [2011](https://elixir-lang.org/blog/2012/05/25/elixir-v0-5-0-released/) | José Valim | Work started in 2011 by the author, a Brazilian, with the support of the Brazilian company [Plataformatec](https://elixir-lang.org/development/) from 2012 | Functional programming, concurrency and distributed systems |
| [Lean](https://lean-lang.org/) | [2013](https://lean-lang.org/doc/reference/latest/Introduction/) | Leonardo de Moura | Microsoft Research, an international institution; the author is Brazilian | Formal verification and theorem proving |

These initiatives show the diversity of Brazilian contributions to computing, from extensible languages and distributed systems to the formalization of mathematics.

GuruDev belongs to this historical context. It was conceived by Guilherme Gonçalves Machado, founder of Hubstry Deep Tech, as an independent research and development initiative in programming languages, with no affiliation with the projects above or their authors.

Its proposal investigates how ontological, hermeneutic and semantic dimensions can be incorporated into the representation and classification of code, with the GuruMatrix as the central element of its architecture. In the current version, the GuruMatrix classifies blocks of code by labels declared on five axes and does not change the result of the program.

## Comparative Programming: a proposed field of knowledge

GuruDev is part of a program of study, research, teaching and creation called **Comparative Programming (ProCP, from the Portuguese *Programação Comparada*)**, proposed by Guilherme Gonçalves Machado in 2025 at Hubstry Deep Tech. The proposal was [published in July 2025](https://www.dio.me/articles/programacao-comparada-um-novo-campo-de-estudos-29bd84ac711b) and systematized in a [May 2026 working paper](https://doi.org/10.5281/zenodo.20028887) (both in Portuguese).

Comparative Programming claims autonomy as an interface science. Its object is programming languages in their full complexity: technical, semiotic, historical, economic, cognitive and cultural. It complements Computer Science and programming language theory and does not replace them.

Its method draws on three comparative traditions:

- **Comparative Literature:** in Henry Remak's definition, it studies literature beyond the borders of one country, and its relations with other areas of knowledge. From it comes the reading of code in its context and in dialogue with other texts.
- **Comparative Grammar and Linguistics:** they offer the systematic comparison of structures, and genealogy as historical explanation.
- **Comparative Law:** it offers the notion of families and the question of how different systems solve the same problems.

The field is organized in four dimensions:

| Dimension | Purpose |
|---|---|
| Study | Describe and compare languages, paradigms and genealogies |
| Research | Produce new comparative knowledge |
| Teaching | Educate programmers on the basis of that knowledge |
| Creation | Design languages and instruments informed by comparison |

Its instruments are the Theory of Analogy as a Trans-Systemic Operator (TATS), the Grammar of Programming Language Interfaces (GILP) and the Alexandria corpus, under development. GuruDev is an experimental realization of the creation dimension.

The comparative study of programming languages has a documented tradition going back to at least the 1960s. Its antecedents include [*A Comparative Study of Programming Languages*](https://archive.org/details/comparativestudy0000higm) (1967), by Bryan Higman, [*The Comparison of Programming Languages: A Linguistic Approach*](https://doi.org/10.1145/800186.810641) (1968), by John B. Goodenough, and [*An Essay on Comparative Programming Linguistics*](https://cseweb.ucsd.edu/~goguen/papers/compl.html), by Joseph Goguen.

The contribution proposed by Comparative Programming (ProCP) is the systematic articulation of the comparative traditions of Literature, Grammar, Linguistics and Law with TATS, GILP, the Alexandria corpus and the experimental creation of languages. The epistemological and methodological autonomy of this field is a scientific proposition by the author, open to criticism, investigation and empirical validation by the scientific community.

## Why now

AI systems and agents are starting to operate with greater autonomy in workflows that require justification, control and traceability. In regulated contexts, a model's answer is not enough: it must be possible to state which rule was applied, to which facts, and with what result. The goal of GuruDev is to produce that record deterministically, with AI acting as an observer of the verdict rather than its authority.

## Who it is for

The table describes the goal of the project. What already exists is under [Stage and maturity](#stage-and-maturity).

| Audience | What the project aims to offer | How to engage |
|---|---|---|
| Investors | An infrastructure thesis for semantic verification of AI, with maturity stated per layer and verifiable milestones | Pre-seed investment conversation |
| Executives (C-level) | Auditability of AI answers against business rules and applicable regulation | Pilot or deployment in a bounded domain |
| Startup founders | A semantic representation and validation layer for AI-based products | Development partnership or integration |
| Government decision-makers | Verifiability and traceability of AI systems used in public policy and services | Applied research or institutional pilot |

## Stage and maturity

Maturity is measured in TRL (Technology Readiness Level, a 1–9 scale) **per layer; it is not a single product TRL.**

| Layer | TRL | Evidence |
|---|---|---|
| Language core: lexer, parser, interpreter, classes and type contract | 4 | Validated in a laboratory setting; automated test suite green on Python 3.10 to 3.13, on Linux, macOS and Windows |
| Semantic thesis: entity, relation, rule and validator | 3 | Architecture defined in a design note; validator under development |
| Semiotic architecture: sign, context and operators between representations | 2 | Concept formulated |

## Next milestones

1. **Rules declared in the language itself**, with checks for purity, arity and parameter types.
2. **Deterministic validator:** for each rule and instance, a status (valid, violation or indeterminate) together with the evidence used.
3. **First regulatory domain** modelled from an identifiable normative source.
4. **Pre-registered benchmark:** the same questions answered by AI alone and by AI supported by GuruDev, with questions and criteria frozen before modelling.

## Business model

- **License:** GuruDev License 1.0, Hubstry's own license. Non-commercial use is permitted under the conditions set out in the [LICENSE](LICENSE) file ([English translation](LICENSE_EN), for information only). Commercial use is subject to a written agreement with the rights holder.
- **Rule packages per domain** (planned), maintained and updated by subscription.
- **Validator as a service** (planned), through an API, and installation in the client's environment.
- **Deployment and consulting** in regulated domains.

## Positioning

GuruDev aims at the intersection of four categories: formal verification of AI outputs, rules as code, semantic representation layers, and agent governance and validation. The differentiator under development is the combination of rules and evidence on Brazilian regulation, in Portuguese, with an explicit indeterminate status and a sign model not limited to text.

## Operating principles

- **AI as observer, not authority:** AI explains the verdict by citing the recorded evidence, without being able to change it.
- **Human decision:** human authorization and accountability throughout the cycle (human-in-the-loop).
- **Claims proportional to maturity:** product hypotheses are treated as hypotheses until they are measured.

## How to engage

**Contact:** [guilhermemachado.ceo@hubstry.dev](mailto:guilhermemachado.ceo@hubstry.dev) · [hubstry.dev](https://www.hubstry.dev)

Hubstry Deep Tech is a pre-seed startup based in Rio de Janeiro, Brazil.

---

## Vision and future goals

This section describes where the project is heading. What the current version does is under [Features](#features-v120).

GuruDev integrates linguistics, artificial intelligence, epistemology, and software engineering with the goal of creating a multimodal and semantic paradigm, aligned with the demands of the next generation of computational systems. Ontological blocks, grammatical cases and semantic annotations are already part of the syntax; multimodal types and interoperability with languages other than Python are goals.

The central idea is to make meaning explicit in the code itself. Today, the language classifies code through the GuruMatrix. The goal is for entities, rules and interpretation context to be represented and verified by it as well, instead of remaining implicit to the machine.

### Verification of rules and AI outputs

The goal is to represent rules, entities and signs and to verify, with traceable evidence, whether the outputs of AI systems comply with them. The semantic validator is the next milestone.

The repository already includes a demonstration in this direction, the [Evidence Gate](evidence_gate/README.md) (in Portuguese): the AI model answers by quoting the source, Python checks whether each quotation exists in the text, and a policy written in GuruDev decides the verdict. It checks where the text comes from, not whether the information is true.

### Intended applications

- **Cybersecurity**: use ontological blocks and constitutional containment to restrict, at the semantic level, unauthorized interpretations of code. Not implemented yet.
- **Games**: build dynamic, adaptable rule systems for game engines, with multimodal types and rules declared in blocks. Not implemented yet.
- **Interoperability between languages**: subscripts can run Python inside ontological blocks, with an explicit option (`--allow-python-subescrita`). Other languages are planned, with no implementation yet.
- **Verifiable AI**: use rules and entities declared in the language as a reference for verifying model outputs. The Evidence Gate is the existing demonstration.

---

## Installation

```bash
git clone https://github.com/Hubstry-DeepTech/gurudev-core.git
cd gurudev-core
pip install -e .
```

Requires Python 3.10+ and PLY (Python Lex-Yacc).

---

## Usage

```bash
# Run a .guru file
gurudev run examples/ontologico.guru

# Run control flow examples
gurudev run examples/fluxo.guru

# Run tests
python -m pytest tests/ -v
```

---

## Features (v1.2.0)

This is version `1.2.0` of the language. GVM v0.1 and the GuruByte format are versioned separately. Changes that may affect existing programs are listed in the [changelog](CHANGELOG.md) (in Portuguese), as are the [getting-started guide](docs/GUIA_INICIO.md), the [language reference](docs/REFERENCIA_LINGUAGEM.md) and the [traceability table](docs/RASTREABILIDADE.md), which shows what is implemented, partial or only documented.

### Tools
- **Command line**: `gurudev run`, `check` (checks without running), `matriz` (shows the GuruMatrix classification), `compilar`, `executar`, `repl`, `test`
- **Modules**: `importar "path.guru" como name;`
- **Files, arguments and exit code**: `ler_arquivo()`, `escrever_arquivo()`, `anexar_arquivo()`, `arquivo_existe()`, `args()`, `sair()`
- **GuruMatrix**: five axes that classify code without changing program results
- **Interpreter**: `gurudev run` is the complete runtime and executes the whole language. It does not isolate the program from the computer: see [security limits](docs/REFERENCIA_LINGUAGEM.md#limites-de-segurança) (in Portuguese)
- **Compiler and GVM v0.1**: `compilar` produces a `.gurub` file and `executar` runs it on the virtual machine. The GVM runs a subset of the language: classes, `super`, modules (`importar`), `tentar`/`capturar`, error compensation, `paralelo`, subscripts and `em` run only in the interpreter, and the compiler rejects them with the line number

### Language
- **Types**: Int, Float, String, Bool, Void, Array, Object, Funcao, and user classes. Multimodal types (Formula, Temporal, Imagem, Audio, Video, Tabela, Grafo) are documented but not implemented
- **Grammatical cases**: NOM, VOC, ACU, DAT, GEN, INS, LOC, ABL. `VOC`, `DAT`, `ABL`, `INS` and `ACU` have an effect at run time; `NOM`, `GEN` and `LOC` are accepted with no effect
- **Bilingual aliases**: `se`/`if`, `senao`/`else`, `enquanto`/`while`, `para`/`for`, `retorna`/`return`
- **1.2.0 library**: `div_inteira()` (exact integer division, `Int` only), `formatar_numero()` (fixed decimal places; not for accounting), `eh_numero()` (numeric text test), `escrever_erro()` (writes to standard error) and `ler_entrada_toda()` (reads standard input to the end)
- **Compound assignment**: `+=`, `-=`, `*=` and `/=` on variables, list items, object keys and attributes; the target is evaluated once
- **Error handling**: `tentar { ... } capturar (erro) { ... }` (try/catch) catches language errors and exposes `erro.mensagem`, `erro.linha` and `erro.arquivo`; it does not catch `sair()` or recursion overflow, and it does not undo changes made before the error

### Control Flow
- **se / senao_se / senao** (if / elif / else) with unlimited elif chaining
- **enquanto** (while) with break/continue
- **para** (C-style for) with initialization, condition, and increment
- **quebra / continua** (break / continue)

### Functions
- Definition with grammatical case: `NOM funcao calcular(Int x, Int y) -> Int { ... }`
- Required and optional parameters with default values (Tesniere's valence)
- Return type with arrow: `-> Int`, `-> String`, etc.
- Return: `return` / `retorna`
- Semantic annotation (Buhler): `#sem: puro`, `#sem: efeito`, `#sem: expressao`. It is an annotation only: it is not checked and does not guarantee purity
- Built-in functions: `escrever()`, `tipo_de()`, `tamanho()`, `hash()`, `converter_int()`, etc.

### Classes and Objects
- Class definition with inheritance (`extends`) and interfaces (`implements`)
- Methods with `this` / `isto`
- Instantiation and method calls

### Ontological Triple Block
- Overscript with level, root, key, ontology: it declares the classification of the block and does not change the result
- Native GuruDev code (`¡codigo!` ... `!/codigo!`)
- Python subscripts, only with `--allow-python-subescrita`; other languages are planned
- Error compensation: alternative code that runs when the code of the block fails

### General Theory of Function (Linguistic Foundation)
- **Tesniere (Valence)**: Required parameters (actants) and optional with default (circumstants)
- **Buhler (Organon)**: Semantic annotation of functions with `#sem:` (pure/effect/expression); annotation only, not checked
- **Wilmet (Instituted relation)**: Grammatical case on definition = nature of the relation

---

## Quick Examples

### Control Flow
```gurudev
Int grade = 75;
if (grade >= 90) {
    escrever("A");
} senao_se (grade >= 70) {
    escrever("B");
} senao {
    escrever("F");
}
```

### Optional Parameters (Tesniere)
```gurudev
// name = actant (required), greeting = circumstant (optional)
funcao greet(String name, String greeting = "Hello") {
    escrever(greeting + ", " + name + "!");
}
greet("World");        // Hello, World!
greet("World", "Oi");  // Oi, World!
```

### Semantic Classification (Buhler)
```gurudev
#sem: puro
funcao fibonacci(Int n) -> Int {
    if (n <= 1) { return n; }
    return fibonacci(n - 1) + fibonacci(n - 2);
}

#sem: efeito
funcao save_data(String file, String content) {
    // side-effect action
}
```

---

## Repository Structure

```
gurudev-core/
  gurudev/
    lexer/gurudev_lexer.py   - PLY lexer with 9+ states
    parser.py                - PLY parser with full grammar
    ast_nodes.py             - AST nodes (dataclasses)
    interpreter.py           - Tree-walker interpreter + quantum dispatch + R⁶
    gurumatrix.py            - GuruMatrix: axes, coordinates and queries
    compilador.py            - Compiler from the AST to the intermediate representation
    ir.py                    - Intermediate representation and structural checks
    gurub.py                 - Reading and writing .gurub files
    gvm.py                   - GVM v0.1 virtual machine
    sistema.py               - Files, arguments, exit code and permissions
    semantic_analyzer.py     - Alexandria integration (subscript analysis)
    quantum_result.py        - Probabilistic QuantumResult (counts, collapse)
    cli.py, repl.py          - Command line and interactive mode
  alexandria/
    __init__.py              - v0.3.0, 18 exported names, 9 of them classes
    cli.py                   - Alexandria CLI (compare, translate, etc.)
    core/
      analyzer.py            - LanguageAnalyzer (23 languages)
      translator.py          - CodeTranslator (experimental)
      type_mapper.py         - TypeMapper
      bridge.py              - LanguageBridge / BridgeManager (prototype, simulated connection)
      quantum_comparator.py  - QuantumComparator + ConsistencyChecker (ρ₁-ρ₆)
      quantum_interface.py   - Delegation classifier (TipoDelegacao, AUSENTES_QUANTICO)
    data/
      programming_languages.json  - 23 classical languages
      quantum_languages.json      - 8 quantum languages (ρ₁-ρ₆)
      quantum_algorithms.json     - 4 algorithms (Shor, Grover, VQE, QAOA)
      classical_quantum_pairs.json - 10 classical-quantum pairs
  experiments/
    piroot_vqe/             - PiRoot-VQE experiment (academic deliverable)
      piroot_vqe.py         - PiRootVQEExperiment + barren plateau detection
      barren_plateau_test.py - Semantic barren plateau detection
      README.md             - Full academic documentation
  examples/                  - GuruDev example scripts
  tests/                     - Automated tests (pytest)
  assistente/                - Language assistant (demo server)
  diferencial/               - Interpreter versus GVM comparison
  fuzz/                      - Mass testing
  docs/                      - Guide, reference, grammar and whitepapers
  pyproject.toml             - Package configuration
  LICENSE                    - GuruDev License 1.0
  LICENSE_EN                 - English translation of the license
```

---

## Quantum — Quantum Computing Vertical

The quantum functionality uses computer simulation. The current version does not compile for quantum hardware and does not run on quantum processors.

GuruDev Core integrates a quantum computing research vertical, based on Machado (2026b) — [DOI: 10.5281/zenodo.18776462](https://doi.org/10.5281/zenodo.18776462):

- **Demonstrated isomorphisms:** identical tensor product between significance vectors and quantum states; canonical bijection between 64 binary profiles and 6-qubit computational basis
- **Formalized analogies:** entanglement as instance of compensation (ρ₆), no-cloning theorem as equivalence limit (ρ₃), decoherence as hermeneutic convergence
- **Proposed extension:** quantum significance profiles with superposition and collapse upon evaluation
- **8 open problems** with testability criteria

### Quantum Vertical Implementation (4 Phases Completed)

| Phase | Module | Commit | Tests | Description |
|-------|--------|--------|-------|-------------|
| 1 | Alexandria Quantum Data | `897acb2` | +31 | 8 languages, 4 algorithms, 10 classical-quantum pairs, QuantumComparator |
| 2 | Quantum Interface | `17b8cf5` | +59 | TipoDelegacao (4 types), AUSENTES_QUANTICO, ρ₁-ρ₆ classification |
| 3 | Quantum Dispatch | `fa07956` | +50 | dispatch_quantico(), QuantumResult, R⁶ hexarelational in interpreter |
| 4 | PiRoot VQE | `f968903` | +88 | Academic experiment, barren plateau detection via ρ₅ |

**The proposal is for GuruDev to be the semantic protocol of the classical-quantum interface**, like TCP/IP for networks: to govern semantic delegation, not to execute quantum computation.

> No variant of quantum mysticism is tolerated. All connections are mathematical, with declared limits.

Full documentation: [`docs/VERTICAL_QUANTICA.md`](docs/VERTICAL_QUANTICA.md) | [`docs/VERTICAL_QUANTICA_EN.md`](docs/VERTICAL_QUANTICA_EN.md) | [`experiments/piroot_vqe/README.md`](experiments/piroot_vqe/README.md)

---

<!-- ALEXANDRIA_SECTION_START -->

## Alexandria — Interoperability and Comparative Programming Library

**Alexandria** (v0.3.0) is GuruDev Core's integrated comparative programming, semantic analysis, and language interoperability research library. It provides weighted comparisons between languages, type mapping, experimental code translation, and, as of Phase 1, **hexarelational quantum profiles** based on the ρ₁-ρ₆ algebra from Machado (2026b).

### Modules

| Module | Class | Function |
|---|---|---|
| `core.analyzer` | `LanguageAnalyzer` | Weighted comparative analysis (23 classical languages) |
| `core.translator` | `CodeTranslator` | Experimental translation by pattern replacement (Python→JavaScript, JavaScript→Python and Python→Rust); the result may not be valid code |
| `core.type_mapper` | `TypeMapper` | Type mapping (Python→JavaScript, Python→Rust and JavaScript→Python) |
| `core.bridge` | `LanguageBridge` | Prototype of a bridge between languages; connection and responses are simulated |
| `core.quantum_comparator` | `QuantumComparator` | Comparison via ρ₁-ρ₆ hexarelational profiles |
| `core.quantum_comparator` | `ConsistencyChecker` | Chain validation ρ₆⇒ρ₅⇒...⇒ρ₁ |

### Alexandria Quantum (Phase 1)

Based on DOI [10.5281/zenodo.18776462](https://doi.org/10.5281/zenodo.18776462), Alexandria Quantum adds:

- **`quantum_languages.json`** — 8 quantum languages with hexarelational conjectural profiles (ρ₁-ρ₆)
- **`quantum_algorithms.json`** — 4 algorithms (Shor, Grover, VQE, QAOA) with profiles and `classificacao_tats`
- **`classical_quantum_pairs.json`** — 10 classical-quantum pairs with dominant ρ
- **`QuantumComparator`** — language/algorithm comparison via Euclidean distance, golden ratio norm (φ^k), and π√ transform
- **`ConsistencyChecker`** — validates the implication chain ρ₆⇒ρ₅⇒...⇒ρ₁ with 0.05 tolerance

### Quantum Interface (Phase 2)

- **`TipoDelegacao`** — 4 delegation types: EMERGENCIA (ρ₆>0.7), ANOMALIA (ρ₄>ρ₃), EQUILIBRIO (ρ₅>0.6), CONSERVACAO (ρ₅>=0.5)
- **`AUSENTES_QUANTICO`** — 4 architecturally absent operations
- **`classificar_delegacao()`** — priority cascade with ρ₁-ρ₆ profile classification

### Quantum Dispatch (Phase 3)

- **`dispatch_quantico()`** — quantum dispatch in interpreter (verification → classification → simulation)
- **`QuantumResult`** — probabilistic result with counts, Shannon entropy, collapse
- **R⁶ hexarelational** — computed alongside R⁵ when quantum paradigm detected

### PiRoot VQE (Phase 4)

- **`PiRootVQEExperiment`** — VQE scenario simulation with ρ₅ monitoring
- **`BarrenPlateauTest`** — barren plateau detection via ρ₅ degradation and entropy
- **`experiments/piroot_vqe/`** — independent academic deliverable

### Usage

```python
from alexandria import QuantumComparator, ConsistencyChecker

comp = QuantumComparator()

# Compare quantum languages
result = comp.compare_languages("Qiskit", "Cirq")
print(result.similarity_score)

# Check implication chain consistency
check = comp.check_consistency("Shor")  # False (anomaly: rho4 > rho3)
print(check['consistente'])

# Classical-quantum pair GuruDev-Silq
pair = comp.get_pair("GuruDev", "Silq")
print(pair['rho_dominante'])  # rho6
```

<!-- ALEXANDRIA_SECTION_END -->

---

## Official Links

- GuruDev Website: [hubstry.dev/gurudev-site](https://hubstry.dev/gurudev-site/)
- Repository: [github.com/Hubstry-DeepTech/gurudev-core](https://github.com/Hubstry-DeepTech/gurudev-core)

---

## License

GuruDev License 1.0, Hubstry's own license. Non-commercial use is permitted under the conditions set out in the [LICENSE](LICENSE) file ([English translation](LICENSE_EN), for information only). Commercial use is subject to a written agreement with the rights holder.

- **At no cost:** study, teaching, academic research, including at public universities, and non-commercial personal projects.
- **Evaluation by a private company:** at no cost for up to 60 days, in a test environment, with written confirmation from the rights holder, once per company.
- **With an agreement:** internal use by a company in production, integration into a product or service, offering as a service (SaaS), commercial redistribution and use by the public sector.

The license applies to the copies and versions made available by the rights holder under its terms. Earlier versions, and material published in the repository before it, follow the licenses under which they were published.

---

**Reprogram the world with semantics, intelligence, and resilience.**
(c) Hubstry-DeepTech - All rights reserved.
