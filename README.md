# PokerSkill 复现版本

基于论文 [PokerSkill: LLMs Can Play Expert-Level Poker without Training or Solvers](https://arxiv.org/abs/2605.30094) 的纯 Python 复现版本。

> **注意**: 这是根据论文原理重新实现的版本，非官方仓库。官方仓库见 [lbn187/PokerSkill](https://github.com/lbn187/PokerSkill)。

## 简介

PokerSkill 是一个无需训练、无需求解器的框架，使大语言模型（LLM）能够直接进行专家级别的单挑无限注德州扑克（HUNL）对局。

本复现版本采用纯 Python 实现，方便阅读、修改和学习。

## 特性

- **完整 HUNL 游戏引擎** — 200 BB 起始筹码，支持完整手牌流程（preflop → river / showdown / fold）
- **手牌评估器** — 7 张牌选 5 张的完整扑克牌型比较
- **牌面纹理分析** — paired / monotone / connected / flush possible / straight possible
- **场景识别** — preflop open、defend、flop cbet、river bluff catch 等
- **攻防预算系统** — 根据牌力和牌面约束可行动作
- **5 层提示架构** — P1（规则/格式）+ P2（翻前范围）+ P3（翻后原则）+ P4（目标策略）+ P5（河牌指导）
- **LLM 客户端** — OpenAI 兼容接口，支持 GPT-4o / Claude 等
- **规则策略基线** — 无需 API key 即可离线运行
- **GTO 近似对手** — 用于自包含评测
- **AIVAT 方差缩减** — 实验性支持

## 安装

```bash
pip install -e .
```

## 使用

### 1. 离线规则策略对战（无需 API key）

```bash
python3 -m pokerskill play --method skills-only --num-hands 500 --seed 0
```

### 2. 使用 LLM（需要设置 OPENAI_API_KEY）

```bash
export OPENAI_API_KEY=sk-...
python3 -m pokerskill play --method pokerskill --num-hands 100 --model gpt-4o
```

### 3. 对比三种方法

```bash
python3 -m pokerskill compare --num-hands 500 --seed 0
```

### 4. 分析单个状态并生成提示

```python
import random
from pokerskill.engine import Hand
from pokerskill import context_engine, prompt_builder, skills

hand = Hand(random.Random(1), hero_seat=0)
ctx = context_engine.analyze(hand, hero_seat=0)
req = hand.decision_request()
skills.retrieve_skills(ctx, req["legal_actions"])
system, user = prompt_builder.build_prompts(ctx, req)
print(system)
print(user)
```

## CLI 参数

```bash
python3 -m pokerskill play --help
python3 -m pokerskill compare --help
```

| 参数 | 说明 |
|------|------|
| `--method` | `pokerskill`（LLM+技能） / `default`（LLM 无技能） / `skills-only`（纯规则） |
| `--num-hands` | 对局手数 |
| `--model` | LLM 模型名 |
| `--base-url` | 自定义 API base URL |
| `--api-key` | API key |
| `--seed` | 随机种子 |
| `--aivat` | 启用 AIVAT 方差缩减（实验性） |
| `--aivat-m` | 每动作 rollout 次数 |
| `--equity-samples` | 权益估算采样次数 |
| `--output` | 输出每手结果 CSV |

## 项目结构

```
pokerskill/
├── cards.py                  # 手牌评估与权益估算
├── engine.py                 # HUNL 游戏引擎
├── context_engine.py         # 状态分析/上下文提取
├── prompt_builder.py         # 5 层提示构建
├── action_grounding.py       # 动作合法化/约束
├── skills.py                 # 分层技能库
├── llm_client.py             # OpenAI 兼容客户端
├── policy_rulebased.py       # 纯规则策略
├── opponent.py               # GTO 近似对手
├── eval.py                   # 对战与评测框架
├── aivat.py                  # AIVAT 方差缩减
├── cli.py                    # 命令行接口
└── core/                     # 原有详细分析模块
    ├── cards.py
    ├── board_analyzer.py
    ├── hand_analyzer.py
    ├── action_line_recognizer.py
    ├── budget_system.py
    └── schema.py
```

## 测试

```bash
python3 tests/test_engine.py
python3 tests/test_llm_path.py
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
