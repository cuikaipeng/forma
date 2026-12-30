# AGENTS.md — forma Architecture Map

`forma` turns any code repository into living 3D architectural art so humans can judge AI-written code quality at a glance. Keep `forma` itself at **90+ beauty score** at all times.

## Directory Topology & Dependency Direction

Strict acyclic layering (`cli -> engine + themes -> analyzers -> model`):

```text
forma/model/       Layer 0  Pure IR dataclasses & status enums. STDLIB ONLY.
forma/analyzers/   Layer 1  Language scanners (Go/Py/TS/Swift/Rust/JVM/Generic). Imports ONLY model.
forma/themes/      Layer 2  Pluggable 3D visual renderers (`sdk/` + `galaxy/`, `tower/`, `bonsai/`, `city/`, `plan/`). Imports ONLY model.
forma/engine/      Layer 2  Graph, Tarjan cycles, scoring, MIT axiomatic metrics, 3D layout, diff, Git timeline. Imports model + analyzers.
forma/cli/         Layer 3  Thin argparse adapter & formatters. Wires engine + themes + model.
skill/forma/       Agent    Installable global SKILL.md + thin launcher script.
tests/             Guards   Unit tests + automated architecture boundary guardrails.
```

## NEVER List

- **NEVER** import `analyzers`, `engine`, `themes`, or `cli` from `forma/model/`.
- **NEVER** couple any theme in `forma/themes/` to `forma/analyzers/` or `forma/engine/`. Themes consume ONLY `FormaReport`.
- **NEVER** add third-party runtime dependencies to `forma` core (keep zero-dependency Python 3.9+ stdlib).
- **NEVER** let any Python source file exceed 450 LOC — split by responsibility instead.
- **NEVER** swallow exceptions silently (`except: pass` / bare `except:`).
- **NEVER** put `100vh` / `h-screen` on top-level containers in `embed` mode (`body.is-embed`).

## Golden References

- **Add a new language analyzer**: Follow `forma/analyzers/go_analyzer.py`, implement `LanguageAnalyzer`, register in `forma/analyzers/registry.py`.
- **Add a new 3D visual theme**: Copy `forma/themes/tower/` (`renderer.py` + `template.html`), consume `window.__FORMA_DATA__` (`FormaReport`), and register in `forma/themes/registry.py`. Zero edits needed in analyzers, engine, or skill.

## Verification Command

Before finishing any change, run:

```bash
python3 -m unittest discover -s tests -v && python3 -m forma inspect .
```
