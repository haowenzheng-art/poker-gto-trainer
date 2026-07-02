# 完整动画系统实现计划

**目标：** 一次性实现所有动画 - 发牌、Fold、下注、推池、收池、Show牌

---

## 🎨 动画系统架构

### 文件结构

```
ui/qt/
  ├── main_window.py          # 动画信号连接和处理
  ├── client.py              # 添加动画信号
  ├── components/
  │   ├── seat_widget.py    # 添加筹码显示、Fold动画
  │   └── board_widget.py   # 添加公共牌动画
  └── animation.py          # 新建：动画管理器（可选）
```

---

## 📊 信号列表

### GameClient信号（client.py）

```python
# 现有信号
hand_started = pyqtSignal(dict)
action_processed = pyqtSignal(dict)
street_changed = pyqtSignal(str)
hand_ended = pyqtSignal(dict)
state_updated = pyqtSignal(dict)
bot_deciding = pyqtSignal(int)
hero_turn = pyqtSignal(dict)
bot_action = pyqtSignal(dict)
player_folded = pyqtSignal(int)

# 新增动画信号
card_dealt = pyqtSignal(dict)       # {seat, card_index, card_str}
chips_bet = pyqtSignal(dict)        # {seat, amount, action_type}
chips_to_pot = pyqtSignal(dict)     # {amount}
winner_collects_pot = pyqtSignal(dict) # {winner_seat, amount}
showdown_cards = pyqtSignal(dict)    # {seat: [card1, card2], ...}
```

---

## 📋 实现清单

### 1. GameClient：添加动画信号

**文件：** `client.py`

**修改内容：**
1. 在第26行（player_folded信号后）添加5个新信号
2. 在`start_hand`方法中发送`card_dealt`信号
3. 在`process_hero_action`和`_advance_to_next_actor`中发送`chips_bet`信号
4. 在`_end_betting_round`中发送`chips_to_pot`信号
5. 在`_end_hand`中发送`winner_collects_pot`和`showdown_cards`信号

---

### 2. MainWindow：连接动画信号

**文件：** `main_window.py`

**修改内容：**
1. 在`_connect_signals`方法中连接5个新信号
2. 添加对应的方法：
   - `_on_card_dealt` - 处理发牌动画
   - `_on_chips_bet` - 处理下注筹码动画
   - `_on_chips_to_pot` - 处理筹码推到底池
   - `_on_winner_collects_pot` - 处理赢家收池
   - `_on_showdown_cards` - 处理Show牌动画

3. 添加QTimer用于发牌动画延迟

---

### 3. SeatWidget：筹码显示和Fold动画

**文件：** `seat_widget.py`

**修改内容：**
1. 添加筹码显示（在牌下方）
2. 修改`set_bet`方法，显示筹码数量
3. 添加`show_chips_animation`方法
4. 改进`set_folded`方法，添加牌飞到弃牌堆的动画

---

### 4. BoardWidget：公共牌动画

**文件：** `board_widget.py`

**修改内容：**
1. 添加`add_card_with_animation`方法
2. 使用QPropertyAnimation实现翻牌动画

---

## 🎬 动画实现细节

### 动画1：发牌动画（最关键）

**实现逻辑：**

```python
def start_hand(self):
    state = self._table.start_hand()
    # ... 其他代码

    # 一张一张发牌
    card_deal_timer = QTimer()
    card_index = 0

    def deal_next_card():
        if card_index < 2:  # 每人2张牌
            for p in state.players:
                # 发给每个人的第N张牌
                self.card_dealt.emit({
                    "seat": p.seat,
                    "card_index": card_index,
                    "card_str": self._card_str(p.hand[card_index])
                })
            card_index += 1
            if card_index < 2:
                card_deal_timer.start(500)  # 每0.5秒发下一轮
        else:
            # 所有牌发完，开始Preflop
            self._advance_to_next_actor()

    # 开始发第一轮牌
    deal_next_card()
```

**UI处理：**
```python
def _on_card_dealt(self, info: dict):
    """Handle card dealt signal - add card to seat with animation."""
    seat = info["seat"]
    card_index = info["card_index"]
    card_str = info["card_str"]

    seats = self._table_surface.get_seats()
    if seat < len(seats):
        seat_widget = seats[seat]
        if card_index == 0:
            seat_widget._card1.set_card(card_str, face_up=False)
        else:
            seat_widget._card2.set_card(card_str, face_up=False)
```

---

### 动画2：Fold牌到弃牌堆

**简化实现：**
- 当前已实现（显示机器人头像）
- 可以后续添加飞牌动画

---

### 动画3：下注筹码动画

**实现逻辑：**

```python
# 在_on_bot_action和process_hero_action中
if action_type in ("bet", "raise", "call", "all-in"):
    self.chips_bet.emit({
        "seat": seat,
        "amount": amount,
        "action_type": action_type
    })
```

**UI处理：**
```python
def _on_chips_bet(self, info: dict):
    """Handle chips bet - show chips in front of player."""
    seat = info["seat"]
    amount = info["amount"]
    action_type = info["action_type"]

    seats = self._table_surface.get_seats()
    if seat < len(seats):
        seat_widget = seats[seat]
        seat_widget.show_chips(amount, action_type)
```

---

### 动画4：筹码推到底池

**实现逻辑：**
```python
# 在_end_betting_round中
self.chips_to_pot.emit({
    "amount": self._table.state.pot
})
```

**UI处理：**
```python
def _on_chips_to_pot(self, info: dict):
    """Handle chips to pot - clear seat chips, update pot display."""
    seats = self._table_surface.get_seats()
    for seat_widget in seats:
        seat_widget.clear_chips()

    # 更新底池显示
    board = self._table_surface.get_board()
    board.update_pot_display(info["amount"])
```

---

### 动画5：赢家收池

**实现逻辑：**
```python
# 在_end_hand中
self.winner_collects_pot.emit({
    "winner_seat": winner_seat,
    "amount": pot_size
})
```

**UI处理：**
```python
def _on_winner_collects_pot(self, info: dict):
    """Handle winner collects pot - animate chips to winner."""
    winner_seat = info["winner_seat"]
    amount = info["amount"]

    # 简化版：直接显示+amount
    # 可以后续添加筹码飞动画
    seats = self._table_surface.get_seats()
    if winner_seat < len(seats):
        seat_widget = seats[winner_seat]
        seat_widget.show_win_animation(f"+${amount}")
```

---

### 动画6：Show牌动画

**实现逻辑：**
```python
# 在_end_hand中
bot_cards = {}
for p in self._table.state.players:
    if not p.is_human and p.hand:
        bot_cards[p.seat] = (
            self._card_str(p.hand[0]),
            self._card_str(p.hand[1])
        )

self.showdown_cards.emit({
    "bot_cards": bot_cards,
    "hero_cards": hero_cards
})
```

**UI处理：**
```python
def _on_showdown_cards(self, info: dict):
    """Handle showdown cards - reveal all cards."""
    bot_cards = info["bot_cards"]
    hero_cards = info.get("hero_cards")

    seats = self._table_surface.get_seats()
    for seat, cards in bot_cards.items():
        if seat < len(seats):
            seat_widget = seats[seat]
            seat_widget._card1.set_card(cards[0], face_up=True)
            seat_widget._card2.set_card(cards[1], face_up=True)

    if hero_cards:
        # Hero cards
        hero_seat = 0
        if hero_seat < len(seats):
            seat_widget = seats[hero_seat]
            seat_widget._card1.set_card(hero_cards[0], face_up=True)
            seat_widget._card2.set_card(hero_cards[1], face_up=True)
```

---

## 🚀 实现优先级

### 第一批：核心动画（必须）
1. ✅ 发牌动画 - card_dealt信号
2. ✅ 下注筹码显示 - chips_bet信号
3. ✅ Show牌动画 - showdown_cards信号

### 第二批：增强动画（重要）
4. 筹码推底池 - chips_to_pot信号
5. 赢家收池 - winner_collects_pot信号
6. Fold飞牌动画（当前简化版已实现）

---

## 🧪 测试计划

### 测试1：发牌动画
- [ ] 一张一张发牌（从SB到BTN）
- [ ] 每人2张牌都显示
- [ ] 发牌间隔约0.5秒

### 测试2：下注筹码
- [ ] Bet/Raise时显示筹码数量
- [ ] 筹码显示在牌下方

### 测试3：Show牌
- [ ] Showdown时所有Bot明牌
- [ ] Hero的牌也明牌
- [ ] 牌面显示正确

### 测试4：完整流程
- [ ] 发牌→下注→Show牌流程流畅
- [ ] 无卡顿或延迟过长

---

## 📝 实现建议

**建议：分两批实现**

### 第一批（立即实现）：
1. GameClient：添加card_dealt信号
2. GameClient：在start_hand中实现发牌逻辑
3. MainWindow：连接card_dealt信号
4. MainWindow：实现_on_card_dealt方法
5. 测试发牌动画

### 第二批（第一批测试通过后）：
6. GameClient：添加chips_bet信号
7. GameClient：添加showdown_cards信号
8. MainWindow：连接新信号
9. MainWindow：实现对应方法
10. 测试所有动画

---

**请告诉我：你想第一批实现哪些动画？**