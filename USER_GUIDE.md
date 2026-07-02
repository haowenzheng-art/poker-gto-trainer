# Poker GTO Trainer - User Guide

## Quick Start Guide

### Starting the Application

#### GUI Version (Recommended)
```powershell
python main.py
```

**Or use the quick start script:**
```powershell
python start.py
```

This will launch the PyQt6 graphical interface with:
- 🎴 Green felt poker table
- 🎛️ 6-Max / 9-Max table switching
- 💰 Stack depth selection (100bb, 250bb, 400bb, 20bb)
- 📊 GTO strategy hints panel
- ⌨️ Shortcut key controls
- 📈 Real-time statistics panel
- ⚙️ Settings dialog

---

#### Console Version
```powershell
python main.py --console
```

For debugging or environments without GUI support.

---

## Game Controls

### Keyboard Shortcuts

| Action | Key | Description |
|---------|-----|-------------|
| Fold | F | Fold current hand |
| Check | C | Check if no bet needed |
| Call | Enter | Call current bet |
| Raise | R | Raise with slider |
| All-In | A | Go all-in |
| Bet 1 | 1 | Bet 1/2 pot |
| Bet 2 | 2 | Bet 2/3 pot |
| Bet 3 | 3 | Bet full pot |
| Next Hand | N | Start next hand |
| Toggle GTO | H | Show/hide GTO hints |
| Hand History | Ctrl+H | View hand history |

### Mouse Controls

- **Left Click** cards to view in detail
- **Right Click** player seats to see stats
- **Drag slider** to set raise amount
- **Buttons** on screen for quick actions

---

## Features

### Training Mode (H key enabled)
- GTO strategy suggestions shown on your turn
- Real-time EV comparison
- Leak detection and warnings
- Decision quality tracking

### Challenge Mode (H key disabled)
- No hints shown
- Test your own strategy against GTO
- Pure training environment

---

## Panels

### GTO Strategy Panel
- Action frequency display (pie chart style)
- Recommended action highlighting
- EV difference calculation
- Hand strength categorization

### Statistics Panel
- VPIP (Voluntarily Put Money In Pot)
- PFR (Pre-Flop Raise percentage)
- AF (Aggression Factor)
- Win Rate (bb/100 hands)
- Position-based statistics
- Hand category performance

### Hand History Dialog
- Last 100 hands with full details
- Decision timeline for each hand
- Win/loss tracking
- Filter by position, stack depth
- Export to text or JSON

---

## Settings

### Table Settings
- **Players**: 6-Max or 9-Max
- **Stack Depth**: 100bb, 250bb, 400bb, 20bb
- **Blinds**: Small blind and big blind amounts

### Training Settings
- **GTO Hints**: Enable/disable strategy recommendations
- **Bot Speed**: Decision timing (not yet implemented)
- **Auto-Fold**: Optional auto-fold feature (not yet implemented)

---

## Data Persistence

All your game data is automatically saved to:
- `data/poker_training.db` - SQLite database
- Database includes:
  - Hand records
  - Decision history
  - Player statistics
  - Game snapshots

### Data Management
Use **Hand History > Export** to save your data as text files
Data is backed up automatically in `data/backups/` folder

---

## Troubleshooting

### Application won't start
1. **Install PyQt6**:
   ```powershell
   pip install PyQt6
   ```

2. **Check dependencies**:
   ```powershell
   pip list
   ```
   All required packages should be installed.

3. **Run from project directory**:
   ```powershell
   cd C:\Users\19802\Desktop\ClaudeCodeTest\poker-gto-trainer
   python main.py
   ```

### GUI issues
1. **Screen resolution**: Recommended 1280x720 or higher
2. **Display scaling**: Set to 100% in Windows settings
3. **Multiple instances**: Close other instances before starting new one

### Performance issues
1. **Slow animations**: Disable animations on slower computers
2. **Memory usage**: Close and restart application periodically
3. **Database lag**: Run "Database > Backup" occasionally to clean old data

### Data corruption
If database becomes corrupted:
1. Close application
2. Delete `data/poker_training.db`
3. Application will create fresh database on next start
4. Old data is in `data/backups/` folder

---

## Development

### Testing
Run test suite:
```powershell
python -m pytest tests/ -v
```

### Build executable:
```powershell
.\build.bat
```

This creates `dist/PokerGTOTrainer.exe` for distribution.

---

## File Structure

```
poker-gto-trainer/
├── main.py                 # Application entry point
├── start.py                # Quick start script
├── ui/
│   ├── qt/               # PyQt6 UI
│   │   ├── main_window.py      # Main window
│   │   ├── components/        # UI widgets
│   │   ├── dialogs/          # Dialogs
│   │   └── panels/          # Side panels
│   └── game.py          # Terminal interface
├── engine/                 # Game engine
├── bot/                    # GTO Bot
├── database/               # Data persistence
├── analytics/              # Analysis tools
├── config/                 # Settings
├── data/                   # Strategy data & database
└── tests/                  # Test suite
```

---

## Additional Resources

### Performance Guide
See `PERFORMANCE.md` for optimization tips and benchmarks.

### Test Documentation
See `docs/test-startup-guide.md` for testing procedures.

---

## Version History

### Phase 1-5: Core Game Engine ✅
- Complete Texas Hold'em engine with all betting rounds
- Integrated C++ solver with Python fallback
- Pre-computed preflop strategies (535 scenarios)
- Pre-computed postflop strategies (2,602 scenarios)
- Three-layer GTO Bot decision pipeline

### Phase 6: UI & Analysis ✅
- PyQt6 graphical interface
- Real-time GTO strategy advisor
- Leak detection system
- EV analysis tools
- Statistics calculator
- Hand history and export
- Report generation
- Card dealing animations
- Chip movement animations

---

## Support

For issues or feature requests, please refer to:
- GitHub Repository (if applicable)
- Documentation in `/docs/` folder
- Test results in `/docs/` folder

---

**Last Updated:** 2026-05-12
**Version:** 1.0.0 - Complete Release
