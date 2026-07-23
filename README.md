# PokerSkill 复现版本

基于论文 [PokerSkill: LLMs Can Play Expert-Level Poker without Training or Solvers](https://arxiv.org/abs/2605.30094) 的纯 Python 复现版本。

> **注意**: 这是根据论文原理重新实现的版本，非官方仓库。官方仓库见 [lbn187/PokerSkill](https://github.com/lbn187/PokerSkill)。

## 简介

PokerSkill 是一个无需训练、无需求解器的框架，使大语言模型（LLM）能够直接进行专家级别的单挑无限注德州扑克（HUNL）对局。

本复现版本采用纯 Python 实现，方便阅读和学习。

## 核心功能

- **牌面纹理分析** - 分类为 dry / semi_wet / wet
- **手牌强度分类** - 23+ 种类别（top_pair, flush_draw, bluff_catcher 等）
- **场景识别** - preflop_open, flop_cbet, river_bluff_catch 等
- **攻防预算系统** - 动态调整可行动作
- **5层提示架构** - P1-P5 分层技能库

## 安装

```bash
pip install -e .
```

## 使用

```bash
# 分析游戏状态
python3 -m pokerskill analyze --input examples/flop_cbet.json

# 生成提示
python3 -m pokerskill prompt --input examples/flop_cbet.json

# 禁用技能层（baseline 模式）
python3 -m pokerskill prompt --input examples/preflop_btn_open.json --no-skills
```

## 项目结构

```
pokerskill/
├── core/
│   ├── cards.py              # 卡片解析
│   ├── board_analyzer.py     # 牌面纹理分析
│   ├── hand_analyzer.py      # 手牌分类
│   ├── action_line_recognizer.py  # 场景识别
│   ├── budget_system.py      # 攻防预算
│   ├── prompt_builder.py     # 提示构建
│   └── schema.py             # 状态验证
├── llm/
│   └── client.py             # LLM 客户端
├── skill_library/
│   ├── preflop_ranges.py     # 翻前范围
│   └── postflop_skills.py    # 翻后技能
└── cli.py                    # 命令行接口
```

## 引用

```bibtex
@article{li2026pokerskill,
  title={PokerSkill: LLMs Can Play Expert-Level Poker without Training or Solvers},
  author={Li, Boning and Wang, Baoxiang and Huang, Longbo},
  journal={arXiv preprint arXiv:2605.30094},
  year={2026}
}
```

## 许可证

本项目仅供学习研究使用。官方代码采用 CC BY-NC 4.0 许可证。