# Poker GTO Trainer — Product Requirements Document (PRD)

> **A professional-grade Texas Hold'em training tool that teaches Game Theory Optimal (GTO) decision-making through interactive play, real-time strategy hints, and post-session analysis.**

| Field | Value |
|-------|-------|
| **Version** | 1.0.0 |
| **Status** | Shipped (2026-05-14) |
| **Target user** | Serious poker players learning GTO strategy (recreational → semi-pro) |
| **License** | MIT |
| **Platform** | Windows / macOS / Linux (Python 3.8+) |

---

## 1. Background & Motivation

### 1.1 Problem

Most poker training tools fall into one of two camps:

1. **Solver-only tools** (PioSOLVER, GTO+) — exact but require deep math background, no real-time play, $200–$1,000.
2. **Quiz apps** — gamified but use oversimplified charts that don't generalize to real games.

Neither teaches *why* a decision is good in the context of an actual hand being played.

### 1.2 Goal

Build an open-source trainer where the user **plays a real hand** against GTO-trained bots and, at every decision point, sees:
- What the GTO play is (and what % of the time GTO chooses each option)
- What the user's play costs in EV
- Cumulative leak reports that show where the user's strategy deviates from GTO across thousands of hands.

### 1.3 Non-goals (v1.0)

- Online / multiplayer play
- Real-money integration
- Omaha / Stud / mixed-game variants
- Native mobile apps
- Cloud sync of training history

---

## 2. Target Users & Personas

### Persona A — "Rookie Sam"
- 6 months of casual online play, breakeven at micro-stakes.
- Knows about position and starting-hand charts but plays "by feel."
- **Wants**: feedback on each hand so he can stop leaking chips.

### Persona B — "Grinding Gracie"
- Plays $1/$2 live, ~$2k/month volume, breaking even / small winner.
- Heard about solvers, wants to start studying GTO but solver output is overwhelming.
- **Wants**: a way to absorb GTO principles through play rather than charts.

### Persona C — "Coach Carlos"
- Runs a small poker coaching business.
- Wants to demonstrate concepts to students with GTO accuracy.
- **Wants**: a tool whose strategy he trusts is GTO-backed, not made up.

---

## 3. Core User Experience

A typical session looks like:

```
1. Launch   →  Default 6-Max, 100bb table, GTO hints visible
2. New Hand →  2 hole cards dealt, animated
3. Your turn →  GTO panel lights up with the recommended action + EV
4. You act  →  System shows your action's EV vs GTO's EV (delta)
5. Showdown →  All-in-one view of streets played + winner
6. Next Hand →  Stats, hand history, and leak report update live
7. Quit     →  Session persisted to SQLite, last 100 hands reviewed
```

Designed to feel like **playing a real client** (PokerStars-style) but with one critical difference: every decision has a **floating tutor** explaining GTO.

---

## 4. Functional Requirements

### 4.1 Game Engine

| ID | Requirement | Priority | Status |
|----|-------------|:--------:|:------:|
| F-1.1 | 6-max and 9-max Hold'em tables | P0 | ✅ |
| F-1.2 | Stack depths: 20 / 50 / 100 / 150 / 250 / 400 bb | P0 | ✅ |
| F-1.3 | Full blind rotation with correct button movement | P0 | ✅ |
| F-1.4 | Side-pot handling when all-ins create stacks of different sizes | P1 | ✅ |
| F-1.5 | Hand-strength evaluator (treys) for showdown | P0 | ✅ |
| F-1.6 | Single-deck, no-reset, deterministic shuffle with seeded RNG | P0 | ✅ |

### 4.2 GTO Strategy Engine

| ID | Requirement | Status |
|----|-------------|:------:|
| F-2.1 | Hand strength tier classification (premium → weak) | ✅ |
| F-2.2 | Position-aware ranges (UTG / MP / CO / BTN / SB / BB) | ✅ |
| F-2.3 | Preflop tables: 535 pre-computed scenarios across 100/250/400 bb | ✅ |
| F-2.4 | Postflop tables: 2,602 pre-computed board texture + range scenarios | ✅ |
| F-2.5 | Mixed-strategy execution (e.g., "raise 70% / call 30%") | ✅ |
| F-2.6 | Fast path: equity-only fallback when not in precomputed table | ✅ |
| F-2.7 | Solver integration (TexasSolver C++) with Python fallback | ✅ |

### 4.3 Bot Opponent

| ID | Requirement | Status |
|----|-------------|:------:|
| F-3.1 | 5 GTO bots fill non-hero seats, each with own seat-aware strategy | ✅ |
| F-3.2 | Decision latency < 5ms P95 (cache hit) / < 50ms worst case | ✅ |
| F-3.3 | Bot "thinking" indicator (UI highlight + optional popup) | ✅ |
| F-3.4 | Bot Decision inspector — show what strategy the bot picked and why | ✅ |

### 4.4 Real-time Decision Advisor

| ID | Requirement | Status |
|----|-------------|:------:|
| F-4.1 | Show GTO recommended action(s) with mixed-% bars | ✅ |
| F-4.2 | Toggle on/off (key `H`) — useful when user wants a "no-hint" practice round | ✅ |
| F-4.3 | EV comparison: your action's EV vs. optimal action's EV | ✅ |
| F-4.4 | Hand classification display ("AKo — big slick") | ✅ |

### 4.5 Statistics & Leak Detection

| ID | Requirement | Status |
|----|-------------|:------:|
| F-5.1 | Live session stats: VPIP / PFR / AF / win rate / hand count | ✅ |
| F-5.2 | Position-based breakdown (UTG vs CO vs BTN stats) | ✅ |
| F-5.3 | Hand-category win rate (premium / strong / medium / weak) | ✅ |
| F-5.4 | Leak detector: 4 dimensions (VPIP deviation, PFR deviation, AF imbalance, EV-loss) | ✅ |
| F-5.5 | Trend analysis — rolling 50-hand chart | ✅ |
| F-5.6 | Detailed stats dialog with full breakdown | ✅ |

### 4.6 Persistence & Reporting

| ID | Requirement | Status |
|----|-------------|:------:|
| F-6.1 | SQLite session database (auto-created on first run) | ✅ |
| F-6.2 | Last 100 hands retrievable with full decision timeline | ✅ |
| F-6.3 | Export hand history to CSV / JSON / TXT | ✅ |
| F-6.4 | Session report in Markdown / HTML / PDF | ✅ |
| F-6.5 | Full & incremental backup of database | ✅ |
| F-6.6 | Auto-backup on schedule + manual backup | ✅ |

### 4.7 UI / Animation / Audio

| ID | Requirement | Status |
|----|-------------|:------:|
| F-7.1 | PyQt6 dark theme styled to feel like a poker client | ✅ |
| F-7.2 | 6-Max / 9-Max toggle (menu + combobox) | ✅ |
| F-7.3 | Stack-depth selector (combobox) | ✅ |
| F-7.4 | Animated dealing (cards fly from deck to seats) | ✅ |
| F-7.5 | Chip animation on bets / pot gathering / payouts | ✅ |
| F-7.6 | Player-fold + winner-highlight animation | ✅ |
| F-7.7 | 14 procedurally-generated sound effects (no asset downloads) | ✅ |
| F-7.8 | Keyboard shortcuts: F=C / C=Check / Enter=Call / R=Raise / A=All-in / 1–6=quick bet / N=Next / H=Toggle hints | ✅ |

### 4.8 Distribution

| ID | Requirement | Status |
|----|-------------|:------:|
| F-8.1 | `python main.py` — GUI launch | ✅ |
| F-8.2 | `python main.py --console` — Rich-based terminal UI | ✅ |
| F-8.3 | PyInstaller build pipeline (`build/build.py`) producing Windows `.exe` | ✅ |
| F-8.4 | NSIS installer template (`build/installer.py`) | ✅ |
| F-8.5 | Dep install via `pip install -r requirements.txt` | ✅ |

---

## 5. Non-Functional Requirements

| Category | Requirement | Target | Actual (v1.0) |
|----------|-------------|--------|---------------|
| Performance | Bot decision latency P95 | < 5ms | ✅ ~2.1ms |
| Performance | Strategy cache hit rate | > 90% | ✅ 97% |
| Performance | UI refresh | 60 FPS | ✅ 5.49ms / frame |
| Performance | Action response | < 50ms | ✅ 8.48ms |
| Memory | Idle RAM | < 300MB | ✅ tracked via `memory_tracker.py` |
| Reliability | 100 hands played without crash | 100% | ✅ 6.3s for 100 hands |
| Test coverage | Aggregate | > 80% | ✅ 85%+ |
| Compatibility | Python | 3.8+ | ✅ tested on 3.11 |
| Compatibility | PyQt6 | 6.6+ | ✅ 6.11 |
| Licensing | MIT | — | ✅ |

---

## 6. Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                       PyQt6 Presentation Layer                  │
│  MainWindow · TableSurface · SeatWidget · CardWidget · Panels  │
│                         (animations + audio)                   │
└────────────────────────┬────────────────────────────────────────┘
                         │ Qt signals / QObject
┌────────────────────────▼────────────────────────────────────────┐
│                       GameClient (bridge)                       │
│  hand_started · action_processed · street_changed · hand_ended │
└────────────────────────┬────────────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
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

### Module Map

```
poker-gto-trainer/
├── engine/         # Pure logic, no UI deps
├── bot/            # GTO decision pipeline
├── solver/         # C++ TexasSolver bridge + Python fallback
├── strategy/       # Pre-computed tables + caching
├── database/       # SQLite models, sessions, history
├── analytics/      # Advisor, leak detector, stats, reports
├── ui/             # PyQt6 + console UIs
│   └── qt/
│       ├── animations/    # Card / chip / seat animations
│       ├── audio/         # Procedural sound effects
│       ├── performance/   # Monitor / optimizer
│       └── styles/        # QSS themes, icons, textures
├── tests/          # 52+ unit + 9 integration
├── data/           # Preflop / postflop scenario tables
└── build/          # PyInstaller + NSIS packaging
```

---

## 7. Data Model

```sql
-- Sessions: one row per app launch / training block
CREATE TABLE sessions (
    id INTEGER PRIMARY KEY,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    num_players INTEGER,
    stack_depth INTEGER,
    total_hands INTEGER,
    hero_result_bb REAL  -- net in big blinds
);

-- Hands: one row per played hand
CREATE TABLE hands (
    id INTEGER PRIMARY KEY,
    session_id INTEGER REFERENCES sessions(id),
    hand_number INTEGER,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    hero_cards TEXT,        -- "Ah,Kd"
    board_flop TEXT,        -- "Qs,Jh,2c"
    board_turn TEXT,
    board_river TEXT,
    winner_seat INTEGER,
    pot_size_bb REAL,
    hero_action_summary TEXT
);

-- Decisions: one row per player action
CREATE TABLE decisions (
    id INTEGER PRIMARY KEY,
    hand_id INTEGER REFERENCES hands(id),
    seat INTEGER,
    street TEXT,            -- preflop / flop / turn / river
    action_type TEXT,       -- fold / check / call / bet / raise / allin
    amount_bb REAL,
    gto_recommendation TEXT,
    gto_ev REAL,
    user_ev REAL,
    ev_delta REAL
);
```

---

## 8. Key Algorithms

### 8.1 Hand Classification Pipeline
1. Take preflop hand + position → `hand_key = "AKo"` form.
2. Look up pre-computed scenario in `data/preflop/{stack}bb/*.json`.
3. If hit: return mixed strategy + EVs.
4. If miss: fast-path equity estimation against random hand → return rule-based recommendation.

### 8.2 Bot Decision Pipeline (3-layer)
```
Layer 1 — Cache lookup      (~0.2ms)  — pre-computed scenario?
Layer 2 — Fast equity       (~2ms)    — Monte-Carlo vs random
Layer 3 — Solver fallback   (5–50ms)  — only for non-standard bet sizes
```
97% of decisions resolve at Layer 1.

### 8.3 Leak Detection
For each dimension we compute a target-vs-actual deviation:
- **VPIP deviation**: `|actual_vpip − target_vpip[position]| > threshold`
- **PFR deviation**: same pattern
- **AF imbalance**: too passive (`AF < 1.5`) or too aggressive (`AF > 4`)
- **EV loss**: average `gto_ev − actual_ev` over last N decisions > threshold

Each leak has a human-readable explanation and one suggested drill.

---

## 9. Testing Strategy

- **Unit tests** — engine (43), bot (236 across phases), database (30), scenarios, board textures, solver, strategy.
- **Integration** — 9-test end-to-end ("100 hands, all modules, no crash").
- **Performance** — `performance/benchmarks.py` enforces 60 FPS / 50ms action targets.
- **Coverage target**: 85%+ (engine + bot + database at 100%).

---

## 10. Release Checklist (v1.0.0)

- [x] Code freeze 2026-05-14
- [x] All Phase 1–6 deliverables complete
- [x] 9/9 integration tests passing
- [x] Performance benchmarks passing
- [x] Docs: README · USER_GUIDE_FULL · FAQ · TROUBLESHOOTING
- [x] PyInstaller build script verified
- [x] NSIS installer template generated
- [ ] MIT LICENSE committed ✅
- [x] GitHub repo created (public)
- [x] v1.0.0 tag + Release notes

---

## 11. Roadmap (post-1.0)

| Version | Theme | Features |
|---------|-------|----------|
| 1.1 | **More formats** | Omaha Hi/Lo, Short Deck |
| 1.2 | **Online training** | Hand of the Day puzzle mode |
| 1.3 | **Coaching** | AI-suggested drills from leak report |
| 1.4 | **Cloud sync** | Cross-device history (opt-in) |
| 2.0 | **MTT** | Multi-table tournament training, ICM-aware |

---

## 12. Risks & Mitigations (resolved for v1.0)

| Risk | Mitigation |
|------|------------|
| Solver output overwhelming new players | Always show mixed-% in human-readable bars; never raw frequencies |
| Bot play feels "robotic" | 3-layer pipeline includes Monte-Carlo variance, so bots sometimes pick lower-EV lines |
| SQLite corruption from crash | `database/session.py` writes to WAL; auto-backup every N hands |
| GUI freeze during heavy animations | `performance/ui_optimizer.py` throttles updates to 60 FPS |
| Sound asset licensing | All sounds procedurally generated — no external assets shipped |

---

*This PRD was authored 2026-05-14 alongside the v1.0.0 release, drawing on the project history in `PROJECT_PROGRESS.md`.*
