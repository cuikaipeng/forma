---
name: forma
description: >-
  Turn any code repository into interactive 3D architectural art (Holographic
  Galaxy, Architectural Citadel, World-Tree Island, Night City, or Song-Dynasty
  Chinese Classical Architectural Plan with A1 export and Git timeline) with a
  deterministic 0-100 Beauty Score and MIT Axiomatic Design metrics so the user
  can judge AI-written code quality at a glance. Use when the user asks to
  visualize a codebase, take a star map / architecture / world-tree / cyber-city
  / Chinese blueprint / Git evolution snapshot ("拍张星图", "生成星系图",
  "看建筑图", "生命之树", "赛博城市", "古建图纸", "营造舆图", "Git演化时间轴",
  "评估代码工程水平/架构水平", "forma"), or compare code quality before and
  after refactoring.
---

# forma — Visual Code Architecture Evaluator

Use `forma`'s deterministic scanner and 3D renderers instead of ad-hoc code
reading or subjective scoring. Every scan produces reproducible metrics and
interactive 3D HTML from the exact same `FormaReport` IR.

## Available Themes

- `galaxy` (default) — **3D 全息星系**: Luminous stars, 3D vaulted comet arches,
  emerald guardrail rings, molten red giants for bloated monoliths, violet-red
  lightning for unshielded anomalies, and crimson knots for cycles.
- `tower` — **3D 全息圣城**: Stepped crystal spire with skyward plasma beam,
  subterranean glowing test foundation pilings, glass pavilions, leaning molten
  megablocks, cracked anomalies, and aerial skybridges.
- `bonsai` — **3D 圣树灵岛**: Floating mossy rock island with waterfalls &
  hanging roots, sculpted solid wooden trunk, sunlit god-rays, painterly
  bioluminescent canopy clouds, drooping amber burls, and leafless crimson blight.
- `city` — **3D 夜之城 NIGHT CITY**: Low-angle Night City skyline against a
  scanline-sliced Synthwave Cyber-Sun, obsidian skyscrapers with vertical neon
  signs, Twin-Monolith Core HQ with spinning 3D holo-cube, orthogonal maglev
  skyways, Kowloon megablocks, and CRT glitch blackouts.
- `plan` — **古建营造舆图（浅色手绘建筑图纸）**: Song-dynasty archival
  Xuan-paper ink-and-watercolor axonometric plan with Imperial Double-Eave Hall,
  multi-tier pagodas, malachite pavilions, ochre archives, grey-tile courtyards,
  jade moat, crimson seal stamp, MIT Axiomatic dual-axis readout, Git timeline
  scrubber, and one-click `Export A1` (2400×1520 PNG) poster download.

## Workflow 1: Visualize a Repository (Inline 3D Preview)

1. Run the deterministic launcher script against the target local directory **or online GitHub repository** (`https://github.com/owner/repo`, `/tree/<branch>`, or `owner/repo`):

   ```bash
   python3 ./scripts/run_forma.py <repo_path_or_github_url> --theme <galaxy|tower|bonsai|city|plan> --embed -o /tmp/forma-<repo>-<theme>.html
   ```

   To include Git evolution timeline playback across historical commits (local or remote):

   ```bash
   python3 ./scripts/run_forma.py timeline <repo_path_or_github_url> --theme plan -n 8 --embed -o /tmp/forma-<repo>-timeline.html
   ```

   *(Resolve `./scripts/run_forma.py` relative to this skill directory.)*

2. Read the terminal summary printed by `run_forma.py` (exact Beauty Score,
   5-dimension breakdown, and top hotspots).

3. To display the interactive 3D art inline in Antigravity chat:
   - Read `/tmp/forma-<repo>-<theme>.html` and write it into
     `<Artifact Directory Path>/<repo>-<theme>.html` using your native file
     creation tool with `UserFacing: true` and `RequestFeedback: false`.
   - Embed it in your response using:
     `<agent-embed src="file:///<Artifact Directory Path>/<repo>-<theme>.html"></agent-embed>`
   - Also link the file so the user can open it full-screen.

   *(If the user prefers opening directly in an external browser, omit `--embed`
   and pass `--open` instead.)*

4. Explain the result in **plain, zero-jargon language**:
   - Lead with the 3-second verdict: Beauty Score (`XX/100`), grade, and what
     looks clean vs. what pulls the picture off-balance.
   - Highlight only the top 1–3 visual hotspots (path + clickable file link) and
     tell the user they can drag to rotate 360° and click **「瘦身蜕变」** /
     **「重塑天际线」** to preview the refactored state.
   - Offer to slim down those specific hotspots right away.

## Workflow 2: Before / After Refactoring Gate (`diff`)

1. **Before AI edits**: Save a baseline snapshot:

   ```bash
   python3 ./scripts/run_forma.py inspect <repo_path> --snapshot <repo_path>/.forma/baseline.json
   ```

2. **After AI edits**: Diff against the baseline and regenerate the 3D view:

   ```bash
   python3 ./scripts/run_forma.py diff <repo_path>/.forma/baseline.json <repo_path>
   ```

3. Report the score delta (`+X` / `-X`), whether any cycle or bloated hotspot
   appeared or healed, and render the updated 3D HTML if visual changes occurred.

## Rules

- **Never invent or adjust scores by hand**: always report the exact numbers
  emitted by `run_forma.py`.
- **Never skip directly to manual code-only reviews** when the user asks for a
  visual judgment — always generate the 3D artwork first.
- Keep explanations free of dense engineering jargon unless the user asks for
  technical metrics.
