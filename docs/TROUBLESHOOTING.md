# Poker GTO Trainer - 故障排查指南

## 目录

1. [安装问题](#安装问题)
2. [启动问题](#启动问题)
3. [界面问题](#界面问题)
4. [游戏操作问题](#游戏操作问题)
5. [数据问题](#数据问题)
6. [性能问题](#性能问题)
7. [高级故障排查](#高级故障排查)

---

## 安装问题

### 问题：pip install 失败

#### 症状
```
ERROR: Could not find a version that satisfies the requirement PyQt6
```

#### 解决方案

1. **升级pip**
```bash
python -m pip install --upgrade pip
```

2. **使用国内镜像源（中国用户）**
```bash
pip install PyQt6 -i https://pypi.tuna.tsinghua.edu.cn/simple
```

3. **检查Python版本**
```bash
python --version
# 需要Python 3.9或更高
```

#### 依赖包列表
确保安装了所有依赖：
```bash
pip install PyQt6 treys rich pytest matplotlib
```

### 问题：依赖冲突

#### 症状
```
ERROR: pip's dependency resolver does not currently take into account...
```

#### 解决方案

1. **创建虚拟环境**
```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

2. **在虚拟环境中安装**
```bash
pip install -r requirements.txt
```

---

## 启动问题

### 问题：找不到模块

#### 症状
```
ModuleNotFoundError: No module named 'PyQt6'
```

#### 解决方案

1. **检查安装**
```bash
pip list | findstr PyQt6  # Windows
pip list | grep PyQt6    # Linux/Mac
```

2. **重新安装**
```bash
pip uninstall PyQt6
pip install PyQt6
```

3. **检查Python路径**
```bash
python -c "import sys; print(sys.path)"
```

### 问题：GUI无法启动

#### 症状
- 启动后立即退出
- 没有任何窗口显示
- 错误消息：`Qt platform plugin could not be initialized`

#### 解决方案

1. **检查显示环境（Linux）**
```bash
echo $DISPLAY
# 应该有输出，如 :0
```

2. **Windows上确保不在WSL中运行**
```bash
# 使用PowerShell或cmd，不要在WSL bash中运行GUI
```

3. **设置Qt平台（Linux）**
```bash
export QT_QPA_PLATFORM=xcb
python main.py
```

4. **使用控制台模式**
```bash
python main.py --console
```

### 问题：策略数据加载失败

#### 症状
```
FileNotFoundError: strategy data not found
```

#### 解决方案

1. **检查数据目录**
```bash
ls data/preflop
ls data/postflop
```

2. **生成策略数据**
```bash
python scripts/run_preflop_solving.py
python scripts/run_postflop_solving.py
```

3. **检查路径**
```bash
# 确保在正确的目录中运行
cd C:\Users\19802\Desktop\ClaudeCodeTest\poker-gto-trainer
python main.py
```

---

## 界面问题

### 问题：窗口显示不完整

#### 症状
- 部分UI被裁剪
- 按钮无法点击
- 牌桌显示不全

#### 解决方案

1. **增加窗口大小**
- 拖动窗口边缘调整大小
- 使用最大化按钮

2. **调整屏幕分辨率**
- 建议：1280x720或更高
- 设置路径：显示设置 -> 显示分辨率

3. **调整缩放比例**
- Windows：设置 -> 显示 -> 缩放（设为100%）

4. **使用全屏模式**
- 按 F11 键进入全屏

### 问题：牌桌显示异常

#### 症状
- 扑克牌显示为问号
- 座位位置错乱
- 公共牌不显示

#### 解决方案

1. **重启应用**
2. **检查资源文件**
```bash
ls ui/qt/resources
```

3. **重新生成数据**
```bash
rm data/poker_training.db
python main.py
```

### 问题：状态栏不显示

#### 症状
- 底部状态栏空白
- 没有显示当前信息

#### 解决方案

这是已知问题（见PROJECT_PROGRESS.md）：
- 不影响核心功能
- 临时解决方案：查看统计面板获取信息

---

## 游戏操作问题

### 问题：快捷键不工作

#### 症状
- 按F键不Fold
- 按Enter不Call
- 快捷键无响应

#### 解决方案

1. **确认焦点在主窗口**
- 点击窗口确保获得焦点
- 不要在其他应用中按快捷键

2. **检查快捷键设置**
```
菜单 -> 设置 -> 快捷键
```

3. **禁用其他应用的快捷键**
- 某些应用（如游戏、录屏软件）可能拦截按键

### 问题：无法操作

#### 痋状
- 按钮灰色不可点击
- 没有可用操作
- 卡在某个状态

#### 解决方案

1. **等待Bot决策**
- 如果轮到Bot，等待其决策完成
- Bot可能在"思考"中

2. **检查是否是回合结束**
- 牌局可能已经结束
- 按 N 键开始下一手

3. **重置游戏**
```
菜单 -> 游戏 -> 新游戏
```

### 问题：筹码显示不正确

#### 症状
- 筹码数显示错误
- 底池金额不对
- 玩家stack不更新

#### 解决方案

1. **等待操作完成**
- 动画可能仍在进行
- 等待几秒钟

2. **刷新界面**
```
菜单 -> 查看 -> 刷新
```

3. **检查数据库**
```bash
# 查看数据库内容
python -c "from database.models import get_connection; conn = get_connection(); print(conn.execute('SELECT * FROM hand_record').fetchall())"
```

---

## 数据问题

### 问题：数据库损坏

#### 症状
```
DatabaseError: database disk image is malformed
```

#### 解决方案

1. **使用备份恢复**
```
菜单 -> 工具 -> 恢复数据库
```

2. **手动恢复**
```bash
cd data/backups
# 选择最近的备份文件
cp poker_training_YYYYMMDD_HHMMSS.db ../poker_training.db
```

3. **创建新数据库**
```bash
rm data/poker_training.db
python main.py
```

### 问题：数据未保存

#### 症状
- 手牌历史为空
- 统计数据丢失

#### 解决方案

1. **检查数据库位置**
```bash
ls -la data/poker_training.db
```

2. **检查写入权限**
```bash
# 确保有data目录的写权限
chmod +w data  # Linux/Mac
```

3. **检查应用是否正常关闭**
- 关闭应用前等待数据保存
- 不要强制关闭

### 问题：统计数据不准确

#### 症状
- VPIP/PFR数值异常
- 胜率显示错误

#### 解决方案

1. **重新计算统计**
```python
from database.session import DatabaseManager
from analytics.stats_calculator import StatsCalculator

manager = DatabaseManager()
manager.validate_integrity()

calc = StatsCalculator()
stats = calc.calculate_all_stats()
```

2. **清理旧数据**
```
菜单 -> 工具 -> 清理旧数据
```

3. **重置数据库**
- 删除数据库重新开始
- 会丢失所有历史数据

---

## 性能问题

### 问题：应用运行缓慢

#### 症状
- 响应延迟
- 卡顿
- 每手处理时间长

#### 解决方案

1. **禁用动画**
```
菜单 -> 设置 -> 界面 -> 动画效果 (关闭)
```

2. **清理数据库**
```
菜单 -> 工具 -> 清理旧数据
```

3. **减少玩家人数**
- 从9人桌切换到6人桌
- 减少计算量

4. **关闭其他应用**
- 关闭占用内存/CPU的应用
- 特别是游戏、视频编辑软件

### 问题：内存占用过高

#### 症状
- 系统变慢
- 应用无响应
- Task Manager显示高内存占用

#### 解决方案

1. **定期重启应用**
- 每玩100手后重启

2. **清理缓存**
```python
from database.session import DatabaseManager
manager = DatabaseManager()
manager.vacuum()
```

3. **减少历史数据**
```
菜单 -> 工具 -> 清理旧数据 -> 保留最近30天
```

4. **检查内存泄漏**
```bash
# 运行内存测试
python scripts/test_memory.py
```

### 问题：CPU占用过高

#### 症状
- 电脑发热
- 风扇噪音增大
- 系统响应慢

#### 解决方案

1. **降低Bot决策频率**
```
菜单 -> 设置 -> 训练 -> Bot速度 -> Slow
```

2. **减少计算复杂度**
- 使用较小的筹码深度
- 使用6人桌而非9人桌

3. **关闭实时分析**
```
菜单 -> 设置 -> 分析 -> 实时EV计算 (关闭)
```

---

## 高级故障排查

### 启用调试模式

1. **编辑main.py**
```python
# 添加调试选项
import logging
logging.basicConfig(level=logging.DEBUG)
```

2. **查看日志输出**
```bash
python main.py 2>&1 | tee debug.log
```

3. **分析错误日志**
- 查看 `debug.log` 文件
- 寻找异常堆栈

### 测试各个模块

#### 1. 测试游戏引擎
```bash
python -m pytest tests/test_engine.py -v
```

#### 2. 测试数据库
```bash
python -m pytest tests/test_database.py -v
```

#### 3. 测试Bot
```bash
python -m pytest tests/test_gto_bot.py -v
```

#### 4. 测试集成
```bash
python -m pytest tests/test_integration_full.py -v
```

### 检查依赖版本

```bash
# 检查已安装的包
pip list

# 检查特定包版本
pip show PyQt6
pip show treys
```

### 清理环境

```bash
# 删除虚拟环境
rm -rf venv

# 重新创建
python -m venv venv
source venv/bin/activate  # Linux/Mac
.\venv\Scripts\activate   # Windows

# 重新安装
pip install PyQt6 treys rich pytest matplotlib
```

---

## 联系支持

如果以上方法都无法解决问题：

1. **收集信息**
   - 操作系统版本
   - Python版本
   - 完整错误消息
   - 复现步骤

2. **查看项目文档**
   - `README.md`
   - `PROJECT_PROGRESS.md`
   - `docs/FAQ.md`

3. **GitHub Issues**（如果有）
   - 提交issue
   - 附上详细描述和日志

---

## 常见错误代码

| 错误代码 | 描述 | 解决方案 |
|---------|------|---------|
| E001 | 模块未找到 | 安装缺失的依赖 |
| E002 | 数据库连接失败 | 检查数据库文件和权限 |
| E003 | 策略数据未找到 | 运行策略生成脚本 |
| E004 | 窗口创建失败 | 检查PyQt6安装和显示环境 |
| E005 | 动画系统错误 | 禁用动画或更新PyQt6 |

---

**记住：大多数问题都可以通过重启应用来解决！**
