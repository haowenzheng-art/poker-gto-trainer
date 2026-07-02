import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Game defaults
DEFAULT_NUM_PLAYERS = 6
DEFAULT_STACK_BB = 100
DEFAULT_SB = 5
DEFAULT_BB = 10
MAX_PLAYERS = 9

STACK_DEPTH_PRESETS = {
    '100bb': 100,
    '250bb': 250,
    '400bb': 400,
}

# Paths
DATA_DIR = os.path.join(BASE_DIR, 'data')
PREFLOP_DIR = os.path.join(DATA_DIR, 'preflop')
SOLVER_CACHE_DIR = os.path.join(DATA_DIR, 'solver_cache')

# Equity
EQUITY_SIMULATIONS = 500

# Display
SHOW_BOT_CARDS_AT_SHOWDOWN = True
