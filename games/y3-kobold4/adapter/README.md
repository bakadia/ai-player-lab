# adapter（待做）

只做 `MjA3ODY2_0` / 狗头人战纪4。职责按 `docs/00-总纲.md`：**翻译，不放策略**。

计划的最小接口（还没实现）：

- `observe()`：抓 Y3 窗口 → 返回 `Observation`。`raw` 里先放：
  `phase`（准备/过渡/战斗/结算）、`wave`、`team_lives`，以及准备期弹窗/候选卡与槽位的识别结果。
  阶段字段对照源码 `游戏状态`（1/2/3），但以画面 + 行为验证为准。
- `act()`：第一版只支持 `noop` 与 `ready`（点「关卡准备」或勾 `自动准备`）。
  每个动作必须带 `Expect` 并等结构化 delta；没有验证过的动作不要写进 legal。
- `reset()` / `close()`：先不做自动重开，人工回大厅/退出，再把这步补上。

先读 [`../docs/GAMEPLAY.md`](../docs/GAMEPLAY.md) 与 [`../docs/DECOMPILE.md`](../docs/DECOMPILE.md)。
运行时语义可查解出的 `kobold/g4.lua`、`g5.lua`、`g45.lua`、`g261.lua`，不要凭字段名猜。
