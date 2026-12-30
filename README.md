<div align="center">

# forma

**Judge AI-written code by its beauty — turn any repository into living 3D architectural art.**

<p>
  <strong>English</strong> · <a href="./README.zh-CN.md">简体中文</a>
</p>

<p>
  <img src="https://img.shields.io/badge/python-3.9%2B-3776ab?style=flat-square&logo=python&logoColor=white" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/dependencies-zero%20(stdlib%20only)-2d6a5b?style=flat-square" alt="Zero Dependencies" />
  <img src="https://img.shields.io/badge/self--score-97%2F100%20·%200%20cycles-c89b3c?style=flat-square" alt="Self-Score 97/100" />
  <img src="https://img.shields.io/badge/license-MIT-4a4134?style=flat-square" alt="MIT License" />
</p>

<br />

<img src="./docs/assets/theme-plan.png" alt="forma Classical Chinese Architectural Plan (plan theme) with MIT Axiomatic Design gauge and Git Evolution Timeline" width="100%" />

<p><em><code>forma timeline . -t plan --open</code> — Song-dynasty archival Xuan-paper blueprint with semantic Chinese architecture, crimson score seal, MIT Axiomatic Design dual-axis gauge, live Git history scrubber, and one-click A1 poster export.</em></p>

</div>

---

## Why `forma`?

Modern AI coding agents are remarkably good at making **local** code look neat — clean naming, tidy comments, passing lint. Reviewing files line-by-line can easily miss **structural rot**: god objects quietly absorbing hundreds of methods, circular dependency knots, and sprawling unshielded modules.

**Software architecture is architecture.** When you project a repository's real dependency graph, module weights, cycle knots, and test coverage into 3D form, you can judge engineering quality in **three seconds**:

- **Well-engineered repositories** naturally form balanced, symmetrical, radiant structures — orderly imperial courtyards, crystalline spires, serene orbital systems, and deep-rooted canopies.
- **Bloated or decaying repositories** immediately expose visual flaws — cantilevered illegal megablocks pulling stress arches across the skyline, leaning molten giants, drooping amber resin burls, and red glitch blackouts.

---

## Five Pluggable 3D Themes

Every theme is driven by the exact same deterministic `FormaReport` Intermediate Representation (`1 core + N themes`). All views are **100% offline self-contained HTML**, interactive at 60 FPS (360° drag, hover/click inspection, Real vs. Ideal refactoring morph, Git timeline playback, and one-click high-DPI poster export).

| **Holographic Galaxy (`galaxy`)** | **Holographic Citadel (`tower`)** |
| :---: | :---: |
| <img src="./docs/assets/theme-galaxy.png" alt="forma galaxy theme" width="100%" /> | <img src="./docs/assets/theme-tower.png" alt="forma tower theme" width="100%" /> |
| Luminous core stars, vaulted 3D comet bridges, emerald guardrail rings, red-giant monoliths, and high-voltage risk arcs. | Stepped crystal spires with skyward plasma beams, subterranean glowing test foundations, leaning molten towers, and 3D shield walls. |

| **World-Tree Island (`bonsai`)** | **Night City (`city`)** |
| :---: | :---: |
| <img src="./docs/assets/theme-bonsai.png" alt="forma bonsai theme" width="100%" /> | <img src="./docs/assets/theme-city.png" alt="forma city theme" width="100%" /> |
| Floating mossy sanctuary island with waterfalls & hanging roots, solid wooden trunk, sunlit god-rays, painterly foliage clouds, drooping resin burls, and leafless blight. | Low-angle urban skyline silhouetted against a Synthwave Cyber-Sun, obsidian skyscrapers with vertical neon signs, twin-monolith HQ with spinning 3D holo-cube, and orthogonal maglev skyways. |

And the flagship light-mode theme shown at the top:

- **`plan` — Classical Chinese Architectural Plan (*Yingzao Fashi* / 《营造舆图》)**: Archival Xuan-paper ink-and-watercolor axonometric blueprint mapping semantic roles to traditional Chinese typologies — Imperial Double-Eave Hall (`core`), multi-tier flying-eave pagodas (`infra`/`hub`), malachite waterside pavilions (`ui`), ochre archive halls (`data`), gatehouses (`cli`), grey-tile courtyards (`leaf`), jade moat (`tests` & arch guard), crimson seal stamp, and **one-click 2400×1520 A1 poster PNG export**.

---

## Key Features

- **Zero-Dependency Deterministic Core** — Pure Python 3.9+ standard library (`dependencies = []`). Scans local directories or online GitHub/Git repositories in seconds with 100% reproducible scores.
- **Analyze Online GitHub Repos Directly** — Pass any `https://github.com/owner/repo`, `/tree/<branch>`, SSH URL, or `owner/repo` shorthand; `forma` performs an ephemeral shallow clone and cleans up automatically.
- **Multi-Language Static Analyzers** — Built-in scanners for **Go, TypeScript / JavaScript, Python, Swift, Rust, Java / Kotlin**, plus a generic fallback analyzer.
- **0–100 Beauty Score + MIT Axiomatic Design** — Transparent 5-dimension scoring paired with Nam P. Suh's two design axioms: **Independence** (decoupling & acyclicity) and **Information Quality** (low entropy, bounded size & test shields).
- **Real vs. Ideal Refactoring Morph** — Toggle one button in any 3D view to watch bloated giants split into balanced companion modules and preview the projected score lift.
- **Non-Destructive Git Evolution Timeline (`forma timeline`)** — Samples historical commits via `git archive` in temporary directories (never modifying your working tree or Git index) to replay how your architecture evolved — or decayed under VibeCoding.
- **One-Click High-DPI Poster / A1 Export** — Export crisp 2400×1520 archival A1 blueprints (`plan`) or 2048×1280 gallery posters (`galaxy`, `tower`, `bonsai`, `city`) ready for READMEs, design reviews, and social posts.
- **Before / After Refactoring CI Gate (`forma diff`)** — Capture a JSON snapshot before an AI agent edits your codebase and verify afterward with `--fail-on-drop`.
- **Installable AI Agent Skill** — Ships with a global `SKILL.md` compatible with Antigravity, Claude Code, Codex, Cursor, and any `.agents/skills` harness.

---

## Quick Start

### Run Directly (Zero Install)

```bash
git clone https://github.com/cuikaipeng/forma.git
cd forma

# Generate a Classical Chinese Architectural Plan and open in your browser
python3 -m forma . -t plan --open

# Analyze an online GitHub repository directly (auto shallow-clone & cleanup)
python3 -m forma https://github.com/cuikaipeng/forma -t plan --open
python3 -m forma cuikaipeng/forma -t city --open

# Replay Git evolution across 10 sampled historical commits (local or remote!)
python3 -m forma timeline https://github.com/owner/repo -t plan -n 10 --open

# Fast terminal health inspection (no HTML written)
python3 -m forma inspect /path/to/your/repo

# List all available themes
python3 -m forma themes
```

### Install the `forma` CLI

```bash
pip install -e .
```

Then run `forma` from any directory:

```bash
forma /path/to/repo -t plan --open      # Classical Chinese Archival Plan (light)
forma /path/to/repo -t galaxy --open    # Holographic Galaxy
forma /path/to/repo -t tower --open     # Holographic Citadel
forma /path/to/repo -t bonsai --open    # World-Tree Island
forma /path/to/repo -t city --open      # Night City

# Scan any online GitHub repo (supports full URL, /tree/<branch>, --ref, or owner/repo)
forma https://github.com/owner/repo -t plan --open
forma owner/repo -t galaxy --open
forma timeline https://github.com/owner/repo -t plan -n 8 --open

# Add Git timeline playback to any local or remote theme
forma timeline /path/to/repo -t plan -n 8 --open
forma /path/to/repo -t city --timeline 8 --open
```

### Before / After AI Refactoring Gate (`forma diff`)

```bash
# 1. Capture a baseline snapshot before an AI coding session
forma inspect . --snapshot .forma/baseline.json

# 2. Verify architectural health after edits (exits with code 2 on score drop or new cycles)
forma diff .forma/baseline.json . --fail-on-drop
```

### Sample Terminal Output (`forma inspect .`)

```text
forma · forma
  美感评分 : 97/100 (璀璨秩序 · Radiant Order)  → 瘦身潜力: 97/100
  公理双轴 : 独立性(Independence) 100/100  ·  信息纯度(Information) 94/100
  形态速览 : 13 模块 · 26 连线 · 0 循环死结 · 3,959 行 (python(3,959))
  护盾状态 : 测试覆盖 88% (15 测试) · 已开启架构门禁
```

---

## Use with AI Coding Agents (Agent Skill)

Install the bundled `forma` skill globally (`~/.gemini/config/skills/forma`, `~/.agents/skills/forma`, and `~/.local/bin/forma`):

```bash
./scripts/install_skill.sh
```

Once installed, simply ask your coding agent in any repository:
- *"Visualize this codebase's architecture with forma"*
- *"Generate a Chinese classical architectural blueprint for this repo"*
- *"Show me the Git evolution timeline of this project"*
- *"Diff our architecture score before and after this refactor"*

The agent automatically invokes `forma`'s deterministic scanner and renders interactive 3D previews without guessing or hand-waving metrics.

---

## Scoring Methodology

`forma` computes a transparent **0–100 Beauty Score** across five deterministic dimensions, and projects them onto **MIT Axiomatic Design's** two foundational axioms:

| Dimension | Max | What It Measures | MIT Axiom Mapping |
| :--- | :---: | :--- | :--- |
| **Order & Acyclicity** | 25 | Tarjan SCC circular dependency knots, excessive fan-out coupling | **Axiom 1: Independence** |
| **Core Cohesion & Layering** | 15 | Clean pure core, balanced layering depth, anti-over-fragmentation | **Axiom 1: Independence** |
| **Balance & Modularity** | 25 | Module LOC concentration, oversized files, cross-file god objects | **Axiom 2: Information Quality** |
| **Protection & Guardrails** | 20 | Test-shield coverage ratio, architectural boundary tests | **Axiom 2: Information Quality** |
| **Purity & Hygiene** | 15 | Silent error swallowing, escape hatches (`any`/`unsafe`), panics, debris | **Axiom 2: Information Quality** |

---

## Architecture & Extensibility

`forma` dogfoods itself on every test run and enforces a **90+ Beauty Score** and **0 circular dependencies** via automated architecture boundary guardrails ([tests/test_architecture.py](./tests/test_architecture.py)):

```text
cli  ──▶  engine + themes  ──▶  analyzers  ──▶  model (stdlib only)
```

| Layer | Directory | Responsibility | Dependency Rule |
| :---: | :--- | :--- | :--- |
| **0** | [`forma/model/`](./forma/model) | Pure IR dataclasses (`FormaReport`, `AxiomaticMetrics`, `TimelineFrame`) | Python stdlib only |
| **1** | [`forma/analyzers/`](./forma/analyzers) | Go / Py / TS / Swift / Rust / JVM / Generic static scanners | Imports only `model` |
| **2** | [`forma/engine/`](./forma/engine) | Dependency graph, Tarjan cycles, scoring, MIT axiomatic roles, 3D layout, diff, Git timeline | Imports `model` + `analyzers` |
| **2** | [`forma/themes/`](./forma/themes) | Pluggable 3D renderers (`sdk/` + `plan/`, `galaxy/`, `tower/`, `bonsai/`, `city/`) | Imports only `model` |
| **3** | [`forma/cli/`](./forma/cli) | Thin `argparse` CLI & terminal formatters | Wires `engine` + `themes` + `model` |

### Add a Custom 3D Theme in 2 Steps

1. Copy [`forma/themes/tower/`](./forma/themes/tower) (`renderer.py` + `template.html`), consume the injected `FormaReport` JSON, and keep it decoupled from `analyzers` and `engine`.
2. Register your renderer in [`forma/themes/registry.py`](./forma/themes/registry.py) via `register_theme(...)`. Zero changes needed anywhere else.

### Add a New Language Analyzer in 2 Steps

1. Follow [`forma/analyzers/go_analyzer.py`](./forma/analyzers/go_analyzer.py) to implement `LanguageAnalyzer`.
2. Register it in [`forma/analyzers/registry.py`](./forma/analyzers/registry.py).

---

## Development & Verification

```bash
python3 -m unittest discover -s tests -v && python3 -m forma inspect .
```

Contributions — especially new pluggable 3D visual themes and language analyzers — are warmly welcome! Please ensure all unit tests and architectural boundary checks pass before opening a PR.

## License

Released under the [MIT License](./LICENSE).
