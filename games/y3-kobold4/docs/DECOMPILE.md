# 反编译 / 抓地图：狗头人战纪4（Y3）

> 2026-12-20 · 只读本机 KK 的 Y3 缓存。**没改游戏文件，没启动/注入游戏进程。**
> 产物全部在 `runtime/decompiled/`（gitignore）；不要提交，里面有作者写的账号名单。

## 0. 结果

| 项目 | 结果 |
|---|---|
| 地图缓存 | `E:\GAME\kkduizhan\Games\y3\2.0\game\LocalData\etc\maps\MjA3ODY2_0` |
| 入口地图数据目录 | `maps\137849653753177421661284139384823486307\` |
| Lua 源码 | **901 个文件 / 13,571,169 字节明文**，全部解密成功（0 失败），在 `runtime/decompiled/scripts/` |
| 其它数据段 | 顶层 39 个 JSON（另 4 个 raw）；map section 19 个 JSON + 45 个 msgpack-JSON（另 11 raw、5 zlib-raw、1 个 88）。manifest 在 `runtime/decompiled/mapdata/manifest.json` |
| 关键 section | `88`=Lua 源码，`6`=ECA/变量，`10`=UI，`21`=规则，`114`=场景放置资源，`50`=本地化文本 |
| 当前脚本标识 | `main.lua` 日志 `[KOBOLD-启动] 20261212.2` |

文件大小/hash（缓存现状，重建时拿来对版本）：

- `88`：13,663,247 B，SHA256 `9be8237d310713cc00b77736df5d69650807ad944ebca8df38b5db8fde2bc485`
- `6`：SHA256 `238522da71f1c5890241514aafc3eed52871b2155250a46b9d7f20ec587b128e`
- `10`：SHA256 `f4b87595f79a6054535e21da08a5750432c119e2b664ecf885d6b4aa596994b1`
- `21`：SHA256 `060388442113e1f8acbd0da5b84c52372cda47ea21f8642ff7e19bbe5e6ce3c0`

## 1. 先定位：缓存属于哪张图

- 平台日志 `E:\GAME\kkduizhan\log\2026_12_20 14_39_22.427\platform.log:567`：
  `--dx11 --start=Python ... subtype@plat_battle ... battlestr@...#MjA3ODY2#0`。
- `MjA3ODY2` base64 解码 = `207866`；缓存目录末尾的 `_0` 是子地图/房间序号。
- KK 页面 `https://www.kkdzpt.com/fab/207866` = 《狗头人战纪4》。
- 缓存日志里出现 `[KOBOLD-启动]`、`virtual_script/main.lua`，和「狗头人」对得上。

## 2. 缓存布局：不是 Unity，也不是明文 .lua

`MjA3ODY2_0` 下：
- 顶层：`header`、`setting`、`attr_data`、`camp_info`、`game_modes`……（zstd 或 zlib 压的 JSON/msgpack）。
- `maps/<entry id>/<数字>`：地图的数据段（有几个是 zstd 的 msgpack；8 个以 `#youcanseeme#` 开头的是
  变量/actor 数据，不是脚本；`88` 才是脚本）。
- `custom/`：932 MB 的资源 + 日志（音频视频贴图很多），不是逻辑。

**顶层 `header`**（zstd→msgpack→JSON）确认了 `version:17`、`major_version_number:"2.0"`、
`entry_map.id:137849653753177421661284139384823486307`、`project_name:"YBZJ"`；
`encrypt_sections` 列了 `archive_data/global_archive_data/archive_table_data`（存档类，本次没解）。

**第一次误判**：`runtime/decompiled/scripts` 之外的 `*.lua` 文件数量为 0，所以一开始以为「脚本不落地」。
实际上所有 Lua 都塞在 **section 88 一个文件**里，文件名是明文。下面就是格式。

## 3. SCLDVER 脚本容器（section 88）

y3-helper 源码里也有生成这套格式的代码：
<https://github.com/y3-editor/y3-helper/blob/main/src/tools/gmpGenerate.ts>（`buildLuaSection` / `aesEncryptBase64`）。
逆出来的读法：

```
SCLDVER:                          # 8 字节 magic
00 02 00 00 00 10                 # 6 字节头（这次的值）
重复直到文件尾:
  uint16 BE  name_len             # 例如 0x0019 = 25
  bytes      name                 # "kobold\\account_access.lua"（UTF-8，反斜杠）
  uint32 BE  comp_len
  bytes      comp_len             # zstd 帧
```

每个 zstd 帧解压出来是 **ASCII base64**；base64 解码后是 AES 密文（16 字节对齐），再：

- `keyText = "XzFJ9dA92CaPSYOIuhbCqdh"`（y3-helper 硬编码）
- `key = SHA1(keyText, utf8)[0:16]`（AES-128）
- **AES-128-CBC，IV = 同一个 key**（不是随机 IV，也不是 ECB）
- 去 padding → 明文 Lua 源码。

实现：`tools/extract_scripts.js`，Node 22（`zlib.zstdDecompressSync` + 内置 `crypto`）。一行跑完：

```powershell
node games\y3-kobold4\tools\extract_scripts.js
# extracted 901 Lua scripts, 13571169 bytes -> ...\runtime\decompiled\scripts
```

### 901 个脚本是什么

| 目录/前缀 | 个数 | 作用 |
|---|---:|---|
| `kobold/` | 604 | 主逻辑：`runtime`、`g1..g508`（生成的事件触发器）、`o1..o65`（对象）、`new_routes` 等补丁 |
| `y3/` | 197 | Y3 标准库 / UI framework |
| `w5_level/` | 83 | 路线内容扩展（斗罗、七大罪、Omega、OverLord、鸣潮、暗影…） |
| `y3-helper/` | 10 | 开发助手类型声明 |
| 根：`main.lua`、`wang_caiming*.lua` 等 | 7 | 启动入口、麻将玩法等 |

`kobold/files.lua` 内容只有 `return {g=508,o=65}`。`main.lua` 在游戏初始化时：

```lua
log.info('[KOBOLD-启动] 20261212.2 已注册地图初始化')
y3.game:event('游戏-初始化', function()
  local ok, err = xpcall(function() require('kobold.runtime').boot() end, debug.traceback)
  ...
end)
```

section 6 的 ECA 列表真正只有一个触发器 `KoboldLua`（event `ET_GAME_INIT`），里面
`EVALUATE_LUA_CODE` 执行 `require('kobold.runtime').boot()`。
`runtime.lua` 的 `boot()` 按 `files.g`、`files.o` 逐个 `require`，再安装 `new_routes`、
`route_book`、`combat_perf` 等补丁。所以源码虽然经过一层机器生成的 ECA 壳，**实际全部逻辑在 Lua 里**。

### 有源码后怎么查（例子）

```powershell
$s = 'games\y3-kobold4\runtime\decompiled\scripts'
Select-String "$s\kobold\g45.lua" -Pattern '总波数|波数'
Select-String "$s\kobold\g4.lua"  -Pattern '单人游玩|关卡倒计时'
Select-String "$s\kobold\g5.lua"  -Pattern '关卡准备|玩家准备状态'
Select-String "$s\kobold\*.lua" -Pattern '"游戏状态"' | Select-Object -First 20
Get-Content "$s\kobold\route_catalog.lua" -Encoding UTF8 | Select-Object -First 80
```

## 4. 其它数据段

`tools/extract_mapdata.py`：zstd（或 zlib）解压 → msgpack → 如果是 JSON 字符串再 `json.loads`。
- `runtime/decompiled/mapdata/top/*.json`：39 个顶层能 JSON 化的配置（另 4 个 raw）；
- `runtime/decompiled/mapdata/sections/*.json`：19 个 JSON（如 `10` 的 22 个 UI prefab、`20493` 的 3056 条 ability 对象）；
- `sections/*.msgpack.json`：45 个 msgpack 结构（如 `6` 触发器和变量、`114` 资源放置点）；
- 其余 11 raw + 5 zlib-raw 是地形/导航/模型等非 JSON 二进制，工具只在 manifest 里记 `kind`，不解。

`manifest.json` 是由脚本重写的（路径/键顺序可能每次不同，但内容稳定）。
其中 `6` 的 `variable_dict` 是最有用的语义清单：`游戏状态`、`波数`、`总波数`、`团队生命`、
`关卡倒计时`、`玩家准备状态`、`即将开始或结算`、`玩家组`、`全程玩家组`、`Boss`、`难度` 等。

> 这些是**静态读源码的结论**。运行时的 UI 文字、坐标、OCR 是否可行，还要真机截图验证；
> 源码字段名 ≠ 一定是 UI 上能看到的数字。

## 5. 未完成 / 风险

- `archive_data`、`archive_table_data`、`global_archive_data` 是加密存档区，本次未解（也需要账号上下文，不是通关主逻辑）。
- `#youcanseeme#` 标记的 8 个 section 是变量/actor 数据，已跳过；没做 ECA 触发器图可视化。
- 解密脚本/白名单等是玩家本地缓存内容，不是我的原创；`runtime/` 不提交、不外传截图。
- 地图作者更新时 hash 会变，先重跑 `extract_scripts.js` 看 record 数是否还是 901，再复用笔记。
