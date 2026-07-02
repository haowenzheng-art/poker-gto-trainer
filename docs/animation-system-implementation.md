# 动画系统实现文档

## 概述

Week 5 动画效果系统已成功实现。该系统提供了流畅、专业的扑克牌桌动画效果，包括发牌、翻牌、筹码移动、玩家动作指示和Fold效果。

---

## 文件结构

### 新创建的文件

```
ui/qt/animations/
├── __init__.py                    # 模块初始化
├── animation_manager.py           # 动画管理器（核心）
├── card_animations.py             # 卡片动画
├── chip_animations.py             # 筹码动画
└── seat_animations.py             # 座位动画
```

### 修改的文件

```
ui/qt/main_window.py              # 集成动画管理器
ui/qt/client.py                   # 添加街道变化信号处理
ui/qt/components/board_widget.py  # 增强公共牌翻转动画
```

---

## 实现的功能

### 1. 发牌动画 (`card_animations.py`)

**功能描述：**
- 扑克牌从牌堆（桌面中心）飞到各玩家位置
- 带有缩放和透明度动画
- 支持牌堆位置配置

**关键方法：**
- `deal_card()`: 发牌动画，包含位置移动、缩放和淡入
- `flip_card()`: 3D翻转动画
- `reveal_community_cards()`: 逐张揭示公共牌

**动画参数：**
- 持续时间：200-500ms（可配置）
- 缓动曲线：OutCubic（平滑减速）
- 缩放：从0.3倍到1.0倍

### 2. 翻牌动画 (`card_animations.py`)

**功能描述：**
- 卡片3D翻转效果
- 从背面翻到正面或相反
- 支持并行的多张牌翻转

**关键方法：**
- `flip_card()`: 单张牌翻转
- `reveal_community_cards()`: 批量翻转，带延迟

**动画效果：**
- 中点时翻转卡片（flip_scale = 0）
- 使用InOutCubic缓动曲线
- 时长300ms

### 3. 筹码移动动画 (`chip_animations.py`)

**功能描述：**
- 筹码出现时的弹出动画
- 筹码移动到底池
- 赢家收集筹码动画

**关键方法：**
- `show_bet_chips()`: 显示下注筹码（弹出效果）
- `move_chips_to_pot()`: 筹码移到底池（淡出）
- `collect_chips_by_winner()`: 赢家收集筹码
- `animate_pot_increase()`: 底池金额递增动画

**动画效果：**
- 弹出：从0倍缩放到1倍（OutBack缓动）
- 移动：淡出到透明（InCubic缓动）
- 底池计数：逐步递增显示

### 4. 玩家动作指示动画 (`seat_animations.py`)

**功能描述：**
- 当前玩家高亮显示
- Fold卡片变灰和消失
- 赢家奖杯和金额显示
- 动作文本显示

**关键方法：**
- `highlight_current_player()`: 高亮当前行动玩家
- `animate_fold()`: Fold动画（卡片变灰淡出）
- `animate_win()`: 赢家动画（奖杯+金额）
- `animate_action()`: 显示动作文本
- `animate_stack_update()`: 筹码堆更新（闪烁效果）

**动画效果：**
- 高亮：边框发光效果
- Fold：卡片透明度降至0.3，显示机器人头像
- 赢家：显示🏆图标和金额，3秒后消失
- 筹码变化：绿色闪烁（赢）或红色闪烁（输）

### 5. Fold卡片动画 (`seat_animations.py`)

**功能描述：**
- Fold时卡片变灰
- 卡片淡出效果
- 显示机器人头像代替卡片

**关键方法：**
- `animate_fold()`: 完整Fold动画流程

**动画流程：**
1. 卡片透明度从1.0降至0.3（300ms）
2. 卡片隐藏
3. 显示🏴 emoji标记
4. 座位边框变暗

---

## 动画管理器 (`AnimationManager`)

### 核心功能

动画管理器提供统一的接口来控制所有游戏动画：

```python
# 初始化
animation_manager = AnimationManager(table_surface)

# 配置
animation_manager.set_enabled(True)      # 启用/禁用动画
animation_manager.set_duration(350)       # 设置动画时长（200-500ms）
animation_manager.set_deck_position(pos)  # 设置牌堆位置
animation_manager.update_pot_center(center)  # 更新底池中心位置

# 卡片动画
animation_manager.deal_card(seat, card_index, card_str, callback)
animation_manager.flip_card(seat, card_index, callback)
animation_manager.reveal_community_cards(card_strings, callback)
animation_manager.fold_cards(seat, callback)

# 筹码动画
animation_manager.show_bet_chips(seat, amount, action_type, callback)
animation_manager.move_chips_to_pot(callback)
animation_manager.collect_chips_by_winner(winner_seat, amount, callback)

# 座位动画
animation_manager.highlight_current_player(seat, callback)
animation_manager.clear_all_highlights(callback)
animation_manager.animate_win(seat, amount, callback)
animation_manager.animate_action(seat, action_type, amount, callback)
animation_manager.animate_stack_update(seat, old_stack, new_stack, callback)
```

### 配置选项

- **动画启用/禁用**：`set_enabled(True/False)`
  - 可通过设置对话框配置
  - 禁用后所有动画立即完成，不阻塞流程

- **动画时长**：`set_duration(200-500)`
  - 推荐200-500ms
  - 默认350ms
  - 可根据用户偏好调整

---

## 信号集成

### GameClient 信号

```python
# 动画相关信号
card_dealt = pyqtSignal(dict)              # {seat, card_index, card_str}
chips_bet = pyqtSignal(dict)               # {seat, amount, action_type}
chips_to_pot = pyqtSignal(dict)            # {amount}
winner_collects_pot = pyqtSignal(dict)     # {winner_seat, amount}
showdown_cards = pyqtSignal(dict)           # {bot_cards: {seat: [card1, card2]}, hero_cards}
```

### 信号触发时机

| 信号 | 触发时机 | 动画效果 |
|------|----------|----------|
| `card_dealt` | 发牌时（start_hand） | 发牌动画（飞到玩家位置） |
| `chips_bet` | 玩家下注时 | 显示筹码弹出动画 |
| `chips_to_pot` | 街道变化时 | 筹码移到底池 |
| `winner_collects_pot` | Hand结束 | 赢家收集筹码动画 |
| `showdown_cards` | Showdown时 | 揭示所有牌（翻转动画） |
| `player_folded` | 玩家Fold | Fold动画（卡片变灰） |

---

## MainWindow 集成

### 初始化

```python
class MainWindow(QMainWindow):
    def __init__(self):
        # ... 其他初始化代码 ...

        # 初始化动画管理器
        self._animation_manager = AnimationManager(self._table_surface)
        self._table_surface.set_animation_manager(self._animation_manager)

        # 设置牌堆位置
        QTimer.singleShot(100, self._setup_deck_position)
```

### 动画信号处理器

```python
# 连接动画信号
self._client.card_dealt.connect(self._on_card_dealt)
self._client.chips_bet.connect(self._on_chips_bet)
self._client.chips_to_pot.connect(self._on_chips_to_pot)
self._client.winner_collects_pot.connect(self._on_winner_collects_pot)
self._client.showdown_cards.connect(self._on_showdown_cards)

# 处理方法
def _on_card_dealt(self, info: dict):
    self._animation_manager.deal_card(seat, card_index, card_str)

def _on_chips_bet(self, info: dict):
    self._animation_manager.show_bet_chips(seat, amount, action_type)

def _on_chips_to_pot(self, info: dict):
    self._animation_manager.move_chips_to_pot()

def _on_winner_collects_pot(self, info: dict):
    self._animation_manager.collect_chips_by_winner(winner_seat, amount)

def _on_showdown_cards(self, info: dict):
    # Flip cards with animation
    for seat, cards in bot_cards.items():
        QTimer.singleShot(100, lambda s=seat: self._animation_manager.flip_card(s, 0))
        QTimer.singleShot(200, lambda s=seat: self._animation_manager.flip_card(s, 1))
```

---

## 增强的Widget类

### AnimatedCardWidget

继承自 `CardWidget`，添加透明度支持：
- `opacity` 属性：控制透明度（0.0-1.0）
- `fade_in()` / `fade_out()`：淡入/淡出动画

### AnimatedChipStackWidget

继承自 `ChipStackWidget`，添加动画支持：
- `opacity` 属性：透明度
- `scale` 属性：缩放比例
- `pop_in()`：弹出动画
- `fade_out()`：淡出动画
- `collect()`：收集动画（缩小到中心）

### AnimatedSeatWidget

继承自 `SeatWidget`，添加高亮脉冲：
- `glow_intensity` 属性：发光强度
- `set_highlight_pulse()`：设置脉冲动画
- `start_pulse_animation()`：开始脉冲
- `stop_pulse_animation()`：停止脉冲

---

## 性能优化

1. **非阻塞设计**：所有动画使用QPropertyAnimation，不阻塞游戏流程
2. **可配置禁用**：性能较低的设备可禁用动画
3. **并行动画**：多个动画可并行运行，提升流畅度
4. **资源清理**：动画结束后自动清理，避免内存泄漏

---

## 测试建议

### 功能测试

1. **发牌动画测试**
   - 启动新游戏
   - 观察牌从中心飞到各玩家位置
   - 验证每张牌独立动画，间隔200ms

2. **翻牌动画测试**
   - Flop时观察3张牌逐张翻转
   - Turn/River时单张牌翻转
   - Showdown时所有玩家牌翻转

3. **筹码动画测试**
   - 玩家下注时观察筹码弹出
   - 街道变化时观察筹码移到底池
   - 赢家观察筹码收集动画

4. **Fold动画测试**
   - 玩家Fold时观察卡片变灰
   - 验证机器人头像显示

5. **完整流程测试**
   - 连续进行5-10手牌
   - 验证所有动画流畅无卡顿
   - 检查内存占用稳定性

### 性能测试

1. **动画禁用测试**
   - 禁用动画后验证游戏流程正常
   - 确认无动画时无阻塞

2. **多玩家测试**
   - 测试9人桌动画性能
   - 验证并行动画流畅性

---

## 配置说明

### 设置对话框集成

在设置对话框中添加动画选项：

```python
class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        # ...

        # 动画设置
        self._animations_enabled = QCheckBox("Enable Animations")
        self._animations_enabled.setChecked(True)
        self._animation_duration = QSlider(Qt.Horizontal)
        self._animation_duration.setRange(200, 500)
        self._animation_duration.setValue(350)

    def apply_settings(self):
        enabled = self._animations_enabled.isChecked()
        duration = self._animation_duration.value()
        # 保存到设置文件
        # 应用到动画管理器
```

---

## 已知问题和限制

1. **牌堆位置依赖**：需要在窗口大小调整后更新牌堆位置
2. **并发动画**：大量并行动画可能影响低端设备性能
3. **内存占用**：长时间运行可能需要优化动画清理逻辑

---

## 未来扩展

1. **自定义动画主题**：支持用户自定义动画效果
2. **动画曲线配置**：允许用户选择缓动曲线类型
3. **动画预设**：提供"快"、"普通"、"慢"三种预设
4. **高级效果**：添加粒子效果、3D变换等高级动画

---

## 总结

动画系统已成功实现以下要求：

✅ 创建 `ui/qt/animations/` 目录和动画系统
✅ 实现发牌动画（扑克牌从牌堆飞到各玩家位置）
✅ 实现翻牌动画（公共牌逐张显示，带翻转效果）
✅ 实现筹码移动动画（玩家筹码移动到底池）
✅ 实现玩家动作指示动画（高亮当前行动玩家）
✅ 实现Fold卡片动画（卡片变成灰色并消失）

所有动画时长控制在200-500ms之间，支持动画暂停和禁用，不阻塞游戏流程，使用并行动画提升流畅度。