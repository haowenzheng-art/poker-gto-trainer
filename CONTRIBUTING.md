# Contributing to Poker GTO Trainer

Thanks for your interest in contributing! This project welcomes bug reports,
documentation fixes, new features, and poker-strategy research contributions.

## Code of Conduct

Be respectful. Assume good faith. The poker community has a strong culture
of "play nice" — we extend that to the project's discussions.

## Quick start

```bash
# Clone
git clone https://github.com/haowenzheng-art/poker-gto-trainer.git
cd poker-gto-trainer

# Set up a venv (recommended)
python -m venv .venv
. .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1

# Install dev dependencies
pip install -r requirements.txt
pip install pytest pytest-cov

# Run the app
python main.py

# Run tests
pytest tests/ -v
```

## Project layout

| Dir | Purpose |
|-----|---------|
| `engine/` | Pure-Python game logic. No UI / no solver dependency. |
| `bot/` | GTO decision pipeline (3-layer: cache → equity → solver). |
| `solver/` | TexasSolver C++ interface + Python fallback. |
| `strategy/` | Pre-computed scenario tables + cache layer. |
| `database/` | SQLite models, sessions, history queries. |
| `analytics/` | Advisor, leak detector, stats, report gen. |
| `ui/qt/` | PyQt6 GUI (animations, audio, styles, panels, dialogs). |
| `tests/` | Unit + integration tests. |

## Development rules

1. **No engine-side changes for UI-only work.** The engine (`engine/`,
   `bot/`, `solver/`, `strategy/`, `database/`) must stay UI-agnostic.
   It should be runnable from the console without PyQt6.
2. **New features ship with tests.** Aim for `pytest tests/` to stay green.
3. **Don't break pre-computed tables.** If you add a strategy scenario,
   re-run the pre-computation pipeline and commit the new JSON.
4. **Type hints everywhere.** Python 3.10+ syntax (`X | None`, list[T]).
5. **Match existing style.** `ruff`/`black` configs are not yet enforced
   but match the surrounding code (4-space indent, snake_case, type hints).

## Testing

```bash
# Quick smoke
pytest tests/test_engine.py -v

# Full suite (excluding integration)
pytest tests/ -v --ignore=tests/test_integration_full.py

# Including the slow integration tests
pytest tests/ -v

# Coverage
pytest tests/ --cov=. --cov-report=html
open htmlcov/index.html
```

## Strategy / data contributions

The `data/preflop/` and `data/postflop/` directories contain the pre-computed
scenario tables. If you want to contribute new scenarios (e.g. new stack
depths, ante structures, 4-Max, Bounty, etc.):

1. Open an issue describing the scenario set you'd like to add.
2. Use `solver/scenario_generator.py` to enumerate the scenarios.
3. Use `solver/batch_solver.py` to compute them.
4. Validate against `solver/solver_runner.py` direct output.
5. Commit the resulting JSON files with a generator-script + commit hash in
   the commit message.

This is the most valuable kind of contribution — raw charts are easy to get
wrong, but a few percent of the time the GTO line differs from what the
proscription tables say, and you want to be precise.

## Submitting a PR

1. Fork & branch (`git checkout -b fix/my-bug`)
2. Commit with a descriptive message
3. Run `pytest tests/` locally
4. Open a PR describing:
   - **What** changed
   - **Why** it should change
   - **How** you tested it
   - Any **screenshots** for UI changes

## Reporting bugs

Open an issue with:
- OS + Python version (`python --version`)
- Output of `pip freeze`
- Steps to reproduce
- Expected vs actual behavior
- Stack trace if applicable

For UI bugs, attach a screenshot — drag the `docs/screenshots/` directory
location if you want to record one:
```bash
python scripts/capture_screenshots.py   # writes fresh PNGs
```

## License

By contributing, you agree your contributions will be licensed under the
MIT License (the same as the project). See `LICENSE`.
