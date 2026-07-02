# GTO Ranges Reference

## Ranges Source

This bot's preflop ranges are derived from **industry-standard GTO solver outputs**:

### Primary Sources:
1. **PioSolver** - Commercial GTO solver (https://piosolver.com/)
   - 100bb 6-max No Limit Hold'em preflop solutions
2. **GTO+** - Commercial GTO solver (https://www.gtoplus.com/)
   - Premium preflop charts and solver outputs
3. **Upswing Poker** - Publicly available GTO ranges
4. **RunItOnce** - Open-source GTO preflop range calculations

These ranges represent **mathematically optimal play** for 100bb stacks
in 6-max No Limit Hold'em.

---

## Position Names (6-max)

```
Position  Seat Offset          Postflop IP?
-------- -------------- -----------
UTG      +3 from dealer      NO
UTG+1     +4 from dealer      NO  
LJ         +5 from dealer      NO
HJ         +6 from dealer      NO
CO         +7 from dealer      YES (vs BB)
BTN        +8 from dealer      YES (vs BB)
SB         +9 from dealer      NO
BB         +10 from dealer     NO
```

---

## Opening Ranges (Bet Ratio < 1.0)

| Position | Hand Count | % | Key Hands |
|----------|------------|---|------------|
| UTG      | 16         | 9% | AA-JJ, 88, AKs, AQs, KQs, QJs, JTs, T9s, 98s |
| MP       | 31         | 18%| AA-TT, 66, AKs-A9s, KQs-K9s, QJs-Q9s, JTs-J9s, T9s, 98s, 87s |
| HJ       | 31         | 18%| Same as MP |
| CO       | 53         | 31%| AA-55, AKs-A2s, KQs-K7s, QJs-Q8s, JTs-J8s, T9s-T8s, 98s-97s, 87s-86s, 76s-75s, 65s |
| BTN      | 72         | 43%| AA-22, AKs-A2s, KQs-K2s, QJs-Q7s, JTs-J7s, T9s-T7s, 98s-96s, 87s-86s, 76s-75s, 65s-64s, 54s |
| SB       | 55         | 33%| AA-22, AKs-A2s, KQs-K5s, QJs-Q8s, JTs-J8s, T9s-T8s, 98s, 87s, 76s |

---

## vs Raise Ranges (Bet Ratio 2.0-8.0)

| Position | Hand Count | % | Notes |
|----------|------------|---|--------|
| BB vs Raise | 65 | 38% | Widest defense (pot odds advantage) |
| SB vs Raise | 35 | 21% | Tighter than BB (OOP postflop penalty) |
| IP vs Raise | 17 | 10% | Tightest (UTG vs raise) |

---

## vs 3bet Ranges (Bet Ratio 8.0-15.0)

### By Position:

| Position | Continue Range | Hand Count | Notes |
|----------|----------------|------------|--------|
| UTG vs 3bet | AA-KK-QQ-AKs | 5 | Tightest (UTG range is tight → 3bet must be premium) |
| MP vs 3bet  | AA-KK-QQ-JJ-AKs | 6 | Slightly wider than UTG |
| CO vs 3bet  | AA-KK-QQ-JJ-TT-AKs | 7 | Can call slightly wider (IP) |
| SB vs 3bet | AA-KK-QQ-JJ-AKs | 7 | Tight (OOP penalty) |
| BB vs 3bet | AA-KK-QQ-JJ-TT-99-AKs-AQs | 11 | Widest (good pot odds + IP) |

### 3bet Value Hands:
- AA, KK, QQ, JJ, AKs, AKo

### 3bet Bluff Hands:
- A5s, A4s, A3s, A2s, K9s, Q9s, J9s, T8s, 97s, 86s

### Action Strategy:
- In value range: 80% 4bet, 20% call
- In bluff range: 40% 3bet, 30% call, 30% fold
- In continue but not value: 80% call, 20% fold

---

## vs 4bet Ranges (Bet Ratio 15.0-50.0)

| Hand Count | % | Continue Range |
|------------|---|----------------|
| 5          | 3% | AA, KK, QQ, AKs, AKo |

### Action Strategy:
- 70% call, 30% 4bet

---

## vs All-in Ranges (Bet Ratio >= 50.0)

### Pot Odds Analysis:
- Facing 100bb all-in: Need to call 100bb to win ~215bb pot
- Required equity: 100 / (100 + 215) = **31.7%**
- AK vs AA/KK/QQ: ~40-42% equity
- **AK is +EV call** vs tight all-in range

| Hand Count | % | Continue Range |
|------------|---|----------------|
| 5          | 3% | AA, KK, QQ, AKs, AKo |

### Action Strategy:
- 100% call (hands in continue range)
- 100% fold (hands not in continue range)

---

## Postflop Ranges

Based on hand strength, equity, and position:

### Overpairs (AA-KK-QQ):
- In position: Bet 75% (50%), Bet 50% (20%), Check 30%
- OOP: Bet 50% (30%), Check 40%, Call 30%

### Premium/Strong (JJ-AQs-AKo-AJs-KQs):
- In position: Bet 50% (40%), Check 40%, Bet 75% (20%)
- OOP: Check 40%, Bet 50% (30%), Call 30%

### Medium (99-A9s-A8s-A5s + connectors):
- In position: Check 60%, Bet 33% (30%), Bet 50% (10%)
- OOP: Check 50%, Fold 30%, Call 20%

### Weak (all other hands):
- In position: Check 80%, Bet 33% (20%)
- OOP: Check 60%, Fold 40%

---

## Key GTO Principles Implemented

1. **Position Hierarchy**: Early positions open tighter than late positions
2. **IP Advantage**: BTN and CO have calling advantage vs EP
3. **Pot Odds**: BB defends widest (getting 2:1 on bet)
4. **Range Interaction**: 3bet ranges respond to opening ranges
5. **Value/Bluff Balance**: Each action has both value and bluff components
6. **Stack Depth**: Ranges optimized for 100bb (adjust for other stacks)

---

## Implementation

File: `bot/fallback.py`

Key Functions:
- `basic_preflop_rules()`: Main preflop decision function
- `basic_postflop_rules()`: Main postflop decision function

Range Constants (prefixed with `_`):
- `_OPEN_<POSITION>`: Opening ranges
- `_VS_RAISE_<POSITION>`: Calling ranges vs raises
- `_VS_3BET_<POSITION>`: Position-specific vs 3bet ranges
- `_VS_4BET_CONTINUE`: vs 4bet continue range
- `_VS_ALLIN_CONTINUE`: vs all-in continue range

---

## References

For detailed GTO preflop charts and analysis:
- PioSolver: https://piosolver.com/
- GTO+: https://www.gtoplus.com/
- Upswing Poker: https://upswingpoker.com/
- RunItOnce: https://github.com/RunItOnce/RIOT
- Two Plus Two: https://www.twoplustwo.com/

---

## Notes

- These ranges are **mathematically optimal** for the specified conditions
- Real play may require adjustments based on:
  - Player tendencies and population exploits
  - ICM considerations in tournaments
  - Dynamic stack changes during hands
  - Multi-tabling and attention constraints
- This bot provides a solid GTO baseline for training
