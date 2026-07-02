# Poker GTO Trainer - 真实扑克体验需求分析

**日期：** 2026-05-06
**用户：** Leon

---

## 当前实现 vs 用户期望对比

| 功能 | 当前状态 | 用户期望 | 状态 |
|------|----------|----------|------|
| 座位顺时针旋转 | ✅ 已实现 | BB→SB | ✅ OK |
| Raise规则 | ⚠️ 部分实现 | 最小1bb，加注最小2倍，All-in后不能加注 | ❌ 需要验证 |
| 对手轮流action | ❌ 一次性处理 | 一个接一个看到每个人行动 | ❌ 需要重做 |
| 翻前顺序 | ✅ 已实现 | UTG→...→BB | ✅ OK |
| 翻后顺序 | ✅ 已实现 | SB→BB→...→BTN | ✅ OK |
| 发牌动画 | ❌ 无动画 | 一张一张发，从SB到BTN | ❌ 需要添加 |
| 下注筹码动画 | ❌ 无动画 | 显示筹码放到面前 | ❌ 需要添加 |
| Fold视觉区分 | ❌ 无区分 | Fold玩家无牌，活跃玩家显示灰色牌背 | ❌ 需要添加 |
| 筹码推底池动画 | ❌ 无动画 | 每条街结束筹码推到底池 | ❌ 需要添加 |
| 赢家筹码动画 | ❌ 无动画 | 筹码移动到赢家，显示+多少 | ❌ 需要添加 |
| 训练模式Fold观战 | ❌ 不支持 | Fold后可以看bot打完，bot明牌 | ❌ 需要添加 |
| 连续发牌 | ❌ 需要按Next Hand | 自动发下一手 | ❌ 需要修改 |
| 历史手牌查看 | ❌ Week 4任务 | 手动查看历史 | ⏳ 待开发 |

---

## 核心问题分析

### 问题1：Bot行动一次性处理

**当前代码（ui/qt/client.py）：**
```python
def _advance_to_next_actor(self):
    while not state.is_hand_over:
        # ... 如果是Bot，立即处理
        action = bot.decide(state, available, pos_name)
        # 立即处理所有Bot，无延迟
```

**问题：** 所有Bot的行动在一个while循环中一次性处理完，用户看不到Bot依次行动的过程。

**影响：** 就像"下文字象棋"，啥也看不到就到我action了。

---

### 问题2：缺少动画系统

**当前状态：**
- 发牌：立即所有牌同时出现
- 下注：立即底池更新
- Fold：立即玩家状态改变

**用户期望：**
- 发牌：一张一张发，从SB到BTN
- 下注：筹码放到面前的动画
- Fold：明显的视觉区分
- 底池：筹码推到底池的动画

---

### 问题3：训练模式不支持Fold后观战

**当前状态：**
- Hero fold后游戏直接结束
- 无法观看Bot如何完成这手牌

**用户期望：**
- Hero fold后可以选择看Bot打完
- Bot会明牌
- 然后自动发下一手

---

### 问题4：需要手动按Next Hand

**当前状态：**
- 每手牌结束后需要按"Next Hand"按钮

**用户期望：**
- 自动发下一手
- 如果需要查看历史，去历史手牌里看

---

## 实现方案

### 方案A：渐进式改进（推荐）

**优点：**
- 保持代码稳定
- 分阶段实现
- 每个阶段可以测试

**阶段1：Bot行动可视化**
- 修改`_advance_to_next_actor`，每次只处理一个Bot行动
- 添加信号：`bot_action` - Bot行动后发送
- UI接收信号后显示Bot的行动
- 延迟0.5-1秒处理下一个Bot

**阶段2：基础动画**
- 发牌动画：添加`card_dealt`信号，一张一张发
- 下注动画：添加`player_bet`信号，显示筹码
- Fold动画：修改SeatWidget，Fold玩家不显示牌

**阶段3：筹码动画**
- 筹码推底池：添加`street_ended`信号，筹码推到底池
- 赢家筹码：添加`hand_won`信号，筹码移动到赢家

**阶段4：训练模式**
- Fold后观战：添加"Watch"按钮
- Bot明牌：showdown前显示所有Bot的牌

**阶段5：连续发牌**
- 自动发下一手：hand_ended后延迟2秒自动start_hand

---

### 方案B：一次性重做

**优点：**
- 代码更整洁
- 一次性完成所有功能

**缺点：**
- 风险高，可能引入bug
- 测试难度大
- 不建议

---

## 详细实现计划

### 阶段1：Bot行动可视化（优先级：高）

#### 1.1 修改GameClient信号

添加新信号：
```python
bot_action = pyqtSignal(dict)  # {seat, action_type, amount, position}
```

#### 1.2 修改_advance_to_next_actor

```python
def _advance_to_next_actor(self):
    # 只处理下一个行动者，不一次性处理所有Bot
    if not self._table:
        return
    state = self._table.state

    current = state.get_player_at_seat(state.current_seat)
    if not current or not current.can_act():
        return

    if current.is_human:
        # Hero's turn
        available = self._table.get_available_actions()
        pos_name = self._table.get_position_name(current.seat)
        gto_hint = self._get_gto_hint(current, available, pos_name)
        self.hero_turn.emit({
            "available_actions": [(a.type.value, a.amount) for a in available],
            "gto_hint": gto_hint,
            "position": pos_name,
            "current_bet": state.current_bet,
            "pot": state.pot,
        })
    else:
        # Bot's turn - 只处理一个Bot
        bot = self._bots.get(current.seat)
        if not bot:
            bot = GTOBot(current, loader=self._shared_loader)

        self.bot_deciding.emit(current.seat)
        available = self._table.get_available_actions()
        pos_name = self._table.get_position_name(current.seat)
        action = bot.decide(state, available, pos_name)

        # 发送Bot行动信号
        self.bot_action.emit({
            "seat": current.seat,
            "action_type": action.type.value,
            "amount": action.amount,
            "position": pos_name,
        })

        # 处理行动
        state = self._table.process_action(action)
        self._record_decision(current.seat, action, "bot")
        self._emit_state()

        # 检查是否结束
        if state.is_hand_over:
            self._end_hand()
        else:
            # 继续下一个行动者
            self._advance_to_next_actor()
```

#### 1.3 MainWindow处理bot_action信号

```python
def _on_bot_action(self, info: dict):
    """处理Bot行动信号，显示Bot的行动"""
    seat = info["seat"]
    action_type = info["action_type"]
    amount = info["amount"]
    position = info["position"]

    # 显示状态消息
    self._status_label.setText(f"Bot {seat} ({position}): {action_type} ${amount}")

    # 更新座位状态
    seats = self._table_surface.get_seats()
    if seat < len(seats):
        seats[seat].set_action(f"{action_type} ${amount}")
```

#### 1.4 添加延迟（可选）

使用QTimer延迟处理下一个Bot：
```python
self._bot_delay_timer = QTimer()
self._bot_delay_timer.timeout.connect(self._advance_to_next_actor)

def _on_bot_action(self, info: dict):
    # ... 处理Bot行动
    # 延迟1秒后处理下一个Bot
    self._bot_delay_timer.start(1000)
```

---

### 阶段2：基础动画（优先级：中）

#### 2.1 发牌动画

添加信号：
```python
card_dealt = pyqtSignal(dict)  # {seat, card}
```

修改start_hand：
```python
def start_hand(self):
    state = self._table.start_hand()
    # ... 其他代码

    # 一张一张发牌
    for i, p in enumerate(state.players):
        if i < 2:  # 每人2张牌
            for j in range(self._num_players):
                if state.players[j].hand:
                    card = state.players[j].hand[i]
                    self.card_dealt.emit({
                        "seat": j,
                        "card": card,
                        "card_index": i,
                    })
```

#### 2.2 下注筹码动画

在`bot_action`和`hero_turn`中添加筹码显示。

#### 2.3 Fold视觉区分

修改SeatWidget：
```python
def set_folded(self, folded: bool):
    """设置玩家Fold状态"""
    self._is_folded = folded
    if folded:
        # 不显示牌
        self._hand_container.hide()
    else:
        # 显示灰色牌背
        self._hand_container.show()
```

---

### 阶段3：筹码动画（优先级：中）

#### 3.1 筹码推底池

添加信号：
```python
street_ended = pyqtSignal(dict)  # {street, pot_size}
```

#### 3.2 赢家筹码

添加信号：
```python
hand_won = pyqtSignal(dict)  # {winner_seat, amount}
```

---

### 阶段4：训练模式（优先级：低）

#### 4.1 Fold后观战

添加"Watch"按钮，选择观看Bot完成这手牌。

#### 4.2 Bot明牌

showdown前显示所有Bot的牌。

---

### 阶段5：连续发牌（优先级：低）

在hand_ended后延迟2秒自动调用start_hand。

---

## 测试计划

### 阶段1测试：
- [ ] 能看到每个Bot依次行动
- [ ] 状态消息正确显示Bot行动
- [ ] 延迟时间合适（不太快也不太慢）

### 阶段2测试：
- [ ] 发牌动画流畅
- [ ] Fold视觉区分明显
- [ ] 下注筹码显示正确

### 阶段3测试：
- [ ] 筹码推到底池动画
- [ ] 赢家筹码移动正确

### 阶段4测试：
- [ ] Fold后可以观战
- [ ] Bot明牌显示

### 阶段5测试：
- [ ] 自动发下一手
- [ ] 速度合适

---

## 优先级建议

1. **高优先级（必须）：** 阶段1 - Bot行动可视化
2. **中优先级（重要）：** 阶段2 - 基础动画
3. **中优先级（重要）：** 阶段3 - 筹码动画
4. **低优先级（可选）：** 阶段4 - 训练模式
5. **低优先级（可选）：** 阶段5 - 连续发牌

---

## 总结

用户的期望是**真实扑克桌体验**，而不是简化的训练工具。

核心问题是：
1. Bot行动一次性处理，无法看到轮流action
2. 缺少动画，无法模拟真实牌桌

建议采用**渐进式改进**方案，从最关键的Bot行动可视化开始。