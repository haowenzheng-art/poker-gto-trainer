# 完整动画系统 - 实现总览

**目标：** 一次性实现所有6个动画

---

## 📊 动画清单

| 动画 | 信号 | 状态 |
|------|------|------|
| 1. 开局发牌 | `card_dealt` | ⏳ 待实现 |
| 2. Fold到弃牌 | `player_folded` | ✅ 已实现（简化版） |
| 3. 下注筹码 | `chips_bet` | ⏳ 待实现 |
| 4. 筹码到底池 | `chips_to_pot` | ⏳ 待实现 |
| 5. 赢家收池 | `winner_collects_pot` | ⏳ 待实现 |
| 6. Show牌 | `showdown_cards` | ⏳ 待实现 |

---

## 📋 实现步骤

### Step 1：修改GameClient（client.py）

**文件：** `C:\Users\19802\Desktop\ClaudeCodeTest\poker-gto-trainer\docs\animation-part1-client.md`

**修改内容：**
1. 添加5个新动画信号
2. 添加发牌计时器和状态变量
3. 添加_deal_next_card方法
4. 修改start_hand实现发牌动画
5. 在process_hero_action中发送chips_bet信号
6. 在_advance_to_next_actor中发送chips_bet信号
7. 修改_end_hand发送winner_collects_pot和showdown_cards信号

---

### Step 2：修改MainWindow（main_window.py）

**文件：** `C:\Users\19802\Desktop\ClaudeCodeTest\poker-gto-trainer\docs\animation-part2-mainwindow.md`

**修改内容：**
1. 连接5个新动画信号
2. 添加_on_card_dealt方法
3. 添加_on_chips_bet方法
4. 添加_on_chips_to_pot方法
5. 添加_on_winner_collects_pot方法
6. 添加_on_showdown_cards方法

---

### Step 3：修改SeatWidget（seat_widget.py）

**文件：** `C:\Users\19802\Desktop\ClaudeCodeTest\poker-gto-trainer\docs\animation-part3-seatwidget.md`

**修改内容：**
1. 添加筹码显示label
2. 添加筹码数量和赢钱显示状态变量
3. 添加show_chips方法
4. 添加clear_chips方法
5. 添加show_win_animation方法
6. 修改clear方法清除筹码显示

---

## 🚀 实施步骤

### 按顺序执行：

1. **把Part 1发送给Claude Code**
   - 文件：`docs/animation-part1-client.md`
   - 等待完成

2. **把Part 2发送给Claude Code**
   - 文件：`docs/animation-part2-mainwindow.md`
   - 等待完成

3. **把Part 3发送给Claude Code**
   - 文件：`docs/animation-part3-seatwidget.md`
   - 等待完成

4. **测试完整流程**

---

## 🧪 测试清单

### 测试1：发牌动画

**步骤：**
1. 启动应用
2. 开始一手牌
3. 观察发牌过程

**预期结果：**
- [ ] 一张一张发牌（从SB到BTN）
- [ ] 每人2张牌都显示
- [ ] 发牌间隔约0.5秒
- [ ] 所有牌发完后开始Preflop

---

### 测试2：下注筹码显示

**步骤：**
1. 进行一手牌
2. 当Bot或Hero选择Bet/Raise/Call/All-in

**预期结果：**
- [ ] 显示筹码：💰 $金额
- [ ] 不同行动不同颜色：
  - Bet: 橙色
  - Raise: 深橙色
  - Call: 绿色
  - All-in: 紫色

---

### 测试3：Show牌动画

**步骤：**
1. 进行一手牌到Showdown

**预期结果：**
- [ ] 所有活跃Bot明牌
- [ ] Hero明牌
- [ ] Fold的Bot保持🤖头像
- [ ] 牌面显示正确

---

### 测试4：完整流程

**步骤：**
1. 开始一手牌
2. 观察整个流程：发牌→下注→Show牌

**预期结果：**
- [ ] 发牌动画流畅
- [ ] 下注筹码显示正确
- [ ] Show牌时所有牌明牌
- [ ] 无卡顿或崩溃

---

### 测试5：多手牌测试

**步骤：**
1. 连续进行5-10手牌

**预期结果：**
- [ ] 每手牌发牌动画正常
- [ ] 筹码显示正常
- [ ] Show牌正常
- [ ] 无内存泄漏或性能下降

---

## 🐛 常见问题

### 问题1：发牌动画不触发

**可能原因：**
- _dealing_cards状态未设置
- _card_deal_timer未正确启动

**解决：**
- 检查client.py的start_hand方法
- 确认_deal_next_card被调用

---

### 问题2：筹码不显示

**可能原因：**
- chips_bet信号未发送
- show_chips方法未调用

**解决：**
- 检查process_hero_action和_advance_to_next_actor
- 确认信号连接正确

---

### 问题3：Show牌时Fold的Bot也明牌

**可能原因：**
- _on_showdown_cards未检查_is_folded

**解决：**
- 确认main_window.py的_on_showdown_cards方法有：
  ```python
  if not seat_widget._is_folded:
      seat_widget._card1.set_card(cards[0], face_up=True)
  ```

---

## 📝 实现注意事项

### 关键点：

1. **发牌顺序**
   - 第1轮：Bot 1 (SB)第1张 → Bot 2 (BB)第1张 → ... → Bot 6 (BTN)第1张
   - 第2轮：Bot 1 (SB)第2张 → Bot 2 (BB)第2张 → ... → Bot 6 (BTN)第2张

2. **筹码显示时机**
   - 发送chips_bet信号：在action type为bet/raise/call/all-in时
   - 发送chips_to_pot信号：每条街结束时（当前未实现，需要监听street_changed信号）

3. **Show牌逻辑**
   - 只显示活跃玩家的牌
   - Fold的玩家保持🤖头像

4. **赢家收池**
   - 显示🏆 +金额
   - 3秒后自动隐藏

---

## 🎉 完成标志

所有测试通过后：
- [ ] 发牌动画流畅（一张一张）
- [ ] 下注筹码显示正确
- [ ] Show牌动画正常
- [ ] 完整流程无bug
- [ ] 性能稳定

---

## 📊 进度追踪

| 阶段 | 状态 | 完成日期 |
|------|------|----------|
| Part 1: GameClient | ⏳ 待开始 | |
| Part 2: MainWindow | ⏳ 待开始 | |
| Part 3: SeatWidget | ⏳ 待开始 | |
| 测试 | ⏳ 待开始 | |
| 修复问题 | ⏳ 待开始 | |

---

**准备好后，请按顺序发送3个部分的提示词给Claude Code！** 🚀