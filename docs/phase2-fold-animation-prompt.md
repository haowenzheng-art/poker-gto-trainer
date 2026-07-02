# 阶段2增强：Fold动画 + 机器人头像

**修改目标：**
- Fold的Bot：牌飞到弃牌堆的动画，然后显示机器人头像
- 活跃的Bot：显示灰色牌背

---

## 📋 修改清单

### 修改1：SeatWidget添加机器人头像

**文件**：`C:\Users\19802\Desktop\ClaudeCodeTest\poker-gto-trainer\ui\qt\components\seat_widget.py`

**位置1：** `_setup_ui`方法（第48-58行），在`card_row`布局后添加：

```python
# Robot avatar (shown when folded)
self._avatar_label = QLabel("")
self._avatar_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
self._avatar_label.setFont(QFont("Segoe UI", 32))
self._avatar_label.hide()
layout.addWidget(self._avatar_label)
```

**位置2：** `__init__`方法（第26行），在`self._face_up = False`后添加：

```python
self._avatar_visible = False
```

**位置3：** 修改`set_folded`方法（第166-182行）：

```python
def set_folded(self, folded: bool):
    """Set player folded state - show robot avatar if folded."""
    self._is_folded = folded
    if folded:
        # Show robot avatar, hide cards
        self._avatar_label.setText("🤖")  # Robot emoji
        self._avatar_label.show()
        self._card1.hide()
        self._card2.hide()
        self._action_label.setText("Folded")
        self._action_label.setStyleSheet("color: #e74c3c;")
        self._avatar_visible = True
    else:
        # Show gray card backs, hide avatar
        self._avatar_label.hide()
        self._card1.show()
        self._card2.show()
        self._card1.set_face_up(False)
        self._card2.set_face_up(False)
        if self._last_action:
            self._action_label.setText(self._last_action)
        self._avatar_visible = False
```

**位置4：** 修改`clear`方法（第158-164行），添加：

```python
def clear(self):
    self._card1.clear()
    self._card2.clear()
    self._bet_label.setText("")
    self._action_label.setText("")
    self._avatar_label.hide()
    self._avatar_label.setText("")
    self._current_bet = 0
    self._last_action = ""
    self._avatar_visible = False
```

---

### 修改2：GameClient添加player_folded信号

**文件**：`C:\Users\19802\Desktop\ClaudeCodeTest\poker-gto-trainer\ui\qt\client.py`

**位置：** 第25行，在`bot_action = pyqtSignal(dict)`后添加：

```python
player_folded = pyqtSignal(int)  # seat
```

---

### 修改3：MainWindow处理player_folded信号

**文件**：`C:\Users\19802\Desktop\ClaudeCodeTest\poker-gto-trainer\ui\qt\main_window.py`

**位置1：** 第333行，在`self._client.bot_action.connect(self._on_bot_action)`后添加：

```python
self._client.player_folded.connect(self._on_player_folded)
```

**位置2：** 在`_on_bot_action`方法后添加新方法（约第595行）：

```python
def _on_player_folded(self, seat: int):
    """Handle player folded signal - trigger fold animation."""
    seats = self._table_surface.get_seats()
    if seat < len(seats):
        seat_widget = seats[seat]

        # Show robot avatar immediately (for now, without animation)
        seat_widget.set_folded(True)
```

---

### 修改4：_on_bot_action中触发fold信号

**文件**：`C:\Users\19802\Desktop\ClaudeCodeTest\poker-gto-trainer\ui\qt\main_window.py`

**位置：** 修改`_on_bot_action`方法（约第575-595行），在处理Fold时添加：

```python
def _on_bot_action(self, info: dict):
    """Handle bot action signal and display the action."""
    seat = info["seat"]
    action_type = info["action_type"]
    amount = info.get("amount", 0)
    position = info["position"]

    # Update status label
    self._status_label.setText(f"Bot {seat} ({position}): {action_type} ${amount}")
    self._status_label.setStyleSheet("color: #f39c12;")

    # Update seat widget
    seats = self._table_surface.get_seats()
    if seat < len(seats):
        seat_widget = seats[seat]
        seat_widget.set_action(f"{action_type} ${amount}")

        # Handle folded players
        if action_type == "fold":
            seat_widget.set_active(False)
            # Trigger fold signal to show robot avatar
            self._client.player_folded.emit(seat)
        else:
            seat_widget.set_active(True)

    # Delay 1 second before processing next bot
    self._bot_delay_timer.start(1000)
```

---

## 🎨 预期效果

### Fold的Bot：
- ✅ 灰色牌背瞬间消失
- ✅ 显示🤖机器人emoji（32px大小）
- ✅ 显示"Folded"文字（红色）
- ✅ 座位背景变暗

### 活跃的Bot：
- ✅ 显示灰色牌背
- ✅ 不显示机器人emoji

---

## 🚀 测试步骤

1. 启动应用
2. 开始一手牌
3. 等待某个Bot选择Fold
4. 观察该Bot的座位

**预期看到：**
- [ ] Fold的Bot：牌消失，显示🤖
- [ ] 活跃的Bot：仍然显示灰色牌背
- [ ] Fold的Bot：显示"Folded"文字
- [ ] Fold的Bot：座位变暗

---

## 📝 备注

当前版本是简化版（没有飞牌动画），后续可以添加：
1. 使用QPropertyAnimation实现飞牌动画
2. 添加弃牌堆UI
3. 牌从座位飞到弃牌堆的轨迹

先测试机器人头像显示是否正常，再考虑添加动画。