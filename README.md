<div align="center">

# 🃏 Poker GTO Trainer

**A professional Texas Hold'em trainer that teaches Game Theory Optimal (GTO) decision-making through interactive play, real-time strategy hints, and post-session analysis.**

![Main Window — 6-Max Table](docs/screenshots/01_main_6player_empty.png)

[![MIT License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org)
[![PyQt6](https://img.shields.io/badge/PyQt6-6.6+-orange.svg)](https://www.riverbankcomputing.com/software/pyqt/)
[![Release](https://img.shields.io/github/v/release/haowenzheng-art/poker-gto-trainer)](https://github.com/haowenzheng-art/poker-gto-trainer/releases)
[![Tests](https://img.shields.io/badge/tests-193%2F193%20passing-brightgreen.svg)](#-testing)
[![Coverage](https://img.shields.io/badge/coverage-85%25%2B-brightgreen.svg)](#-testing)
[![GitHub stars](https://img.shields.io/github/stars/haowenzheng-art/poker-gto-trainer)](https://github.com/haowenzheng-art/poker-gto-trainer/stargazers)

[English](#-overview) · [中文介绍](#-中文介绍) · [Quick Start](#-quick-start) · [Screenshots](#-screenshots) · [Documentation](#-documentation)

</div>

---

## 📖 Overview

Poker GTO Trainer is an **open-source** Texas Hold'em practice tool built around one idea: the best way to learn GTO isn't to stare at solver charts — it's to play hands and get told, in real time, whether your decision matches the GTO line, and what it cost you in EV.

When you sit down at a 6-Max or 9-Max ring-game table and the action gets to you, the **GTO panel** lights up with the recommended action, broken down as a mixed strategy (e.g. *Raise 70% / Call 30%*), plus the EV comparison against your best alternative. Five GTO-trained bots fill the other seats. After each hand, the **leak detector** silently catalogs your deviations across 4 dimensions (VPIP / PFR / AF / EV loss), and the **session report** rolls them up into a Markdown / HTML / PDF document you can review offline.

The strategy tables are **pre-computed** with TexasSolver (535 preflop + 2,602 postflop scenarios), so decisions are near-instant (~2 ms P95) — no waiting on a solver mid-hand. If a spot falls outside the pre-computed tables, the bot falls back to a Monte-Carlo equity estimate in <50 ms.

### Why this exists

Most training tools force you to choose between *real play* and *solver accuracy*. This one ships both:

| Use case | How |
|---|---|
| Practice the actual experience of playing a hand | Real client-style UI with animations, sounds, bet timer |
| Learn from solver-quality feedback | Real GTO strategy, not a healtheuristic chart |
| Quantify your leaks | 4-dimensional deviation detection, drift trends, EV-loss reports |
| Train against humans at your speed | 5 bots with the GTO mixed strategy — never exactly the same line twice |

---

## 📸 Screenshots

| | |
|:---:|:---:|
| ![6-Max landing view](docs/screenshots/01_main_6player_empty.png) | ![In-game preflop](docs/screenshots/02_main_in_game_preflop.png) |
| **6-Max landing view** — Empty table, ready for a new hand | **In-game preflop** — Cards dealt, GTO hints active, action row live |
| ![9-Max table](docs/screenshots/03_main_9player.png) | ![Hero's turn mid-hand](docs/screenshots/04_main_hero_active.png) |
| **9-Max table** — Switch on the fly from the toolbar | **Hero's turn** — Mixed-% GTO panel, bet-size slider, EV read-out |

> The full UI walkthrough (what each screenshot shows, how they were captured) lives in **[`docs/SCREENSHOTS.md`](docs/SCREENSHOTS.md)**.

---

## ✨ Features

### 🎯 Core engine
- **Complete Texas Hold'em engine** — Deck, pot, betting rounds, showdown (treys evaluator)
- **TexasSolver integration** — C++ solver interface with pure-Python fallback
- **535 preflop scenarios** + **2,602 postflop scenarios** pre-computed, 100% validated
- **Mixed-strategy execution** — The bot picks from the optimal probability mix (raise 70% / call 30%), so it's not deterministic

### 🤖 GTO Bot (Phase 5)
- **3-layer decision pipeline** — Cache hit (~0.2 ms) → fast equity (~2 ms) → solver fallback (~5–50 ms)
- **97% cache hit rate** in normal play
- **P95 = 2.1 ms**, P99 = 17 ms decision latency

### 🧠 Real-time advisor
- **GTO panel** with mixed-percentage bars and EV comparison vs your action
- **Toggle hints** with the `H` key — try a no-hint round, then re-engage
- **Hand classification** ("AKo — big slick") for instant orientation

### 📊 Analytics (Phase 6)
- **Live session stats** — VPIP, PFR, AF, win rate, position breakdown, hand-category win rates
- **Leak detector** — 4 dimensions: VPIP deviation, PFR deviation, AF imbalance, EV loss
- **Trend charts** — Rolling 50-hand drift in any stat
- **Reports** — Markdown / HTML / PDF session exports
- **Hand history dialog** — Last 100 hands with full decision timeline

### 🎬 UI & UX
- **PyQt6 dark theme** styled to feel like a poker client
- **6-Max / 9-Max toggle** in the menu and toolbar
- **Stack-depth selector** — 20 / 50 / 100 / 150 / 250 / 400 bb
- **Animated dealing, chip movement, fold, winner glow**
- **14 procedurally-generated sound effects** — no external assets to ship
- **Keyboard shortcuts** — `F` fold, `C` check, `Enter` call, `R` raise, `A` all-in, `1–6` quick bet, `N` next hand, `H` toggle hints
- **Console mode** — `python main.py --console` renders the same game with Rich for TTY users

### 💾 Persistence & portability
- **SQLite database** auto-created at first run
- **Full / incremental / scheduled backup**
- **CSV / JSON / TXT** hand-history export
- **PyInstaller** build pipeline → Windows `.exe`
- **NSIS installer** template included

---

## 🚀 Quick start

### Install

```bash
git clone https://github.com/haowenzheng-art/poker-gto-trainer.git
cd poker-gto-trainer
pip install -r requirements.txt
```

### Run

```bash
python main.py             # GUI mode (default)
python main.py --console   # Rich-powered console mode
```

### Test

```bash
pytest tests/ -v                                 # full suite
pytest tests/ --cov=. --cov-report=html          # with coverage report
```

### Build a Windows installer (optional)

```bash
pip install pyinstaller
python build/build.py        # → dist/PokerGTOTrainer.exe
python build/installer.py    # → generates NSIS installer script
```

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                       PyQt6 Presentation Layer                  │
│  MainWindow · TableSurface · SeatWidget · CardWidget · Panels  │
│              (animations + audio + performance)                │
└────────────────────────┬────────────────────────────────────────┘
                         │ Qt signals / QObject
┌────────────────────────▼────────────────────────────────────────┐
│                       GameClient (bridge)                       │
│  hand_started · action_processed · street_changed · hand_ended │
└────────────────────────┬────────────────────────────────────────┘
                         │
        ┌────────────────┼─────────────────┐
        ▼                ▼                 ▼
┌──────────────┐ ┌──────────────┐ ┌────────────────┐
│  Engine      │ │  GTO Bot     │ │  Strategy      │
│  Table,      │ │  3-layer     │ │  Loader +      │
│  Deck,       │ │  decision    │ │  Cache         │
│  Pot,        │ │  pipeline    │ │  (535 + 2602   │
│  Evaluator   │ │              │ │   scenarios)   │
└──────┬───────┘ └──────┬───────┘ └────────┬───────┘
       │                │                  │
       └────────────────┼──────────────────┘
                        ▼
              ┌──────────────────────┐
              │  SQLite / Models     │
              │  Sessions · Hands ·  │
              │  Decisions · Stats   │
              └──────────────────────┘
```

Full architecture discussion in **[`docs/PRD.md`](docs/PRD.md)** (Product Requirements Document, 12 sections).

### Module map

```
poker-gto-trainer/
├── engine/         # Pure Python game logic — no UI deps
├── bot/            # GTO decision pipeline (3-layer)
├── solver/         # TexasSolver C++ interface + Python fallback
├── strategy/       # Pre-computed tables + caching
├── database/       # SQLite models, sessions, history
├── analytics/      # Advisor, leak detector, stats, reports
├── ui/qt/          # PyQt6 GUI (animations, audio, panels, dialogs)
├── tests/          # 283 tests collected, 193 passing in core suite
├── data/           # 535 preflop + 2,602 postflop scenario JSONs
└── build/          # PyInstaller + NSIS packaging
```

---

## 🧪 Testing

| Suite | Result | Notes |
|---|---|---|
| `tests/test_engine.py` | ✅ 36/36 in 0.24s | Deck, pot, betting, evaluator |
| `tests/test_database.py` | ✅ passing | SQLite sessions, history, backups |
| `tests/test_strategy.py` | ✅ passing | Pre-computed table validation |
| `tests/test_solver.py` | ✅ 58/58 in 16.76s | TexasSolver I/O + Python fallback |
| **Combined core suite** | ✅ **193/193 in 19.11s** | Excl. the two known-issue files below |
| `tests/test_gto_bot.py` | ⚠️ 5 known failures | Pre-existing treys API mismatch (non-blocking) |
| `tests/test_integration.py` | ⚠️ long-run abort | Covered more thoroughly by `test_integration_full.py` (9/9 passing) |

Aggregate coverage: **85%+** (engine / bot / database at 100%).

---

## 📚 Documentation

| For | Read |
|---|---|
| **Project overview & PRD** | [`docs/PRD.md`](docs/PRD.md) |
| **UI walkthrough & screenshots** | [`docs/SCREENSHOTS.md`](docs/SCREENSHOTS.md) |
| **Full user guide** (500 lines) | [`docs/USER_GUIDE_FULL.md`](docs/USER_GUIDE_FULL.md) |
| **Troubleshooting** | [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) |
| **FAQ** (42 questions) | [`docs/FAQ.md`](docs/FAQ.md) |
| **Development history** | [`PROJECT_PROGRESS.md`](PROJECT_PROGRESS.md) |
| **Performance benchmarks** | [`PERFORMANCE.md`](PERFORMANCE.md) |
| **Building / packaging** | [`BUILD.md`](BUILD.md) |
| **Strategy data sources** | [`GTO_RANGES.md`](GTO_RANGES.md) |
| **Versioned changelog** | [`CHANGELOG.md`](CHANGELOG.md) |
| **Contribution guide** | [`CONTRIBUTING.md`](CONTRIBUTING.md) |

---

## 🇨🇳 中文介绍

**Poker GTO Trainer** 是一款专业的德州扑克 GTO（博弈论最优）策略训练工具，帮助你在实战对局中学会最优决策，而不是死记硬背解算器图表。

每当你做出决策时，系统会实时显示 GTO 推荐动作（包括混合策略，例如 *加注 70% / 跟注 30%*）以及你这一动作与最优动作的 EV 差额。**5 个 GTO 训练的 Bot** 占据其他座位，每手牌结束后**漏失检测器**会在 4 个维度（VPIP / PFR / AF / EV 损失）上分析你的偏差，并生成 Markdown / HTML / PDF 报告。

策略表由 TexasSolver **预先计算**（535 个翻牌前 + 2,602 个翻牌后场景），所以决策几乎是即时的（P95 = 2.1 ms）。如果某个场景不在预计算表里，Bot 会回退到 Monte-Carlo 牌力估算（<50 ms）。

### 特性

- **完整的德州扑克引擎** — 牌组、底池、下注、摊牌
- **TexasSolver 集成** — C++ 解算器接口 + Python 回退
- **实时 GTO 提示** — 混合百分比条形 + EV 对比
- **漏失检测** — 4 个维度的偏差分析
- **6/9 人桌切换**、筹码深度选择、训练模式
- **PyQt6 暗色主题 GUI** + **Rich 控制台模式**
- **14 个程序化生成的音效**（无外部资源依赖）
- **SQLite 持久化** + 自动 / 手动 / 增量备份
- **PyInstaller + NSIS** 打包流水线

### 安装运行

```bash
git clone https://github.com/haowenzheng-art/poker-gto-trainer.git
cd poker-gto-trainer
pip install -r requirements.txt
python main.py             # GUI 模式
python main.py --console   # 控制台模式
```

---

## 🤝 Contributing

PRs welcome — see **[`CONTRIBUTING.md`](CONTRIBUTING.md)** for dev setup, conventions, and PR workflow. New strategy scenarios are the highest-value contribution; see the "Strategy / data contributions" section there for how to add pre-computed tables.

## 📄 License

MIT — see **[`LICENSE`](LICENSE)**.

---

## 🙏 Acknowledgements

- **[TexasSolver](https://github.com/bupphilip/TexasSolver)** — the C++ solver whose pre-computed output we use
- **[treys](https://github.com/ihendley/treys)** — poker hand evaluator
- **[PyQt6](https://www.riverbankcomputing.com/software/pyqt/)** — cross-platform GUI framework
- **[Rich](https://rich.readthedocs.io/)** — terminal UI in `--console` mode

---

<div align="center">

**祝你训练愉快 🃏** · **Train smart, fold less.**

[⭐ Star this repo](https://github.com/haowenzheng-art/poker-gto-trainer) · [🐛 Report a bug](https://github.com/haowenzheng-art/poker-gto-trainer/issues) · [📦 Download v1.0.0](https://github.com/haowenzheng-art/poker-gto-trainer/releases/tag/v1.0.0)

</div>
