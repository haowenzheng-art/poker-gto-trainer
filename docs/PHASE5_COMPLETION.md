# Phase 5 Completion: GTO Bot Integration

## Overview

Phase 5 completes the poker-gto-trainer with a fully integrated GTO bot system, optimized performance pipeline, and comprehensive test coverage. The bot uses a three-level decision pipeline with real-time equity estimation and cached strategy lookup.

## Feature List

### Bot Modules

| Module | File | Description |
|--------|------|-------------|
| GTOBot | `bot/gto_bot.py` | Main bot class, delegates to DecisionEngine |
| DecisionEngine | `bot/decision_engine.py` | Three-level decision pipeline: lookup -> closest -> fallback |
| StrategyQuery | `bot/strategy_query.py` | Translates GameState into strategy loader query parameters |
| ActionFormatter | `bot/action_formatter.py` | Converts strategy action names to engine Action objects |
| MixedStrategy | `bot/mixed_strategy.py` | Samples actions from probability distributions |
| Fallback Rules | `bot/fallback.py` | Rule-based preflop/postflop strategy (Level 3) |

### Engine Modules

| Module | File | Description |
|--------|------|-------------|
| Table | `engine/table.py` | Game flow controller (hands, rounds, showdown) |
| BettingRound | `engine/betting.py` | Betting round logic with full action tracking |
| Deck | `engine/deck.py` | Card dealing and deck management |
| Evaluator | `engine/evaluator.py` | Hand evaluation via treys, Monte Carlo equity |
| PotManager | `engine/pot.py` | Pot management with side pot calculation |

### Solver Modules

| Module | File | Description |
|--------|------|-------------|
| SolverInterface | `solver/solver_interface.py` | Unified solver API (TexasSolver CFR + Python fallback) |
| SolverRunner | `solver/solver_runner.py` | Fallback solver with position-aware equity estimation |
| BatchSolver | `solver/batch_solver.py` | Offline batch solving with progress tracking |
| BoardTexture | `solver/board_texture.py` | Board texture classification (wet/dry/semi_wet) |
| ScenarioGenerator | `solver/scenario_generator.py` | Preflop scenario generation |
| PostflopScenarioGenerator | `solver/postflop_scenario_generator.py` | Postflop scenario generation |

### Strategy Modules

| Module | File | Description |
|--------|------|-------------|
| StrategyLoader | `strategy/loader.py` | Strategy query with cache/disk/fast-path fallback |
| StrategyCache | `strategy/cache.py` | LRU cache with optional disk persistence |
| Format | `strategy/format.py` | StrategyResult/HandStrategy data structures |

## Architecture: Three-Level Decision Pipeline

```
GameState + Player + AvailableActions
         |
         v
   build_query()  ---->  StrategyQuery
         |
         v
  +-- Level 1: Direct Lookup --+
  |  query_action /             |
  |  query_postflop_action      |
  |  (cache -> disk -> fast)    |
  +------|----------------------+
         | miss
         v
  +-- Level 2: Closest Match ---+
  |  list_available_strategies   |
  |  _find_closest_strategies    |
  |  score by position/scenario  |
  +------|-----------------------+
         | miss
         v
  +-- Level 3: Fallback Rules --+
  |  basic_preflop_rules         |
  |  basic_postflop_rules        |
  |  (tier-based hand strength)  |
  +-----------------------------+
```

### Query Resolution (Fast Path)

For on-demand decisions, `query_action` and `query_postflop_action` use a three-stage resolution:

1. **Cache hit** (~0-2ms): LRU memory cache keyed by position/scenario/texture
2. **Disk hit** (~5-15ms): Structured path lookup using index.json files
3. **Fast equity** (~5-10ms): Single-hand Monte Carlo equity + rule-based action mapping

The full 169-hand solver (`solve_preflop_open`, `solve_postflop`) is only used during offline precomputation or when explicitly calling `get_preflop_strategy()` / `get_postflop_strategy()`.

### Mixed Strategy Sampling

When a strategy returns a mixed action distribution (e.g., `{"raise": 0.6, "call": 0.2, "fold": 0.2}`), the `sample_action()` function uses weighted random sampling. For deterministic mode (testing), it always picks the highest-probability action.

### Cache Sharing

All GTOBot instances share a single `StrategyLoader` via `StrategyLoader.get_shared()`. This ensures cross-bot cache hits and prevents redundant solver calls within the same game.

## Performance Benchmarks

Run with: `python scripts/benchmark_bot.py`

```
Config              Decisions  Cache   Hit%     Avg     P50     P95     P99      Max  s/hand
------------------------------------------------------------------------
2p/100bb/100h             119      2  97.5%    0.4    0.0    2.0    3.0    17.5  0.000
6p/100bb/50h              347      5  95.7%    1.8    2.0    2.0   15.5    17.0  0.012
9p/100bb/30h              317      5  97.8%    1.9    2.0    2.1    3.0    17.0  0.020
2p/250bb/50h               74      2 100.0%    0.4    0.0    2.0    2.1     2.1  0.001
4p/400bb/30h              143      5 100.0%    1.4    2.0    2.0    2.5     3.0  0.007
4p/20bb/30h               127      5  92.9%    2.2    2.0    2.0   17.0    19.0  0.009

Targets:
  P95 < 100ms:   PASS (worst P95 = 2.1ms)
  P99 < 200ms:   PASS (worst P99 = 17.0ms)
  Overall cache: 97.0%
```

## API Reference

### GTOBot

```python
from bot.gto_bot import GTOBot
from strategy.loader import StrategyLoader

# Use shared loader (recommended)
bot = GTOBot(player)

# Or inject custom loader
loader = StrategyLoader(cache_size=200)
bot = GTOBot(player, loader=loader)

# Make a decision
action = bot.decide(state, available_actions, position_name="CO")
print(bot.last_source)  # "lookup", "closest", or "fallback"

# Get decision statistics
stats = bot.get_decision_stats()
# {"total": 50, "lookup": 48, "closest": 0, "fallback": 2, ...}
```

### StrategyLoader

```python
from strategy.loader import StrategyLoader

# Shared instance (all bots use same cache)
loader = StrategyLoader.get_shared()

# Pre-warm cache for a specific game config
loader.warmup(num_players=6, stack_depth="100bb")

# Query preflop action
result = loader.query_action(
    hand_name="AKs", position="CO", num_players=6,
    stack_depth="100bb", scenario="open_raise"
)
# {"action": "raise", "frequency": 1.0, "ev": 0.67, "all_actions": {"raise": 1.0, ...}}

# Query postflop action
result = loader.query_postflop_action(
    hand_name="JJ", board=["As", "Kd", "7s"],
    pot_type="srp", stack_depth="100bb", is_ip=False
)
# {"action": "check", "frequency": 0.4, "ev": 0.72, "all_actions": {...}}
```

### Table (Game Engine)

```python
from engine.table import Table

table = Table(num_players=6, stack_bb=100)

# Start a hand
state = table.start_hand()

# Game loop
while not state.is_hand_over:
    current = state.get_player_at_seat(state.current_seat)
    available = table.get_available_actions()
    action = bot.decide(state, available, table.get_position_name(current.seat))
    state = table.process_action(action)

# Results
results = table.get_showdown_results()
table.advance_dealer()
```

## Usage Examples

### Basic Simulation

```python
import random
from engine.table import Table
from bot.gto_bot import GTOBot
from strategy.loader import StrategyLoader

random.seed(42)
shared_loader = StrategyLoader.get_shared()
shared_loader.warmup(num_players=6, stack_depth="100bb")

table = Table(num_players=6, stack_bb=100)
bots = {p.seat: GTOBot(p, loader=shared_loader) for p in table.state.players}

for hand_num in range(100):
    state = table.start_hand()
    while not state.is_hand_over:
        current = state.get_player_at_seat(state.current_seat)
        if not current or not current.can_act():
            break
        available = table.get_available_actions()
        if not available:
            break
        bot = bots[current.seat]
        action = bot.decide(state, available, table.get_position_name(current.seat))
        state = table.process_action(action)
    table.get_showdown_results()
    table.advance_dealer()
```

### Offline Strategy Precomputation

```python
from strategy.loader import StrategyLoader

loader = StrategyLoader()
report = loader.precompute_all(num_players=6, stack_depths=["100bb", "250bb"])
print(f"Completed: {report['completed']}, Failed: {report['failed']}")
```

### Performance Benchmark

```bash
python scripts/benchmark_bot.py
```

## Known Issues and Limitations

1. **Fallback solver accuracy**: The Python Monte Carlo solver produces approximate GTO strategies, not true equilibrium solutions. Integration with TexasSolver (C++ CFR) would improve accuracy when the binary is available.

2. **No postflop solver for specific boards**: The on-demand fast path uses single-hand equity estimation rather than full range-vs-range solving. This is adequate for training but not production-grade GTO.

3. **No hand history tracking**: The current system does not persist hand histories or session statistics across runs.

4. **Limited multi-way postflop**: The solver optimizes heads-up (2-player) postflop scenarios. Multi-way postflop uses simplified equity estimation.

5. **Cache is session-only**: The `StrategyCache` is in-memory by default. For persistence across sessions, initialize with `disk_dir` parameter.

6. **TexasSolver integration is stubbed**: The `_solve_cfr_preflop` and `_solve_cfr_postflop` methods fall back to the Python solver when TexasSolver is not available or its output cannot be parsed.

## Test Coverage

- 236 tests across 8 test files
- Full test suite runs in ~10 seconds
- Integration tests cover: 2p/6p/9p games, deep/short stacks, 100-hand heads-up

```bash
python -m pytest tests/ -v --tb=short    # All 236 tests
python -m pytest tests/test_integration.py -v  # Integration only
```
