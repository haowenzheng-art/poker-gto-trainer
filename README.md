# Poker GTO Trainer

一个专业的德州扑克GTO（博弈论最优）策略训练工具，帮助你提高扑克技巧并理解最优决策。

---

## 特性

### 核心功能
- **完整的GTO策略引擎** - 基于TexasSolver的精确计算
- **实时策略建议** - 每个决策都有GTO指导
- **漏洞检测系统** - 自动识别并分析你的打法漏洞
- **EV分析** - 计算每个决策的期望值和损失
- **详细统计** - VPIP, PFR, AF, 胜率等关键指标

### 游戏功能
- **6人/9人桌** - 灵活切换不同人数的牌桌
- **多种筹码深度** - 20bb, 100bb, 250bb, 400bb
- **智能Bot对手** - 使用GTO策略，提供真实训练环境
- **完整手牌历史** - 保存最近100手完整记录
- **动画效果** - 流畅的发牌和筹码移动动画

### 分析工具
- **训练模式 vs 挑战模式** - 自定义训练难度
- **Bot决策查看** - 深入了解Bot的决策过程
- **趋势分析** - 追踪你的进步曲线
- **报告生成** - 导出详细的训练报告

---

## 快速开始

### 安装依赖

```bash
pip install PyQt6 treys rich pytest matplotlib
```

### 启动应用

#### GUI模式（推荐）
```bash
python main.py
```

#### 控制台模式
```bash
python main.py --console
```

---

## 界面介绍

### 主窗口
- **牌桌区域**：绿色牌桌，6人/9人座位
- **GTO提示面板**：实时策略建议和EV对比
- **统计面板**：VPIP/PFR/AF/胜率实时显示
- **操作按钮**：Fold/Check/Call/Raise/All-In
- **下注滑块**：6个预设比例 + 自定义

### 快捷键
- `F` - Fold (弃牌)
- `C` - Check (过牌)
- `Enter` - Call (跟注)
- `R` - Raise (加注)
- `A` - All-In (全押)
- `1-3` - 快速下注 (1/2, 2/3, Pot)
- `N` - Next Hand (下一手)
- `H` - Toggle GTO (切换提示)
- `Ctrl+H` - Hand History (手牌历史)

---

## 文档

### 用户文档
- **[完整用户指南](docs/USER_GUIDE_FULL.md)** - 详细的功能介绍和使用说明
- **[故障排查指南](docs/TROUBLESHOOTING.md)** - 解决常见问题
- **[常见问题](docs/FAQ.md)** - FAQ和快速参考

### 开发文档
- **[项目进度](PROJECT_PROGRESS.md)** - 开发状态和计划
- **[性能指南](PERFORMANCE.md)** - 性能优化和基准测试
- **[测试指南](docs/test-startup-guide.md)** - 运行和编写测试

---

## 项目结构

```
poker-gto-trainer/
├── main.py                 # 主入口
├── start.py                # 快速启动脚本
├── engine/                 # 游戏引擎
│   ├── table.py           # 牌桌和游戏流程
│   ├── deck.py            # 扑克牌组
│   ├── pot.py             # 底池管理
│   └── evaluator.py       # 牌力评估
├── bot/                    # GTO Bot
│   ├── gto_bot.py         # 主Bot类
│   ├── decision_engine.py # 决策引擎
│   └── mixed_strategy.py  # 混合策略执行
├── solver/                 # 策略求解器集成
│   ├── solver_runner.py    # C++求解器接口
│   └── batch_solver.py    # 批量求解
├── strategy/               # 策略数据
│   ├── loader.py          # 策略加载器
│   └── cache.py           # 缓存管理
├── database/               # 数据持久化
│   ├── session.py         # 会话管理
│   ├── models.py          # 数据模型
│   └── history.py         # 历史查询
├── analytics/              # 分析工具
│   ├── gto_advisor.py     # GTO建议
│   ├── leak_detector.py   # 漏洞检测
│   ├── ev_analyzer.py     # EV分析
│   ├── stats_calculator.py # 统计计算
│   └── report_generator.py # 报告生成
├── ui/                     # 用户界面
│   ├── qt/               # PyQt6 GUI
│   │   ├── main_window.py    # 主窗口
│   │   ├── components/       # UI组件
│   │   ├── panels/          # 面板
│   │   └── dialogs/         # 对话框
│   └── game.py           # 控制台界面
├── tests/                  # 测试套件
│   ├── test_engine.py
│   ├── test_gto_bot.py
│   ├── test_database.py
│   └── test_integration_full.py  # 集成测试
├── data/                   # 数据目录
│   ├── poker_training.db  # SQLite数据库
│   ├── preflop/           # Preflop策略
│   └── postflop/          # Postflop策略
└── docs/                   # 文档
    ├── USER_GUIDE_FULL.md
    ├── TROUBLESHOOTING.md
    └── FAQ.md
```

---

## 测试

### 运行所有测试
```bash
pytest tests/ -v
```

### 运行集成测试
```bash
pytest tests/test_integration_full.py -v
```

### 测试覆盖率
```bash
pytest tests/ --cov=. --cov-report=html
```

---

## 性能

- **Bot决策延迟**: <5ms (P95)
- **策略查询缓存**: 97%命中率
- **100手处理时间**: ~1秒
- **数据库写入**: 批量优化

详见 [PERFORMANCE.md](PERFORMANCE.md)

---

## 贡献

欢迎贡献！请遵循以下步骤：

1. Fork项目
2. 创建feature分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启Pull Request

---

## 许可证

本项目采用MIT许可证 - 详见 LICENSE 文件

---

## 致谢

- [TexasSolver](https://github.com/bupphilip/TexasSolver) - C++求解器
- [treys](https://github.com/ihendley/treys) - 扑克牌评估库
- [PyQt6](https://www.riverbankcomputing.com/software/pyqt/) - GUI框架

---

## 联系

- 项目路径：`C:\Users\19802\Desktop\ClaudeCodeTest\poker-gto-trainer`
- 问题反馈：提交Issue
- 技术支持：查看文档

---

**版本**: 1.0.0
**最后更新**: 2026-05-14

**祝你训练愉快！** 🃏
