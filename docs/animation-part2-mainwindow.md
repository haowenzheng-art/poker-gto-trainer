# 完整动画系统 - 修改提示词 Part 2: MainWindow

**目标：** 在MainWindow中连接5个新信号并实现对应的处理方法

---

## 📋 修改文件：ui/qt/main_window.py

### 修改1：导入QTimer（如果还没导入）

**位置：** 第9行，确认有：

```python
from PyQt6.QtCore import Qt, QRectF, QPointF, QTimer
```

如果QTimer不在，添加它。

---

### 修改2：连接5个新动画信号

**位置：** 第333-340行，在`_connect_signals`方法中，在`self._client.player_folded.connect(self._on_player_folded)`后添加：

```python
        # Animation signals
        self._client.card_dealt.connect(self._on_card_dealt)
        self._client.chips_bet.connect(self._on_chips_bet)
        self._client.chips_to_pot.connect(self._on_chips_to_pot)
        self._client.winner_collects_pot.connect(self._on_winner_collects_pot)
        self._client.showdown_cards.connect(self._on_showdown_cards)
```

---

### 修改3：添加_on_card_dealt方法

**位置：** 在_on_bot_deciding方法后（约第585行），添加新方法：

```python
    def _on_card_dealt(self, info: dict):
        """Handle card dealt signal - add card to seat."""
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

### 修改4：添加_on_chips_bet方法

**位置：** 在_on_card_dealt方法后，添加新方法：

```python
    def _on_chips_bet(self, info: dict):
        """Handle chips bet signal - show chips in front of player."""
        seat = info["seat"]
        amount = info["amount"]
        action_type = info["action_type"]

        seats = self._table_surface.get_seats()
        if seat < len(seats):
            seat_widget = seats[seat]
            seat_widget.show_chips(amount, action_type)
```

---

### 修改5：添加_on_chips_to_pot方法

**位置：** 在_on_chips_bet方法后，添加新方法：

```python
    def _on_chips_to_pot(self, info: dict):
        """Handle chips to pot signal - clear seat chips, update pot display."""
        amount = info["amount"]

        # Clear chips from all seats
        seats = self._table_surface.get_seats()
        for seat_widget in seats:
            seat_widget.clear_chips()

        # Update pot display in status
        self._status_label.setText(f"Pot: ${amount}")
        self._status_label.setStyleSheet("color: #f39c12;")
```

---

### 修改6：添加_on_winner_collects_pot方法

**位置：** 在_on_chips_to_pot方法后，添加新方法：

```python
    def _on_winner_collects_pot(self, info: dict):
        """Handle winner collects pot signal - show win amount."""
        winner_seat = info["winner_seat"]
        amount = info["amount"]

        seats = self._table_surface.get_seats()
        if winner_seat < len(seats):
            seat_widget = seats[winner_seat]
            seat_widget.show_win_animation(f"+${amount}")
```

---

### 修改7：添加_on_showdown_cards方法

**位置：** 在_on_winner_collects_pot方法后，添加新方法：

```python
    def _on_showdown_cards(self, info: dict):
        """Handle showdown cards signal - reveal all cards."""
        bot_cards = info.get("bot_cards", {})
        hero_cards = info.get("hero_cards")

        seats = self._table_surface.get_seats()

        # Reveal bot cards
        for seat, cards in bot_cards.items():
            if seat < len(seats):
                seat_widget = seats[seat]
                # Only reveal if bot didn't fold
                if not seat_widget._is_folded:
                    seat_widget._card1.set_card(cards[0], face_up=True)
                    seat_widget._card2.set_card(cards[1], face_up=True)

        # Reveal hero cards
        if hero_cards:
            hero_seat = 0  # Assuming hero is seat 0
            if hero_seat < len(seats):
                seat_widget = seats[hero_seat]
                seat_widget._card1.set_card(hero_cards[0], face_up=True)
                seat_widget._card2.set_card(hero_cards[1], face_up=True)
```

---

## ✅ 修改完成检查清单

- [ ] 连接了5个新动画信号
- [ ] 添加了_on_card_dealt方法
- [ ] 添加了_on_chips_bet方法
- [ ] 添加了_on_chips_to_pot方法
- [ ] 添加了_on_winner_collects_pot方法
- [ ] 添加了_on_showdown_cards方法

---

## 🚀 下一步

完成后，继续修改seat_widget.py（Part 3）。