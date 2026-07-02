# 手动测试启动说明

## 🚀 启动GUI界面（推荐）

### Windows PowerShell

```powershell
cd C:\Users\19802\Desktop\ClaudeCodeTest\poker-gto-trainer
python main.py
```

**或使用快速启动：**

```powershell
python start.py
```

### 预期结果

- ✅ PyQT6窗口打开
- ✅ 显示绿色牌桌
- ✅ 窗口标题："Poker GTO Trainer"
- ✅ 右侧GTO面板
- ✅ 底部操作按钮

---

## 🖥️ 启动终端界面（如果需要）

```powershell
python main.py --console
```

---

## 📝 按照测试指南进行测试

打开测试指南，逐项测试：

`C:\Users\19802\Desktop\ClaudeCodeTest\poker-gto-trainer\docs\week1-3-manual-test-guide.md`

---

## 🐛 常见问题

### 问题：启动时显示"No module named 'PyQt6'"

```powershell
pip install PyQt6
```

### 问题：GUI界面无法显示

1. 确保在Windows PowerShell中运行（不是WSL）
2. 检查PyQt6安装：`pip list | findstr PyQt6`

### 问题：仍然显示终端界面

确保使用 `python main.py`（不加任何参数）

---

## 📋 快速测试清单（5分钟）

- [ ] GUI窗口正常打开
- [ ] 6人桌显示正常
- [ ] 能进行完整一手牌
- [ ] GTO提示显示正常
- [ ] 快捷键（F/C/R/H/N）能使用

---

## 📁 相关文件

- 启动说明：`README.md`
- 测试指南：`docs/week1-3-manual-test-guide.md`
- 测试检查清单：`docs/test-checklist.md`
- 自动化测试结果：`docs/week1-3-test-results.md`

---

**测试完成后，请告诉我测试结果！**