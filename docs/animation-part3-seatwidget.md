# 完整动画系统 - 修改提示词 Part 3: SeatWidget

**目标：** 在SeatWidget中添加筹码显示和相关方法

---

## 📋 修改文件：ui/qt/components/seat_widget.py

### 修改1：添加筹码显示label

**位置：** 在`_setup_ui`方法中（第73行，在Last action label后添加）：

```python
        # Last action
        self._action_label = QLabel("")
        self._action_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._action_label.setFont(QFont("Segoe UI", 8))
        layout.addWidget(self._action_label)

        # Chips display (for animation)
        self._chips_label = QLabel("")
        self._chips_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._chips_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self._chips_label.setStyleSheet("color: #f39c12; font-size: 14px;")
        self._chips_label.hide()
        layout.addWidget(self._chips_label)
```

---

### 修改2：添加筹码数量和赢钱显示状态变量

**位置：** 在`__init__`方法中（第26行，在`self._avatar_visible = False`后添加）：

```python
        self._avatar_visible = False
        self._chips_display = ""
        self._win_display = ""
```

---

### 修改3：添加show_chips方法

**位置：** 在文件末尾（在`seat`属性前，第185行），添加新方法：

```python
    def show_chips(self, amount: int, action_type: str):
        """Show chips amount in front of player."""
        if amount == 0:
            return

        self._chips_label.setText(f"💰 ${amount}")
        self._chips_label.show()

        # Different colors for different actions
        color_map = {
            "bet": "#e67e22",      # Orange
            "raise": "#d35400",    # Dark orange
            "call": "#27ae60",     # Green
            "all-in": "#9b59b6",   # Purple
        }
        color = color_map.get(action_type, "#f39c12")
        self._chips_label.setStyleSheet(f"color: {color}; font-size: 14px; font-weight: bold;")
```

---

### 修改4：添加clear_chips方法

**位置：** 在show_chips方法后，添加新方法：

```python
    def clear_chips(self):
        """Clear chips display."""
        self._chips_label.setText("")
        self._chips_label.hide()
        self._chips_display = ""
```

---

### 修改5：添加show_win_animation方法

**位置：** 在clear_chips方法后，添加新方法：

```python
    def show_win_animation(self, win_amount: str):
        """Show win amount when player wins pot."""
        self._chips_label.setText(f"🏆 {win_amount}")
        self._chips_label.show()
        self._chips_label.setStyleSheet("color: #2ecc71; font-size: 16px; font-weight: bold;")

        # Auto-hide after 3 seconds
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(3000, lambda: self.clear_chips())
```

---

### 修改6：修改clear方法清除筹码显示

**位置：** 第158-164行，修改`clear`方法：

```python
    def clear(self):
        self._card1.clear()
        self._card2.clear()
        self._bet_label.setText("")
        self._action_label.setText("")
        self._avatar_label.hide()
        self._avatar_label.setText("")
        self._chips_label.setText("")
        self._chips_label.hide()
        self._current_bet = 0
        self._last_action = ""
        self._avatar_visible = False
        self._chips_display = ""
        self._win_display = ""
        self._is_folded = False
```

---

## ✅ 修改完成检查清单

- [ ] 添加了筹码显示label
- [ ] 添加了筹码数量和赢钱显示状态变量
- [ ] 添加了show_chips方法
- [ ] 添加了clear_chips方法
- [ ] 添加了show_win_animation方法
- [ ] 修改了clear方法清除筹码显示

---

## 🎨 筹码显示效果

**下注时显示：**
```
💰 $150
```

**赢家显示：**
```
🏆 +$450
```

**颜色方案：**
- Bet: 橙色 (#e67e22)
- Raise: 深橙色 (#d35400)
- Call: 绿色 (#27ae60)
- All-in: 紫色 (#9b59b6)
- 赢家: 亮绿色 (#2ecc71)

---

## 🚀 完成

所有3个文件修改完成后，整个动画系统就完成了！

测试时请检查：
1. 发牌动画（一张一张）
2. 下注筹码显示（💰 $金额）
3. 筹码清空（每条街结束）
4. 赢家显示（🏆 +金额）
5. Show牌动画（所有玩家明牌）