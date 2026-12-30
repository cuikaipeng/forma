<div align="center">

# forma

**凭美感一眼判断 AI 代码工程水平——把任意代码仓库变成可 360° 交互的 3D 建筑艺术。**

<p>
  <a href="./README.md">English</a> · <strong>简体中文</strong>
</p>

<p>
  <img src="https://img.shields.io/badge/python-3.9%2B-3776ab?style=flat-square&logo=python&logoColor=white" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/依赖-零第三方依赖%20(纯标准库)-2d6a5b?style=flat-square" alt="零第三方依赖" />
  <img src="https://img.shields.io/badge/自身美感分-97%2F100%20·%200%20循环死结-c89b3c?style=flat-square" alt="自身美感分 97/100" />
  <img src="https://img.shields.io/badge/license-MIT-4a4134?style=flat-square" alt="MIT License" />
</p>

<br />

<img src="./docs/assets/theme-plan.png" alt="forma 古建营造舆图（plan 主题）：宣纸界画、MIT 公理双轴评分与 Git 演化时间轴" width="100%" />

<p><em><code>forma timeline . -t plan --open</code> — 宋代界画宣纸古建营造图：按模块语义自动映射太和正殿、飞檐宝塔、青绿水榭与青瓦四合院，内置朱砂评分方印、MIT 公理双轴仪表、Git 演化时间轴与一键导出 A1 高清图卷。</em></p>

</div>

---

## 为什么做 `forma`？

AI 写代码极其擅长把**局部**写得漂漂亮亮——命名工整、注释齐全、Lint 全绿。只靠逐行 Review 很容易被表象迷惑，不知不觉就会长出几百个方法的上帝对象、剪不断理还乱的循环依赖，以及毫无测试保护的臃肿巨块。

**软件架构本质上也是建筑学。** 只要把代码仓库真实的模块边界、依赖拓扑、循环死结、体量比例与测试护盾投射到 3D 空间，**三秒就能看出工程水准**：

- **高水平工程**天然呈现出匀称、通透、有秩序的美感——中轴分明的唐宋坊市殿阁、璀璨对称的全息星盘、深桩稳固的水晶圣城、枝繁叶茂的浮空灵树；
- **腐化失衡工程**瞬间暴露出刺眼的视觉瑕疵——叠床架屋抛射朱砂压力弧线的违建巨阁、把重心扯歪的红巨星与倾斜熔岩巨厦、压弯粗枝的树瘤，以及断电闪红的故障黑区。

---

## 五套可插拔 3D 视觉画风

所有画风共享同一套确定性中间表示 `FormaReport` IR（**1 个确定性内核 + N 个可插拔画风**）。生成的 HTML **100% 离线自包含**，60 FPS 流畅交互（360° 拖拽环视、悬停/点击诊断、真实态 vs 理想修缮一键变形、Git 历史回放，以及一键导出高清海报 PNG）。

| **3D 全息星系（`galaxy`）** | **3D 全息圣城（`tower`）** |
| :---: | :---: |
| <img src="./docs/assets/theme-galaxy.png" alt="forma galaxy 全息星系" width="100%" /> | <img src="./docs/assets/theme-tower.png" alt="forma tower 全息圣城" width="100%" /> |
| 黄金核心恒星、3D 拱形彗星光桥、翡翠护盾轨道环、熔岩红巨星巨块与紫红高压电弧。 | 冲天光柱中央圣塔、地下发光测试深桩、水晶玻璃建筑群、倾斜熔岩巨厦与立体翡翠护盾墙。 |

| **3D 圣树灵岛（`bonsai`）** | **3D 夜之城（`city`）** |
| :---: | :---: |
| <img src="./docs/assets/theme-bonsai.png" alt="forma bonsai 圣树灵岛" width="100%" /> | <img src="./docs/assets/theme-city.png" alt="forma city 夜之城" width="100%" /> |
| 带双道灵瀑与垂瀑灵根的浮空苔藓岩岛、实体雕塑树干、丁达尔体积光、笔触叶冠云团、垂枝树瘤与无叶枯枝。 | 低角宽屏天际线背靠横纹赛博烈日、黑曜石高楼与竖向霓虹灯牌、双子巨企全息魔方与正交磁浮高架桥。 |

以及顶部展示的旗舰浅色印刷级画风：

- **`plan` — 古建营造舆图（宋代界画 · 宣纸手绘建筑图纸）**：温润古宣纸纹理、双线书画图框、罗盘方位标、左侧 `F1–F6` 标高尺与朱砂评分方印；按模块语义自动映射**重檐庑殿正殿**（`core`）、**石青飞檐宝塔**（`infra`）、**青绿歇山顶水榭**（`ui`）、**赭石藏经阁**（`data`）、**城门箭楼**（`cli`）、**青瓦四合院**（叶子模块）、**玉带护城河**（测试与架构门禁），并支持**一键导出 2400×1520 展板级 A1 宣纸图卷 PNG**。

---

## 核心特性

- **零第三方依赖确定性内核** — 纯 Python 3.9+ 标准库（`dependencies = []`），支持本地目录与线上 GitHub/Git 仓库，秒级扫描、分数完全可复现。
- **直接分析线上 GitHub 仓库** — 支持传入 `https://github.com/owner/repo`、`/tree/<branch>`、SSH 地址或 `owner/repo` 简写；自动临时浅克隆、出图后自动清理临时目录。
- **多语言静态分析器** — 内置 **Go / TypeScript & JavaScript / Python / Swift / Rust / Java & Kotlin** 扫描器及通用语言兜底。
- **0–100 美感评分 + MIT 公理设计双轴** — 透明的五维中文评分，同时映射到 MIT 公理设计（Axiomatic Design）两大公理：**独立性（Independence）**与**信息纯度（Information Quality）**。
- **「真实态 vs 理想修缮」一键变形对比** — 点击切换即可亲眼看到巨型失衡模块被拆解归位、护盾点亮后的黄金形态与预期提分。
- **非破坏性 Git 演化时间轴（`forma timeline`）** — 通过 `git archive` 在临时目录抽样历史提交（完全不碰工作区和暂存区），在图卷底部拖动或播放仓库从第一天到 `LIVE` 的架构生长与腐化轨迹。
- **一键高清海报 / A1 图纸导出** — 随时导出带完整图签、朱印与公理印记的 2400×1520 A1 图纸或 2048×1280 暗黑画廊海报，适合写入 README、架构评审与社交分享。
- **重构前后门禁对比（`forma diff`）** — AI 动工前拍一份 JSON 基准快照，改完直接比对分差与新增循环死结，支持 CI `--fail-on-drop`。
- **开箱即用的全局 Agent Skill** — 自带 `SKILL.md`，无缝接入 Antigravity、Claude Code、Codex、Cursor 及任意 `.agents/skills` 生态。

---

## 快速开始

### 1. 零安装直接运行

```bash
git clone https://github.com/cuikaipeng/forma.git
cd forma

# 生成当前仓库的「古建营造舆图」并在浏览器打开
python3 -m forma . -t plan --open

# 直接分析任意线上 GitHub 仓库（自动临时浅克隆并在扫描后清理）
python3 -m forma https://github.com/cuikaipeng/forma -t plan --open
python3 -m forma cuikaipeng/forma -t city --open

# 抽样 10 个历史 Git 提交，回放本地或线上仓库架构演化时间轴
python3 -m forma timeline https://github.com/owner/repo -t plan -n 10 --open

# 终端极速体检（不写 HTML）
python3 -m forma inspect /path/to/your/repo

# 查看所有可用画风
python3 -m forma themes
```

### 2. 安装全局命令 `forma`

```bash
pip install -e .
```

安装后可在任意仓库目录直接使用：

```bash
forma /path/to/repo -t plan --open      # 古建营造舆图（浅色宣纸界画）
forma /path/to/repo -t galaxy --open    # 3D 全息星系
forma /path/to/repo -t tower --open     # 3D 全息圣城
forma /path/to/repo -t bonsai --open    # 3D 圣树灵岛
forma /path/to/repo -t city --open      # 3D 夜之城 NIGHT CITY

# 直接扫描线上 GitHub 仓库（支持完整 URL、/tree/<分支>、--ref 或 owner/repo 简写）
forma https://github.com/owner/repo -t plan --open
forma owner/repo -t galaxy --open
forma timeline https://github.com/owner/repo -t plan -n 8 --open

# 为任意本地或线上主题开启 Git 演化时间轴
forma timeline /path/to/repo -t plan -n 8 --open
forma /path/to/repo -t city --timeline 8 --open
```

### 3. 验收 AI 改动前后对比（`forma diff`）

```bash
# 1. AI 动手前：保存基准快照
forma inspect . --snapshot .forma/baseline.json

# 2. AI 改完代码后：一眼验收有没有变丑（掉分或新增循环死结时返回退出码 2）
forma diff .forma/baseline.json . --fail-on-drop
```

### 终端报告示例（`forma inspect .`）

```text
forma · forma
  美感评分 : 97/100 (璀璨秩序 · Radiant Order)  → 瘦身潜力: 97/100
  公理双轴 : 独立性(Independence) 100/100  ·  信息纯度(Information) 94/100
  形态速览 : 13 模块 · 26 连线 · 0 循环死结 · 3,959 行 (python(3,959))
  护盾状态 : 测试覆盖 88% (15 测试) · 已开启架构门禁
```

---

## 接入 AI Coding Agent（全局 Skill）

运行一行安装脚本，即可把 `forma` 安装为全局 Skill（`~/.gemini/config/skills/forma`、`~/.agents/skills/forma` 及 `~/.local/bin/forma`）：

```bash
./scripts/install_skill.sh
```

之后在任意项目里，直接对 AI 说：
- *“给这个项目画一张古建营造图”*
- *“拍张星图看看这个仓库的工程水平”*
- *“生成这个仓库的 Git 架构演化时间轴”*
- *“对比一下刚才重构前后有没有变美”*

AI 会自动调用确定性内核生成 3D 交互图卷，并给出精准的失衡热点瘦身建议。

---

## 评分体系说明

`forma` 从五个完全透明的确定性维度计算 **0–100 美感分**，并聚合映射至 **MIT 公理设计（Axiomatic Design）** 的两大基本公理：

| 评估维度 | 满分 | 核心衡量指标 | MIT 公理映射 |
| :--- | :---: | :--- | :--- |
| **秩序度（Order）** | 25 | Tarjan 强连通分量循环死结、极端扇出耦合 | **公理一：独立性（Independence）** |
| **层次感（Cohesion）** | 15 | 中心内核纯净度、分层纵深节奏、反过度碎片化 | **公理一：独立性（Independence）** |
| **匀称度（Balance）** | 25 | 模块体量集中度、超长单文件、跨文件上帝对象 | **公理二：信息纯度（Information）** |
| **护盾度（Shield）** | 20 | 核心代码测试覆盖比例、自动架构边界门禁 | **公理二：信息纯度（Information）** |
| **纯净度（Purity）** | 15 | 吞异常比例、逃生舱（`any`/`unsafe`）、Panic 与历史残片 | **公理二：信息纯度（Information）** |

---

## 分层架构与二次扩展

`forma` 自身坚持吃自己的狗粮，通过自动化架构门禁测试（[tests/test_architecture.py](./tests/test_architecture.py)）始终保持 **90+ 美感分**与 **0 循环依赖**：

```text
cli  ──▶  engine + themes  ──▶  analyzers  ──▶  model（纯标准库）
```

| 层级 | 目录 | 职责 | 依赖约束 |
| :---: | :--- | :--- | :--- |
| **0** | [`forma/model/`](./forma/model) | 纯净 IR 数据结构（`FormaReport`、`AxiomaticMetrics`、`TimelineFrame`） | 仅 Python 标准库 |
| **1** | [`forma/analyzers/`](./forma/analyzers) | Go / Py / TS / Swift / Rust / JVM / 通用多语言扫描器 | 仅依赖 `model` |
| **2** | [`forma/engine/`](./forma/engine) | 依赖图、Tarjan 环检测、五维与 MIT 公理评分、3D 布局、Diff、Git 时间轴 | 依赖 `model` + `analyzers` |
| **2** | [`forma/themes/`](./forma/themes) | 可插拔 3D 渲染器（`sdk/` + `plan/`、`galaxy/`、`tower/`、`bonsai/`、`city/`） | 仅依赖 `model` |
| **3** | [`forma/cli/`](./forma/cli) | 轻薄 `argparse` 命令行适配器与终端格式化 | 装配 `engine` + `themes` + `model` |

### 两步扩展新 3D 画风

1. 参考 [`forma/themes/tower/`](./forma/themes/tower) 新建 `forma/themes/<your_theme>/renderer.py` + `template.html`，只消费注入的 `FormaReport` JSON，与扫描器零耦合；
2. 在 [`forma/themes/registry.py`](./forma/themes/registry.py) 中调用 `register_theme(...)` 即可生效。

### 两步新增语言扫描器

1. 参考 [`forma/analyzers/go_analyzer.py`](./forma/analyzers/go_analyzer.py) 实现 `LanguageAnalyzer` 接口；
2. 在 [`forma/analyzers/registry.py`](./forma/analyzers/registry.py) 中注册。

---

## 本地验证与开源协议

```bash
python3 -m unittest discover -s tests -v && python3 -m forma inspect .
```

欢迎提交 PR 贡献新的 3D 视觉主题或语言扫描器！提交前请确保全部单元测试与架构边界守卫通过。

本项目基于 [MIT License](./LICENSE) 开源。
