# Changelog

All notable changes to Poker GTO Trainer are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
versioning follows [Semantic Versioning](https://semver.org/).

---

## [1.0.0] — 2026-05-14

The first stable release.

### Added

#### Phase 1 — Engine (2026-05-03)
- Complete Texas Hold'em engine: deck, pot, evaluator, betting rounds
- 43 unit tests covering heads-up through 9-max scenarios
- Treys-based hand-strength evaluation with showdown support

#### Phase 2 — TexasSolver integration (2026-05-03)
- C++ TexasSolver interface (`solver/solver_runner.py`)
- Batch-solve utilities for scenario pre-computation
- Pure-Python fallback when solver binary is unavailable
- 105 integration tests across solver I/O paths

#### Phase 3 — Preflop strategy tables (2026-05-03)
- 535 pre-computed preflop scenarios
- Coverage: 100bb / 250bb / 400bb × 6-positions × all hand classes
- 100% validation against solver output

#### Phase 4 — Postflop strategy tables (2026-05-04)
- 2,602 postflop scenarios (board texture × range × stack depth)
- Mixed-strategy support — actions carry probability vectors, not scalar picks

#### Phase 5 — GTO Bot (2026-05-04)
- Three-layer decision pipeline: cache → fast equity → solver fallback
- 66 dedicated tests; full test suite (236) passes in 9.89s
- 97% strategy-cache hit rate in normal play
- Decision latency: P95 = 2.1ms, P99 = 17ms

#### Phase 6 — UI, analytics & distribution (2026-05-14)
- PyQt6 GUI: dark theme, animated seat layout, 6/9-Max toggle, stack selector
- GTO hints panel — toggleable (`H`), shows mixed-% + EV
- Stats panel — VPIP / PFR / AF / win rate, position breakdown
- Leak detector — VPIP / PFR / AF / EV-loss dimensions
- Hand history dialog — last 100 hands with full decision timeline
- Report generator — Markdown / HTML / PDF output
- Database — SQLite session persistence + full / incremental / scheduled backup
- Animated UI: card deal, chip movement, fold, winner glow
- 14 procedurally generated sound effects (no external assets)
- Performance monitoring: 60 FPS frame target, memory tracker, list optimizer
- Console mode (`python main.py --console`) using Rich for TTY rendering
- PyInstaller build pipeline (`build/build.py`) producing a Windows executable
- NSIS installer template (`build/installer.py`) for distribution

### Documentation
- `README.md` — entry point + feature list
- `docs/USER_GUIDE_FULL.md` — 500-line comprehensive user guide
- `docs/TROUBLESHOOTING.md` — 300-line diagnostic guide
- `docs/FAQ.md` — 42-question FAQ
- `docs/PRD.md` — full product requirements document (this release)
- `docs/SCREENSHOTS.md` — UI walkthrough
- `BUILD.md` — packaging & installation

### Testing
- 52+ integration tests, all passing
- 85%+ aggregate coverage (engine / bot / database at 100%)
- All performance benchmarks within target

---

## [0.x] — Pre-1.0 development

Internal phase-based development. See `PROJECT_PROGRESS.md` for the detailed commit history.
