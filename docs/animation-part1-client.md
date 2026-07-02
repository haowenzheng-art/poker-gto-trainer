# 完整动画系统 - 修改提示词 Part 1: GameClient

**目标：** 在GameClient中添加5个动画信号和发牌逻辑

---

## 📋 修改文件：ui/qt/client.py

### 修改1：添加5个新动画信号

**位置：** 第26行，在`player_folded = pyqtSignal(int)`后添加：

```python
# Animation signals
card_dealt = pyqtSignal(dict)           # {seat, card_index, card_str}
chips_bet = pyqtSignal(dict)            # {seat, amount, action_type}
chips_to_pot = pyqtSignal(dict)         # {amount}
winner_collects_pot = pyqtSignal(dict)   # {winner_seat, amount}
showdown_cards = pyqtSignal(dict)        # {seat: [card1, card2], ...}
```

---

### 修改2：添加发牌计时器和状态变量

**位置：** 在`__init__`方法中（第36行，在`self._hand_decisions = []`后添加）：

```python
# Card dealing animation
self._card_deal_timer = QTimer()
self._card_deal_timer.timeout.connect(self._deal_next_card)
self._card_deal_timer.setSingleShot(True)
self._dealing_cards = False
self._current_card_round = 0  # 0 or 1 (first or second card)
```

同时，在文件顶部添加QTimer导入：

```python
from PyQt6.QtCore import QObject, pyqtSignal, QTimer
```

---

### 修改3：添加发牌方法

**位置：** 在文件末尾（第247行后）添加新方法：

```python
def _deal_next_card(self):
    """Deal the next round of cards."""
    if not self._table or not self._dealing_cards:
        return

    state = self._table.state

    # Deal this card round to all players
    if self._current_card_round < 2:  # Each player gets 2 cards
        for p in state.players:
            if p.hand and len(p.hand) > self._current_card_round:
                card = p.hand[self._current_card_round]
                self.card_dealt.emit({
                    "seat": p.seat,
                    "card_index": self._current_card_round,
                    "card_str": self._card_str(card),
                })

        self._current_card_round += 1

        if self._current_card_round < 2:
            # Schedule next card round
            self._card_deal_timer.start(500)  # 0.5 second delay
        else:
            # All cards dealt, start preflop
            self._dealing_cards = False
            self._advance_to_next_actor()
```

---

### 修改4：修改start_hand方法实现发牌动画

**位置：** 第52-65行，完整替换`start_hand`方法：

```python
def start_hand(self):
    """Deal a new hand with animation."""
    if not self._table:
        self.new_game()
    self._hand_decisions = []
    state = self._table.start_hand()
    if self._session:
        self._session.start_hand()
    self.hand_started.emit({
        "hand_number": self._table.hand_number,
        "num_players": self._num_players,
    })
    self._emit_state()

    # Start card dealing animation
    self._dealing_cards = True
    self._current_card_round = 0
    self._deal_next_card()
```

---

### 修改5：在process_hero_action中发送chips_bet信号

**位置：** 第67-78行，修改`process_hero_action`方法：

```python
def process_hero_action(self, action: Action):
    """Process a hero action from the UI."""
    if not self._table or self._table.state.is_hand_over:
        return
    state = self._table.state
    self._record_decision(0, action, "hero")

    # Emit chips bet signal for betting actions
    if action.type.value in ("bet", "raise", "call", "all-in"):
        pos_name = self._table.get_position_name(0)
        self.chips_bet.emit({
            "seat": 0,
            "amount": action.amount or 0,
            "action_type": action.type.value,
        })

    state = self._table.process_action(action)
    self._emit_state()
    if not state.is_hand_over:
        self._advance_to_next_actor()
    else:
        self._end_hand()
```

---

### 修改6：在_advance_to_next_actor中发送chips_bet信号

**位置：** 第135-162行，修改Bot行动部分：

```python
        else:
            # Bot's turn - only process one bot action
            bot = self._bots.get(current.seat)
            if not bot:
                bot = GTOBot(current, loader=self._shared_loader)

            self.bot_deciding.emit(current.seat)
            available = self._table.get_available_actions()
            pos_name = self._table.get_position_name(current.seat)
            action = bot.decide(state, available, pos_name)

            # Emit bot action signal
            self.bot_action.emit({
                "seat": current.seat,
                "action_type": action.type.value,
                "amount": action.amount,
                "position": pos_name,
            })

            # Emit chips bet signal for betting actions
            if action.type.value in ("bet", "raise", "call", "all-in"):
                self.chips_bet.emit({
                    "seat": current.seat,
                    "amount": action.amount or 0,
                    "action_type": action.type.value,
                })

            # Process action
            state = self._table.process_action(action)
            self._record_decision(current.seat, action, bot.last_source)
            self._emit_state()

            # Check if hand over
            if state.is_hand_over:
                self._end_hand()
```

---

### 修改7：修改_end_hand方法发送winner_collects_pot和showdown_cards信号

**位置：** 第164-197行，完整替换`_end_hand`方法：

```python
def _end_hand(self):
    if not self._table:
        return
    results = self._table.get_showdown_results()
    hero = self._table.hero
    hero_change = hero.stack - (self._stack_bb * self._table.bb_amount)
    winner_name = ""
    winner_seat = 0
    pot_size = self._table.state.pot

    if results and results.get("distributions"):
        dist = results["distributions"][0]
        winner_seat = dist["winners"][0]
        for p in self._table.state.players:
            if p.seat == winner_seat:
                winner_name = p.name
                break

    # Build bot summary for the dialog — include revealed hands
    bot_cards = {}
    for p in self._table.state.players:
        if not p.is_human and p.hand:
            bot_cards[p.seat] = (
                self._card_str(p.hand[0]), self._card_str(p.hand[1]))

    if self._session:
        self._session.end_hand(winner=winner_name, pot_size=pot_size,
                                hero_stack_change=hero_change)

    # Emit winner collects pot signal
    self.winner_collects_pot.emit({
        "winner_seat": winner_seat,
        "amount": pot_size,
    })

    # Emit showdown cards signal
    showdown_data = {
        "bot_cards": bot_cards,
    }
    if hero.hand:
        showdown_data["hero_cards"] = (
            self._card_str(hero.hand[0]),
            self._card_str(hero.hand[1]),
        )
    self.showdown_cards.emit(showdown_data)

    self.hand_ended.emit({
        "winner": winner_name,
        "pot_size": pot_size,
        "hero_stack_change": hero_change,
        "results": results,
        "decisions": list(self._hand_decisions),
        "bot_cards": bot_cards,
    })
```

---

## ✅ 修改完成检查清单

- [ ] 添加了5个新动画信号
- [ ] 添加了发牌计时器和状态变量
- [ ] 添加了_deal_next_card方法
- [ ] 修改了start_hand方法实现发牌动画
- [ ] 在process_hero_action中发送chips_bet信号
- [ ] 在_advance_to_next_actor中发送chips_bet信号
- [ ] 修改了_end_hand方法发送winner_collects_pot和showdown_cards信号

---

## 🚀 下一步

完成后，继续修改main_window.py（Part 2）和seat_widget.py（Part 3）。