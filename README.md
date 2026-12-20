# AI Player Lab · 自动玩家实验室

> 一个 core，多个 adapter。每个游戏只写适配层；决策、验证、评测、账本共用。

## 为什么

如果每个小游戏都从零写「截图 → 点击 → 判断」，玩十个也不会复利，只会得到十套互不相通的脚本。

真正能囤积的是中间那层：

```
                 ┌──────────────┐
                 │  agent-core  │  契约 / runner / watchdog / eval / 账本
                 └──────┬───────┘
        ┌───────────────┼────────────────┐
   adapter A       adapter B         adapter C
   BPH (mod)       BPH (pixel)       JX3 (WGC)
```

## 结构

```
ai-player-lab/
├── core/                    # 与游戏无关：契约、runner、验证、评测、账本
├── games/
│   ├── backpack-hero-aipeiwo/   # 第一个试验田（BPH，保留迁移前的名字）
│   └── y3-kobold4/              # 第二个：狗头人战纪4（KK/Y3 地图 207866）
├── docs/                    # 跨游戏文档：总纲、经验、契约、路线图
├── data/                    # 跨游戏评测数据
└── tools/                   # 跨游戏小工具
```

## 当前

- 第一个游戏：**Backpack Hero**
- 阶段：**收尾，进入优化**（状态读取 / 动作执行 / 无人值守已跑通；
  剩下的是 A/B、估值、稳定性，不是新链路）
- 决策文档：`games/backpack-hero-aipeiwo/docs/MVP.md`
- 核心契约：`core/agent_core/contract.py`
- 第二个：**狗头人战纪4**（KK/Y3 地图 `207866`，只做这一张）——反编译侦察完成，
  901 个 Lua 已解出，尚未真机自动化；见 [`games/y3-kobold4/README.md`](games/y3-kobold4/README.md)

## 文档

- [`docs/00-总纲.md`](docs/00-总纲.md)：分层、目录、约定
- [`docs/01-踩坑与经验.md`](docs/01-踩坑与经验.md)：跨游戏可复用的踩坑与优化方法
- 游戏专属踩坑：`games/<game>/docs/PITFALLS.md`

## 迁移

已完成：游戏目录在 `games/backpack-hero-aipeiwo/`（迁移时保留了原名）。
[`docs/00-总纲.md`](docs/00-总纲.md) 第 4 节的步骤只作为历史记录。

## 不做什么

- 不为每个游戏写一套独立的 agent。
- 不把 LLM 放进每回合的内环。
- 不在 `core/` 里出现任何游戏名。
