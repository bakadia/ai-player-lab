# 狗头人战纪4 · Y3 / KK「英雄三国」

> 只做这一张图：KK 地图 id **207866**（缓存目录 `MjA3ODY2_0`）。
> 建目录：2026-12-20 · 阶段：**反编译侦察完成，尚未做真机自动化**。

## 地图是什么

《狗头人战纪4》（作者：狗头人领主）是 KK 官方对战平台上的 **Y3 地图**，1–6 人，
类型「生存」。一句话：**带大量联动角色卡组的波次肉鸽 / 卡牌构筑生存图**。
击败第 35 波 Boss 通关；失败会扣团队生命（初始 3），扣光即失败。
更完整的中文说明见 [`docs/GAMEPLAY.md`](docs/GAMEPLAY.md)。

## 当前进展

- 通过平台日志 + 缓存确认最近启动的是 `MjA3ODY2_0` = `207866` = 狗头人战纪4。
- **已解出地图全部 901 个 Lua 脚本**（约 13.6 MB 明文）和 64 个数据段（单位/技能/UI/规则/触发器…）。
  做法、格式、可复现命令见 [`docs/DECOMPILE.md`](docs/DECOMPILE.md)。
- 从源码和攻略整理出游戏循环、状态变量、热键、UI 面板；见 [`docs/GAMEPLAY.md`](docs/GAMEPLAY.md)。
- 反编译产物在 `runtime/decompiled/`（已被 `.gitignore` 忽略）。里面有地图作者写的账号白名单/昵称，
  **不要把 runtime 的内容贴出来或提交**。
- 还没启动游戏抓屏、没写 adapter/agent 策略。

## 目录

```
games/y3-kobold4/
├── docs/
│   ├── GAMEPLAY.md      # 这图怎么玩 / 状态机 / 对自动化有用的地方（来源 + 证据）
│   ├── DECOMPILE.md     # 缓存结构、SCLDVER 格式、解密算法、复现步骤
│   └── PITFALLS.md      # 这张图专属的坑
├── tools/
│   ├── extract_scripts.js    # 88 号段 → 901 个明文 Lua（Node 22 内置 zstd+crypto）
│   └── extract_mapdata.py    # zstd/zlib/msgpack → JSON、manifest（Python 3.11）
├── adapter/             # 待做：抓帧/OCR → core Observation
├── agent/               # 待做：这张图的策略（选卡/何时准备）
└── runtime/             # 运行时产物（忽略）；解出来的脚本与数据都在这里
```

## 复现

```powershell
# 1. Lua 源码：默认读 E:\GAME\kkduizhan\Games\y3\2.0\game\LocalData\etc\maps\MjA3ODY2_0
node games\y3-kobold4\tools\extract_scripts.js
# -> runtime/decompiled/scripts/  {kobold, w5_level, y3, y3-helper, main.lua, ...}

# 2. 其余数据段（依赖 Python 的 zstandard、msgpack）
python games\y3-kobold4\tools\extract_mapdata.py
# -> runtime/decompiled/mapdata/{top,sections,manifest.json}

# 3. 查关键脚本（示例）
Select-String runtime\decompiled\scripts\kobold\g45.lua -Pattern '总波数|游戏状态'
```

缓存路径可用 `--cache` 改；抽出的目录可用 `--out` 改。只读游戏缓存，**不改游戏文件**。

## 下一步（按顺序）

1. 先只做单人模式（倒计时不走，操作余量大）：真机抓 Preparation/Battle/结算画面，确认抓帧。
2. 用源码里的状态字段对照：`游戏状态`、`波数`、`团队生命`、`关卡倒计时`、`玩家准备状态`、
   `玩家组` 等；从画面 OCR/模板读出至少「阶段 + 波数 + 团队生命 + 金币/资源」。
3. 第一动作只做「关卡准备」（切换 ready），先验证 `游戏状态` 阶段/画面结构变化，再谈选卡、F4 天赋、商店。
4. 稳定后再谈策略；不要把攻略里的旧版卡组评级当规则。
